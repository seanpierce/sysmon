# SysMon - System Monitor

SysMon is a lightweight, cross-platform Python command-line
application for monitoring system resources, inspecting
hardware, and identifying memory-intensive processes.

It supports Linux, Windows, and Windows Subsystem for
Linux (WSL), with a colorized terminal interface and
structured JSON output.

When running inside WSL, SysMon can also retrieve hardware
and utilization information directly from the Windows host
through PowerShell.

![screenshot](./screenshot.png "screenshot")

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

Clone or download the repository and navigate to the
project directory.

Create and activate a Python virtual environment:

    python -m venv .venv
    source .venv/bin/activate

On Windows PowerShell:

    .venv\Scripts\Activate.ps1

Install the dependencies:

    pip install -r requirements.txt

## Usage

### Basic System Monitoring

Display a snapshot of the current operating environment:

    python sysmon.py

SysMon displays CPU utilization, individual logical
processors, memory statistics, mounted storage volumes,
and system uptime.

Resource utilization is displayed using horizontal meters
with one decimal place of precision.

### Windows Host Monitoring

When running inside WSL, the default metrics represent
the Linux environment rather than the entire Windows
machine.

To monitor the Windows host, use the --host argument:

    python sysmon.py --host

Windows host mode additionally provides:

- Processor model and socket information.
- Physical CPU core counts.
- Physical memory module capacities.
- Memory manufacturer identifiers.
- Configured memory speeds.
- Windows storage volumes.
- Physical disk models and capacities.

This mode uses read-only PowerShell commands and Windows
CIM queries.

Windows PowerShell and WSL interoperability must be
available.

### Process Monitoring

Display the ten processes consuming the most resident
memory:

    python sysmon.py --processes

To monitor Windows processes from WSL:

    python sysmon.py --host --processes

Specify a custom number of processes:

    python sysmon.py --host --processes --top 25

Process information includes:

- Process ID (PID).
- Process name.
- Resident memory usage in MiB.
- Percentage of total visible system memory.

Shared memory may be counted against multiple processes.
Individual process memory percentages should therefore
not be summed to calculate total system memory usage.

### Continuous Monitoring

Enable continuous monitoring:

    python sysmon.py --watch

By default, SysMon waits five seconds between samples.

Specify a custom interval:

    python sysmon.py --watch --interval 10

Continuously monitor Windows hardware and processes:

    python sysmon.py --host --processes --watch --interval 5

Press Ctrl+C to stop monitoring.

### JSON Output

SysMon supports structured JSON output for scripting,
automation, and integration with external applications.

    python sysmon.py --json

Retrieve Windows hardware and process information as JSON:

    python sysmon.py --host --processes --json

Format JSON output for readability:

    python sysmon.py --host --json | python -m json.tool

JSON output includes aggregate utilization, individual
processor utilization, memory details, storage volumes,
and available hardware inventory.

Process information is included when --processes is used.

The system_uptime field contains a Unix boot timestamp
for backward compatibility. The uptime_seconds field
contains elapsed system uptime in seconds.

When JSON output is combined with continuous monitoring,
each sample is emitted as a separate JSON object on its
own line (newline-delimited JSON).

## Command-Line Arguments

| Argument | Description |
|----------|-------------|
| --host | Monitor the Windows host |
| --json | Output structured JSON |
| --watch | Enable continuous monitoring |
| --interval N | Delay between samples in seconds |
| --processes | Display processes ranked by memory |
| --top N | Number of processes to display |
| --help | Display available commands |

Default monitoring interval: 5 seconds.

Default process count: 10.

## Utilization Colors

Resource utilization meters use the following thresholds:

| Utilization | Color |
|-------------|-------|
| Below 70% | Green |
| 70% to below 90% | Yellow |
| 90% and above | Red |

Rich provides the colorized terminal interface. If Rich
is unavailable, SysMon falls back to plain-text output.

## Operating Environment

SysMon distinguishes between the local operating
environment and the Windows host.

| Feature | Local | Windows Host |
|---------|-------|--------------|
| CPU utilization | Yes | Yes |
| Per-processor utilization | Yes | Yes |
| System RAM utilization | Yes | Yes |
| Physical RAM inventory | No | Yes |
| Mounted storage volumes | Yes | Yes |
| Physical disk inventory | No | Yes |
| Process monitoring | Yes | Yes |
| System uptime | Yes | Yes |
| JSON output | Yes | Yes |

When running inside WSL, local metrics describe resources
visible to the Linux environment. Use --host to inspect
the Windows machine itself.

CPU utilization represents a sampled reading rather than
an instantaneous measurement.

Disk usage represents occupied storage capacity, not
disk activity or read/write throughput.

## Requirements

- Python 3.12 recommended.
- psutil.
- Rich (recommended for colorized output).
- Windows PowerShell for Windows host monitoring.

All other Python dependencies are part of the standard
library.

## Testing

Run the complete unit test suite:

    python -m unittest discover -s tests -v

The test suite covers:

- CPU, memory, and disk metric collection.
- System uptime.
- Utilization color thresholds.
- JSON serialization.
- Human-readable terminal output.
- Storage enumeration and inaccessible volumes.
- Windows hardware response parsing.
- Process collection and memory-based sorting.
- Command-line argument validation.

Windows-specific responses are mocked during unit testing.
Live Windows behavior should also be verified on a
Windows machine.

## License

This project is licensed under the MIT License.