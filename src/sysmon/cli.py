"""SysMon: Linux/WSL metrics and optional Windows host inventory."""

import argparse
import json
import math
import subprocess
import sys
import time
from datetime import timedelta
from importlib.metadata import version

from .metrics import (
    get_metrics,
    get_cpu_usage,
    get_ram_usage,
    get_disk_usage,
    get_system_uptime,
    is_wsl,
    disk_record,
    get_volumes,
    collect_local,
    collect_windows,
    rank_processes,
    get_top_processes,
)

try:
    from rich.console import Console
    from rich.text import Text
except ImportError:
    Console = Text = None

GIB = 1024 ** 3

def get_utilization_color(percent):
    if percent < 70:
        return "green"
    if percent < 90:
        return "yellow"
    return "red"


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
    console = Console(markup=False, highlight=False) if Console is not None and not args.json else None

    try:
        while True:
            data = get_metrics(
                host=args.host,
                processes=args.processes,
                top=args.top,
            )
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
