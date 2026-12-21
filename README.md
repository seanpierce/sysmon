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

SysMon requires Python 3.10 or newer.

### Using pipx (Recommended)

Install SysMon directly from GitHub:

    pipx install git+https://github.com/seanpierce/sysmon.git

SysMon and its dependencies are installed in an isolated
Python environment. The sysmon command is available from
any directory without activating a virtual environment.

### Using pip

Install into an active Python environment:

    pip install git+https://github.com/seanpierce/sysmon.git

### Development Installation

Clone the repository:

    git clone https://github.com/seanpierce/sysmon.git
    cd sysmon

Create and activate a virtual environment:

    python3 -m venv .venv
    source .venv/bin/activate

On Windows PowerShell:

    python -m venv .venv
    .venv\Scripts\Activate.ps1

Install the application in editable mode:

    python -m pip install -e .

### Updating

If installed directly from GitHub using pipx:

    pipx upgrade seanpierce-sysmon

### Uninstalling

    pipx uninstall seanpierce-sysmon

## Usage

### Basic System Monitoring

Display a snapshot of the current operating environment:

    sysmon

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

    sysmon --host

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

    sysmon --processes

To monitor Windows processes from WSL:

    sysmon --host --processes

Specify a custom number of processes:

    sysmon --host --processes --top 25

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

    sysmon --watch

By default, SysMon waits five seconds between samples.

Specify a custom interval:

    sysmon --watch --interval 10

Continuously monitor Windows hardware and processes:

    sysmon --host --processes --watch --interval 5

Press Ctrl+C to stop monitoring.

### JSON Output

SysMon supports structured JSON output for scripting,
automation, and integration with external applications.

    sysmon --json

Retrieve Windows hardware and process information as JSON:

    sysmon --host --processes --json

Format JSON output for readability:

    sysmon --host --json | python3 -m json.tool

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
| --version | Display the installed version |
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

- Python 3.10 or newer (3.12 recommended).
- psutil.
- Rich.
- Windows PowerShell for Windows host monitoring.

Python package dependencies are installed automatically.
Windows host monitoring from WSL requires interoperability.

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
