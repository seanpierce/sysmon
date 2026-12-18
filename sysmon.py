import argparse
import psutil
from datetime import datetime
import time
import signal
import sys

def get_cpu_usage():
    """Returns the current CPU usage percentage."""
    return psutil.cpu_percent(interval=1)

def get_ram_usage():
    """Returns the current RAM usage percentage."""
    ram = psutil.virtual_memory()
    return ram.percent

def get_disk_usage():
    """Returns the current disk usage percentage."""
    disk = psutil.disk_usage('/')
    return disk.percent

def get_system_uptime():
    """Returns the total time the system has been running."""
    uptime = datetime.now() - datetime.fromtimestamp(psutil.boot_time())
    return uptime

def main():
    """Main function to parse arguments and display system information."""
    parser = argparse.ArgumentParser(description='System Monitor')
    parser.add_argument('--json', action='store_true', help='Output in JSON format')
    parser.add_argument('--watch', action='store_true', help='Enable continuous monitoring mode')
    parser.add_argument('--interval', type=int, default=5, help='Interval in seconds for continuous monitoring (default: 5)')
    args = parser.parse_args()

    def signal_handler(sig, frame):
        print("\nExiting...")
        sys.exit(0)

    if args.watch:
        signal.signal(signal.SIGINT, signal_handler)
        while True:
            data = {
                'cpu_usage': get_cpu_usage(),
                'ram_usage': get_ram_usage(),
                'disk_usage': get_disk_usage(),
                'system_uptime': get_system_uptime()
            }

            if args.json:
                import json
                print(json.dumps(data, indent=4))
            else:
                print(f"CPU Usage: {data['cpu_usage']}%")
                print(f"RAM Usage: {data['ram_usage']}%")
                print(f"Disk Usage: {data['disk_usage']}%")
                print(f"System Uptime: {data['system_uptime']}")
                print("-" * 40)

            time.sleep(args.interval)
    else:
        data = {
            'cpu_usage': get_cpu_usage(),
            'ram_usage': get_ram_usage(),
            'disk_usage': get_disk_usage(),
            'system_uptime': get_system_uptime()
        }

        if args.json:
            import json
            data['system_uptime'] = str(data['system_uptime'])
            print(json.dumps(data, indent=4))
        else:
            print(f"CPU Usage: {data['cpu_usage']}%")
            print(f"RAM Usage: {data['ram_usage']}%")
            print(f"Disk Usage: {data['disk_usage']}%")
            print(f"System Uptime: {data['system_uptime']}")

if __name__ == '__main__':
    main()
