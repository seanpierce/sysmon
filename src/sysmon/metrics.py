"""System metrics collection, independent of CLI presentation."""

import json
import math
import os
import platform
import shutil
import statistics
import subprocess
import time
from pathlib import Path

import psutil


WINDOWS_QUERY = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$os = Get-CimInstance Win32_OperatingSystem
$cs = Get-CimInstance Win32_ComputerSystem
$cpus = @(Get-CimInstance Win32_Processor | ForEach-Object {
    @{name=$_.Name; socket=$_.SocketDesignation;
      cores=$_.NumberOfCores; threads=$_.NumberOfLogicalProcessors}
})
$counters = @(Get-CimInstance Win32_PerfFormattedData_PerfOS_Processor)
$cores = @($counters | Where-Object {$_.Name -match '^\d+$'} |
    Sort-Object {[int]$_.Name} | ForEach-Object {
        @{id=[int]$_.Name; percent=[double]$_.PercentProcessorTime}
    })
$total = $counters | Where-Object {$_.Name -eq '_Total'} | Select-Object -First 1
$modules = @(Get-CimInstance Win32_PhysicalMemory | ForEach-Object {
    @{slot=$_.DeviceLocator; manufacturer=$_.Manufacturer;
      capacity_bytes=[long]$_.Capacity; rated_speed=$_.Speed;
      configured_speed=$_.ConfiguredClockSpeed}
})
$volumes = @(Get-CimInstance Win32_LogicalDisk | Where-Object {
    $null -ne $_.Size -and $_.Size -gt 0 -and $null -ne $_.FreeSpace
} | ForEach-Object {
    $size = [long]$_.Size
    $free = [long]$_.FreeSpace
    @{device=$_.DeviceID; mountpoint=($_.DeviceID + '\');
      label=$_.VolumeName; fstype=$_.FileSystem;
      drive_type=[int]$_.DriveType; total_bytes=$size;
      used_bytes=($size-$free); free_bytes=$free;
      percent=(100.0*($size-$free)/$size)}
})
$disks = @(Get-CimInstance Win32_DiskDrive | ForEach-Object {
    @{device=$_.DeviceID; model=$_.Model; interface=$_.InterfaceType;
      capacity_bytes=$(if ($null -ne $_.Size) {[long]$_.Size} else {$null})}
})
$ramTotal = [long]$os.TotalVisibleMemorySize * 1024
$ramFree = [long]$os.FreePhysicalMemory * 1024
@{
    hostname=$cs.Name; processors=$cpus; per_cpu=$cores
    cpu_usage=$(if ($null -ne $total) {[double]$total.PercentProcessorTime} else {$null})
    memory=@{total_bytes=$ramTotal; available_bytes=$ramFree;
      used_bytes=($ramTotal-$ramFree);
      percent=$(if ($ramTotal -gt 0) {100.0*($ramTotal-$ramFree)/$ramTotal} else {$null})}
    memory_modules=$modules; volumes=$volumes; physical_disks=$disks
    system_drive=$os.SystemDrive
    system_uptime=([DateTimeOffset]$os.LastBootUpTime).ToUnixTimeSeconds()
} | ConvertTo-Json -Depth 7 -Compress
"""


def get_cpu_usage():
    return psutil.cpu_percent(interval=1)


def get_ram_usage():
    return psutil.virtual_memory().percent


def get_disk_usage():
    return psutil.disk_usage(Path.home().anchor or "/").percent


def get_system_uptime():
    """Legacy API: returns boot timestamp, not elapsed uptime."""
    return psutil.boot_time()


def is_wsl():
    return platform.system() == "Linux" and (
        "microsoft" in platform.release().lower()
        or bool(os.environ.get("WSL_DISTRO_NAME"))
    )


def disk_record(partition):
    usage = psutil.disk_usage(partition.mountpoint)
    return {
        "device": partition.device,
        "mountpoint": partition.mountpoint,
        "fstype": partition.fstype,
        "total_bytes": usage.total,
        "used_bytes": usage.used,
        "free_bytes": usage.free,
        "percent": usage.percent,
    }


def get_volumes():
    partitions = list(psutil.disk_partitions(all=False))
    if is_wsl():
        # WSL's Windows drive mounts can be omitted by all=False.
        partitions.extend(p for p in psutil.disk_partitions(all=True)
                          if p.fstype == "drvfs" or (
                              p.fstype == "9p" and len(p.mountpoint) == 6
                              and p.mountpoint.startswith("/mnt/")
                          ))
    records, warnings, seen = [], [], set()
    for partition in partitions:
        if partition.mountpoint in seen:
            continue
        seen.add(partition.mountpoint)
        try:
            records.append(disk_record(partition))
        except OSError as exc:
            warnings.append(f"Cannot read {partition.mountpoint}: {exc}")
    return records, warnings


def collect_local(cpu_interval=1.0):
    per_cpu = psutil.cpu_percent(interval=cpu_interval, percpu=True)
    memory = psutil.virtual_memory()
    volumes, warnings = get_volumes()
    boot = get_system_uptime()
    return {
        "environment": "WSL Linux guest" if is_wsl() else platform.system(),
        "hostname": platform.node(),
        "cpu_usage": round(statistics.mean(per_cpu), 1) if per_cpu else None,
        "ram_usage": memory.percent,
        "disk_usage": get_disk_usage(),
        "system_uptime": boot,
        "uptime_seconds": max(0, int(time.time() - boot)),
        "physical_cores": psutil.cpu_count(logical=False),
        "logical_processors": psutil.cpu_count(logical=True),
        "per_cpu": [{"id": i, "percent": value} for i, value in enumerate(per_cpu)],
        "memory": {
            "total_bytes": memory.total,
            "available_bytes": memory.available,
            "used_bytes": memory.total - memory.available,
            "percent": memory.percent,
        },
        "volumes": volumes,
        "processors": None,
        "memory_modules": None,
        "physical_disks": None,
        "warnings": warnings,
    }


def collect_windows():
    executable = shutil.which("powershell.exe") or shutil.which("powershell")
    if not executable:
        raise RuntimeError("Windows PowerShell is not available. Use --host on Windows or WSL with interoperability enabled.")
    result = subprocess.run(
        [executable, "-NoProfile", "-NonInteractive", "-Command", WINDOWS_QUERY],
        capture_output=True, encoding="utf-8-sig", errors="replace", timeout=45,
        check=True,
    )
    data = json.loads(result.stdout)
    system_volume = next((v for v in data["volumes"]
                          if v["device"].upper() == data["system_drive"].upper()), None)
    data.update({
        "environment": "Windows host",
        "physical_cores": sum(p["cores"] or 0 for p in data["processors"]),
        "logical_processors": sum(p["threads"] or 0 for p in data["processors"]),
        "ram_usage": data["memory"]["percent"],
        "disk_usage": system_volume["percent"] if system_volume else None,
        "uptime_seconds": max(0, int(time.time() - data["system_uptime"])),
        "warnings": [] if data["per_cpu"] else ["Per-CPU performance counters unavailable."],
    })
    return data


WINDOWS_PROCESS_QUERY = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$rows = @(Get-Process -ErrorAction SilentlyContinue | ForEach-Object {
    try {
        $workingSet = [long]$_.WorkingSet64
        if ($workingSet -gt 0) {
            @{pid=[int]$_.Id; name=$_.ProcessName; rss_bytes=$workingSet}
        }
    } catch {
        # Processes can exit or become inaccessible while enumerating.
    }
})
ConvertTo-Json -InputObject $rows -Compress
"""


def rank_processes(rows, limit):
    """Sort by resident memory, breaking ties consistently by PID."""
    return sorted(rows, key=lambda row: (-row["rss_bytes"], row["pid"]))[:limit]


def get_top_processes(limit=10, host=False):
    if host:
        executable = shutil.which("powershell.exe") or shutil.which("powershell")
        if not executable:
            raise RuntimeError("Windows PowerShell is not available.")
        result = subprocess.run(
            [executable, "-NoProfile", "-NonInteractive", "-Command", WINDOWS_PROCESS_QUERY],
            capture_output=True, encoding="utf-8-sig", errors="replace",
            timeout=45, check=True,
        )
        rows = json.loads(result.stdout)
        return rank_processes(rows, limit)

    rows = []
    for process in psutil.process_iter(["pid", "name", "memory_info"]):
        try:
            info = process.info
            memory = info["memory_info"]
            if memory is not None and memory.rss > 0:
                rows.append({
                    "pid": info["pid"],
                    "name": info["name"] or "?",
                    "rss_bytes": memory.rss,
                })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return rank_processes(rows, limit)


def get_metrics(*, host=False, processes=False, top=10, cpu_interval=1.0):
    """Return one JSON-compatible snapshot.

    cpu_interval is the local CPU sampling duration in seconds.
    Windows host collection uses PowerShell performance counters instead.
    """
    if not math.isfinite(cpu_interval) or cpu_interval <= 0:
        raise ValueError("cpu_interval must be finite and greater than zero")

    if isinstance(top, bool) or not isinstance(top, int) or top < 1:
        raise ValueError("top must be a positive integer")

    data = (
        collect_windows()
        if host
        else collect_local(cpu_interval=cpu_interval)
    )

    if processes:
        try:
            data["processes"] = get_top_processes(top, host=host)
        except (
            RuntimeError,
            OSError,
            subprocess.SubprocessError,
            ValueError,
        ) as exc:
            data["processes"] = []
            data.setdefault("warnings", []).append(
                f"Cannot collect process memory: {exc}"
            )

    return data
