# SysMon - System Monitor

SysMon is a Python command-line application that reports CPU utilization, RAM usage, disk usage, and system uptime using the `psutil` library. It supports an optional `--json` argument to output the data in JSON format.

## Installation

To use SysMon, you need to have Python installed on your system. You can install the required dependencies using pip:

```bash
pip install -r requirements.txt
```

## Usage
To run SysMon, use the following command:

```bash
python sysmon.py
```

By default, SysMon will output the system information in a human-readable format:

```bash
CPU Usage: 10.2%
RAM Usage: 35.6%
Disk Usage: 78.9%
System Uptime: 2 days, 5 hours, 30 minutes
```

To output the system information in JSON format, use the `--json` argument:

```bash
python sysmon.py --json
```

The output will be in JSON format:

```bash
{
    "cpu_usage": 10.2,
    "ram_usage": 35.6,
    "disk_usage": 78.9,
    "system_uptime": "2 days, 5 hours, 30 minutes"
}
```

## Core Functionality

SysMon provides the following core functionalities:

- **CPU Utilization**: Monitors the current CPU usage percentage.
- **RAM Usage**: Monitors the current RAM usage percentage.
- **Disk Usage**: Monitors the current disk usage percentage.
- **System Uptime**: Displays the total time the system has been running.

## Requirements

- Python 3.x
- `psutil` library
- `argparse` library

## License

This project is licensed under the MIT License.