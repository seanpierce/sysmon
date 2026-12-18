# SysMon - System Monitor

SysMon is a Python command-line application that reports CPU utilization, RAM usage, disk usage, and system uptime using the `psutil` library. It supports an optional `--json` argument to output the data in JSON format and a `--watch` flag for continuous monitoring with a customizable interval.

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

To enable continuous monitoring mode with a 5-second interval, use the `--watch` flag:

```bash
python sysmon.py --watch
```

To specify a custom interval, use the `--interval` argument:

```bash
python sysmon.py --watch --interval 10
```

## Core Functionality

SysMon provides the following core functionalities:

- **CPU Utilization**: Monitors the current CPU usage percentage.
- **RAM Usage**: Monitors the current RAM usage percentage.
- **Disk Usage**: Monitors the current disk usage percentage.
- **System Uptime**: Displays the total time the system has been running.
- **Continuous Monitoring**: Continuously monitors system metrics at a specified interval.

## Requirements

- Python 3.x
- `psutil` library
- `argparse` library

## License

This project is licensed under the MIT License.
