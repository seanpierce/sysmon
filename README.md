# SysMon - System Monitor

[![PyPI](https://img.shields.io/pypi/v/seanpierce-sysmon)](https://pypi.org/project/seanpierce-sysmon/)
[![Python](https://img.shields.io/pypi/pyversions/seanpierce-sysmon)](https://pypi.org/project/seanpierce-sysmon/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

SysMon is a lightweight, cross-platform Python command-line
application for monitoring system resources, inspecting
hardware, and identifying memory-intensive processes.

It supports Linux, Windows, and Windows Subsystem for
Linux (WSL), with a colorized terminal interface and
structured JSON output.

When running inside WSL, SysMon can also retrieve hardware
and utilization information directly from the Windows host
through PowerShell.

![SysMon Screenshot](https://raw.githubusercontent.com/seanpierce/sysmon/main/screenshot.png)

## Features

- Overall CPU utilization.
- Individual logical processor utilization.
- Physical core and logical processor counts.
- Total, used, and available system memory.
- Color-coded resource utilization meters.
- Mounted storage volume monitoring.
- Physical hardware inventory in Windows host mode.
- Individual physical RAM module information.
- Top processes ranked by memory consumption.
- System uptime.
- Continuous monitoring with configurable intervals.
- Machine-readable JSON output.
- Graceful termination with Ctrl+C.

## Installation

SysMon requires Python 3.10 or newer.

### Using pipx (Recommended)

```bash
pipx install seanpierce-sysmon
```

SysMon and its dependencies are installed in an isolated
Python environment. The `sysmon` command is available from
any directory without activating a virtual environment.

### Using pip

Install into an active Python environment:

```bash
pip install seanpierce-sysmon
```

### Using uv

```bash
uv tool install seanpierce-sysmon
```

### Installing from GitHub

Install directly from the latest source code:

```bash
pipx install git+https://github.com/seanpierce/sysmon.git
```

### Updating

```bash
pipx upgrade seanpierce-sysmon
```

### Uninstalling

```bash
pipx uninstall seanpierce-sysmon
```

## Quick Start

```bash
# Display system information
sysmon

# Monitor the Windows host from WSL
sysmon --host

# Display the top 10 memory-intensive processes
sysmon --processes

# Continuously monitor Windows resources and processes
sysmon --host --processes --watch

# Output machine-readable JSON
sysmon --json

# Display installed version
sysmon --version
```

## Python API

SysMon can also be used as an importable Python library,
allowing system metrics to be integrated into applications,
dashboards, automation scripts, and monitoring tools.

### Basic Usage

```python
from sysmon import get_metrics

metrics = get_metrics()

print(metrics["cpu_usage"])
print(metrics["ram_usage"])
print(metrics["disk_usage"])
print(metrics["uptime_seconds"])
```

### Custom CPU Sampling Interval

```python
metrics = get_metrics(cpu_interval=0.25)
```

The default local CPU sampling interval is one second.
Shorter intervals reduce collection time but may produce
less stable utilization measurements.

### Process Monitoring

```python
from sysmon import get_top_processes

processes = get_top_processes(limit=5)

for process in processes:
    print(process)
```

Process information can also be included in a complete
system snapshot:

```python
metrics = get_metrics(processes=True, top=5)
```

### Windows Host Monitoring

On Windows or WSL with PowerShell interoperability enabled:

```python
metrics = get_metrics(host=True)
```

### JSON Serialization

System metrics are returned as a JSON-compatible Python
dictionary.

```python
import json
from sysmon import get_metrics

print(json.dumps(get_metrics(), indent=2))
```

### API Parameters

| Parameter | Default | Description |
|---|---|---|
| `host` | `False` | Collect Windows host metrics |
| `processes` | `False` | Include process memory information |
| `top` | `10` | Maximum number of processes |
| `cpu_interval` | `1.0` | Local CPU sampling duration in seconds |

The Python API does not automatically start background
threads, print to the terminal, or require a running service.

## Documentation

For detailed usage instructions, command-line arguments, and operating environment information, see the [SysMon Wiki](https://github.com/seanpierce/sysmon/wiki).

## Requirements

- Python 3.10 or newer (3.12 recommended).
- psutil.
- Rich.
- Windows PowerShell for Windows host monitoring.

Python package dependencies are installed automatically.
Windows host monitoring from WSL requires interoperability.

## License

This project is licensed under the MIT License.