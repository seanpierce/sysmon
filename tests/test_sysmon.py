import io
import json
import subprocess
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch, MagicMock

from sysmon import cli as sysmon


class TestSysMon(unittest.TestCase):
    @patch("sysmon.metrics.psutil.cpu_percent", return_value=50)
    def test_get_cpu_usage(self, mock_cpu):
        self.assertEqual(sysmon.get_cpu_usage(), 50)
        mock_cpu.assert_called_once_with(interval=1)

    @patch("sysmon.metrics.psutil.virtual_memory")
    def test_get_ram_usage(self, mock_memory):
        mock_memory.return_value.percent = 50
        self.assertEqual(sysmon.get_ram_usage(), 50)

    @patch("sysmon.metrics.psutil.disk_usage")
    def test_get_disk_usage(self, mock_disk):
        mock_disk.return_value.percent = 50
        self.assertEqual(sysmon.get_disk_usage(), 50)

    @patch("sysmon.metrics.psutil.boot_time", return_value=1633072800)
    def test_get_system_uptime(self, mock_boot):
        self.assertEqual(sysmon.get_system_uptime(), 1633072800)

    def test_utilization_color_thresholds(self):
        for percent, expected in [(0, "green"), (69.9, "green"),
                                  (70, "yellow"), (89.9, "yellow"),
                                  (90, "red"), (100, "red")]:
            with self.subTest(percent=percent):
                self.assertEqual(sysmon.get_utilization_color(percent), expected)

    @patch("sysmon.metrics.psutil.cpu_percent", return_value=[0.4, 95.0])
    @patch("sysmon.metrics.psutil.virtual_memory")
    @patch("sysmon.metrics.get_volumes", return_value=([], []))
    @patch("sysmon.metrics.get_disk_usage", return_value=78.9)
    @patch("sysmon.metrics.get_system_uptime", return_value=1633072800)
    def test_local_collection(self, mock_boot, mock_disk, mock_volumes, mock_mem, mock_cpu):
        mock_mem.return_value = MagicMock(percent=35.6, total=1000, available=644)
        data = sysmon.collect_local()
        self.assertEqual(data["cpu_usage"], 47.7)
        self.assertEqual(data["per_cpu"], [{"id": 0, "percent": 0.4}, {"id": 1, "percent": 95.0}])
        self.assertEqual(data["ram_usage"], 35.6)
        self.assertEqual(data["disk_usage"], 78.9)
        self.assertEqual(data["system_uptime"], 1633072800)
        self.assertIsNone(data["memory_modules"])
        mock_cpu.assert_called_once_with(interval=1, percpu=True)

    def test_volume_access_errors_and_duplicates(self):
        good = MagicMock(mountpoint="/data", device="/dev/sda", fstype="ext4")
        bad = MagicMock(mountpoint="/bad", device="/dev/sdb", fstype="ext4")
        with patch("sysmon.metrics.is_wsl", return_value=False), \
             patch("sysmon.metrics.psutil.disk_partitions", return_value=[good, good, bad]), \
             patch("sysmon.metrics.psutil.disk_usage", side_effect=[
                 MagicMock(total=100, used=20, free=80, percent=20),
                 PermissionError("denied")]):
            volumes, warnings = sysmon.get_volumes()
        self.assertEqual(len(volumes), 1)
        self.assertEqual(volumes[0]["percent"], 20)
        self.assertEqual(len(warnings), 1)

    def sample(self):
        return {
            "hostname": "test", "environment": "Linux",
            "uptime_seconds": 100, "system_uptime": 1633072800,
            "physical_cores": 1, "logical_processors": 2,
            "cpu_usage": 47.7, "ram_usage": 35.6, "disk_usage": 78.9,
            "per_cpu": [{"id": 0, "percent": 0.4}, {"id": 1, "percent": 95.0}],
            "memory": {"total_bytes": 1000, "available_bytes": 644, "used_bytes": 356},
            "volumes": [], "processors": None, "memory_modules": None,
            "physical_disks": None, "warnings": [],
        }

    def test_main_json(self):
        stdout = io.StringIO()
        with patch("sysmon.metrics.collect_local", return_value=self.sample()), redirect_stdout(stdout):
            self.assertEqual(sysmon.main(["--json"]), 0)
        self.assertEqual(json.loads(stdout.getvalue()), self.sample())

    def test_main_human_readable(self):
        stdout = io.StringIO()
        with patch("sysmon.metrics.collect_local", return_value=self.sample()), \
             patch("sysmon.cli.Console", None), redirect_stdout(stdout):
            self.assertEqual(sysmon.main([]), 0)
        output = stdout.getvalue()
        self.assertEqual(output.count("CPU total"), 1)
        self.assertEqual(output.count("CPU 00"), 1)
        self.assertEqual(output.count("CPU 01"), 1)
        self.assertIn("0.4%", output)
        self.assertIn("95.0%", output)

    @patch("sysmon.metrics.shutil.which", return_value="powershell.exe")
    @patch("sysmon.metrics.subprocess.run")
    def test_windows_collection_mocked(self, run, which):
        payload = {
            "hostname": "DELL", "processors": [{"cores": 8, "threads": 16}],
            "per_cpu": [{"id": 0, "percent": 10.0}], "cpu_usage": 10.0,
            "memory": {"percent": 45.0}, "memory_modules": [{"capacity_bytes": 16 * sysmon.GIB}],
            "volumes": [{"device": "C:", "percent": 40.0}], "physical_disks": [{"model": "SSD"}],
            "system_drive": "C:", "system_uptime": 1633072800,
        }
        run.return_value = subprocess.CompletedProcess([], 0, json.dumps(payload), "")
        data = sysmon.collect_windows()
        self.assertEqual(data["physical_cores"], 8)
        self.assertEqual(data["logical_processors"], 16)
        self.assertEqual(data["disk_usage"], 40.0)
        self.assertEqual(data["ram_usage"], 45.0)
        self.assertEqual(data["environment"], "Windows host")
        self.assertEqual(len(data["memory_modules"]), 1)
        self.assertEqual(len(data["physical_disks"]), 1)
        self.assertTrue(run.call_args.kwargs["check"])

    def test_invalid_interval(self):
        for value in ("0", "-1", "nan", "inf"):
            with self.subTest(value=value), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    sysmon.main(["--interval", value])


    def test_rank_processes(self):
        rows = [{"pid": 3, "name": "c", "rss_bytes": 100},
                {"pid": 2, "name": "b", "rss_bytes": 200},
                {"pid": 1, "name": "a", "rss_bytes": 200}]
        self.assertEqual([r["pid"] for r in sysmon.rank_processes(rows, 2)], [1, 2])

    def test_local_process_collection(self):
        a = MagicMock(info={"pid": 2, "name": "small", "memory_info": MagicMock(rss=100)})
        b = MagicMock(info={"pid": 3, "name": "large", "memory_info": MagicMock(rss=300)})
        c = MagicMock(info={"pid": 4, "name": "unknown", "memory_info": None})
        with patch("sysmon.metrics.psutil.process_iter", return_value=[a, b, c]):
            self.assertEqual(sysmon.get_top_processes(1), [{"pid": 3, "name": "large", "rss_bytes": 300}])

    def test_windows_process_collection(self):
        rows = [{"pid": 10, "name": "Code", "rss_bytes": 100},
                {"pid": 20, "name": "vmmemWSL", "rss_bytes": 1000}]
        with patch("sysmon.metrics.shutil.which", return_value="powershell.exe"), \
             patch("sysmon.metrics.subprocess.run", return_value=subprocess.CompletedProcess([], 0, json.dumps(rows), "")):
            self.assertEqual(sysmon.get_top_processes(1, host=True), [rows[1]])

    def test_host_processes_json(self):
        rows = [{"pid": 20, "name": "vmmemWSL", "rss_bytes": 1000}]
        stdout = io.StringIO()
        with patch("sysmon.metrics.collect_windows", return_value=self.sample()), \
             patch("sysmon.metrics.get_top_processes", return_value=rows) as collect, redirect_stdout(stdout):
            self.assertEqual(sysmon.main(["--host", "--processes", "--top", "5", "--json"]), 0)
        collect.assert_called_once_with(5, host=True)
        self.assertEqual(json.loads(stdout.getvalue())["processes"], rows)

    def test_process_rendering(self):
        data = self.sample()
        data["processes"] = [{"pid": 123, "name": "test-worker", "rss_bytes": 1048576}]
        stdout = io.StringIO()
        with patch("sysmon.cli.Console", None), redirect_stdout(stdout):
            sysmon.render(data)
        self.assertIn("TOP PROCESSES BY MEMORY", stdout.getvalue())
        self.assertIn("test-worker", stdout.getvalue())
        self.assertIn("1.0", stdout.getvalue())

    def test_invalid_top(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            sysmon.main(["--processes", "--top", "0"])


if __name__ == "__main__":
    unittest.main()
