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