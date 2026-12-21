"""SysMon: Linux/WSL metrics and optional Windows host inventory."""

import argparse
import json
import math
import os
import platform
import shutil
import statistics
import subprocess
import sys
import time
from datetime import timedelta
from importlib.metadata import version
from pathlib import Path

import psutil

try:
    from rich.console import Console
    from rich.text import Text
except ImportError:
    Console = Text = None

GIB = 1024 ** 3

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


def get_utilization_color(percent):
    if percent < 70:
        return "green"
    if percent < 90:
        return "yellow"
    return "red"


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


def collect_local():
    per_cpu = psutil.cpu_percent(interval=1, percpu=True)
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


def gib(value):
    return "n/a" if value is None else f"{value / GIB:.1f} GiB"


def meter(percent, width=24):
    if percent is None:
        return " " * width, "n/a", "white"
    filled = round(max(0, min(100, percent)) * width / 100)
    return "█" * filled + "░" * (width-filled), f"{percent:5.1f}%", get_utilization_color(percent)


def render(data, console=None):
    """Create a single static snapshot, optionally styled with Rich."""
    if console is None and Console is not None:
        console = Console(markup=False, highlight=False)

    def line(value="", style=None):
        if console is None:
            print(value)
        else:
            console.print(value, style=style, markup=False, highlight=False)

    def bar(label, value, detail=""):
        blocks, percentage, color = meter(value)
        prefix = f"{label:<18} "
        suffix = f" {percentage}  {detail}".rstrip()
        if console is None:
            line(prefix + blocks + suffix)
        else:
            row = Text(prefix)
            row.append(blocks, style=color)
            row.append(suffix)
            console.print(row)

    line(f"SysMon | {data['hostname']} | {data['environment']}", "bold")
    line(f"Uptime: {timedelta(seconds=data['uptime_seconds'])}")
    line()
    line(f"PROCESSOR ({data['physical_cores']} cores / {data['logical_processors']} logical)", "bold")
    for cpu in data.get("processors") or []:
        line(f"  {cpu['name']} ({cpu['socket']})")
    bar("CPU total", data["cpu_usage"])
    for cpu in data["per_cpu"]:
        bar(f"CPU {cpu['id']:02}", cpu["percent"])
    line()
    memory = data["memory"]
    line("MEMORY", "bold")
    bar("RAM", data["ram_usage"], f"{gib(memory['used_bytes'])} / {gib(memory['total_bytes'])}")
    line(f"Available: {gib(memory['available_bytes'])}")
    if data["memory_modules"] is not None:
        line("Physical memory modules:")
        for dimm in data["memory_modules"]:
            line(f"  {dimm['slot'] or '?'} | {gib(dimm['capacity_bytes'])} | "
                 f"{dimm['manufacturer'] or '?'} | {dimm['configured_speed'] or '?'} MT/s")
    line()
    line("MOUNTED VOLUMES", "bold")
    for volume in data["volumes"]:
        label = volume.get("label") or volume["device"]
        line(f"  {volume['mountpoint']} — {label} ({volume['fstype'] or '?'})")
        bar("  Usage", volume["percent"],
            f"{gib(volume['used_bytes'])} / {gib(volume['total_bytes'])}")
    if data["physical_disks"] is not None:
        line()
        line("PHYSICAL DISKS", "bold")
        for disk in data["physical_disks"]:
            line(f"  {disk['model']} | {gib(disk['capacity_bytes'])} | {disk['interface'] or '?'}")
    elif data["environment"] == "WSL Linux guest":
        line()
        line("Use --host to inspect physical Windows CPUs, RAM modules and disks.")
    if "processes" in data:
        line()
        line("TOP PROCESSES BY MEMORY", "bold")
        line(f"{'PID':>7}  {'PROCESS':<28} {'RAM (MiB)':>11} {'% RAM':>7}")
        total = memory["total_bytes"]
        if not data["processes"]:
            line("  No process memory readings available.")
        for process in data["processes"]:
            name = "".join(ch if ch.isprintable() else "?" for ch in str(process["name"]))
            rss = process["rss_bytes"]
            percent = f"{100 * rss / total:6.1f}%" if total else "    n/a"
            line(f"{process['pid']:7d}  {name[:28]:<28} {rss / 1024**2:11.1f} {percent}")
        line("Resident memory / working set; shared pages may be counted by multiple processes.")
    for warning in data.get("warnings", []):
        line(f"Warning: {warning}", "yellow")


def positive_interval(value):
    try:
        interval = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError("interval must be a number") from None
    if not math.isfinite(interval) or interval <= 0:
        raise argparse.ArgumentTypeError("interval must be finite and greater than zero")
    return interval


def positive_count(value):
    try:
        count = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("process count must be an integer") from None
    if count < 1:
        raise argparse.ArgumentTypeError("process count must be at least 1")
    return count


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=f"SysMon {version('seanpierce-sysmon')}")
    parser.add_argument("--json", action="store_true", help="Output JSON (one object per sample in watch mode)")
    parser.add_argument("--watch", action="store_true", help="Continuously refresh statistics")
    parser.add_argument("--interval", type=positive_interval, default=5.0, help="Seconds between samples (default 5)")
    parser.add_argument("--host", action="store_true", help="Collect Windows host data using PowerShell")
    parser.add_argument("--processes", action="store_true", help="Show processes ranked by resident memory")
    parser.add_argument("--top", type=positive_count, default=10, help="Number of processes to display (default 10; use with --processes)")
    args = parser.parse_args(argv)
    collect = collect_windows if args.host else collect_local
    console = Console(markup=False, highlight=False) if Console is not None and not args.json else None

    try:
        while True:
            data = collect()
            if args.processes:
                try:
                    data["processes"] = get_top_processes(args.top, host=args.host)
                except (RuntimeError, OSError, subprocess.SubprocessError, ValueError) as exc:
                    data["processes"] = []
                    data.setdefault("warnings", []).append(f"Cannot collect process memory: {exc}")
            if args.json:
                print(json.dumps(data, allow_nan=False), flush=True)
            else:
                if args.watch and sys.stdout.isatty():
                    if console is not None:
                        console.clear()
                    else:
                        print("\033[2J\033[H", end="")
                render(data, console)
                if args.watch and not sys.stdout.isatty():
                    print()
            if not args.watch:
                return 0
            time.sleep(args.interval)
    except KeyboardInterrupt:
        return 0
    except (OSError, RuntimeError, subprocess.SubprocessError, ValueError) as exc:
        message = getattr(exc, "stderr", None) or str(exc)
        print(f"SysMon: {message.strip()}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
