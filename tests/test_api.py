import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from sysmon import get_metrics, get_top_processes


class TestPublicAPI(unittest.TestCase):

    def setUp(self):
        self.sample = {
            "hostname": "test-server",
            "environment": "Linux",
            "cpu_usage": 12.5,
            "ram_usage": 35.6,
            "disk_usage": 62.1,
            "uptime_seconds": 3600,
            "warnings": [],
        }

    @patch("sysmon.metrics.collect_local")
    def test_get_metrics(self, collect):
        collect.return_value = self.sample

        result = get_metrics()

        self.assertEqual(result, self.sample)
        collect.assert_called_once_with(cpu_interval=1.0)

    @patch("sysmon.metrics.collect_local")
    def test_custom_cpu_interval(self, collect):
        collect.return_value = self.sample

        get_metrics(cpu_interval=0.25)

        collect.assert_called_once_with(cpu_interval=0.25)

    @patch("sysmon.metrics.collect_windows")
    def test_host_metrics(self, collect):
        collect.return_value = self.sample

        result = get_metrics(host=True)

        self.assertEqual(result, self.sample)
        collect.assert_called_once_with()

    @patch("sysmon.metrics.get_top_processes")
    @patch("sysmon.metrics.collect_local")
    def test_metrics_with_processes(self, collect, processes):
        collect.return_value = self.sample

        processes.return_value = [
            {
                "pid": 123,
                "name": "python",
                "rss_bytes": 1048576,
            }
        ]

        result = get_metrics(processes=True, top=5)

        self.assertEqual(
            result["processes"],
            processes.return_value,
        )

        processes.assert_called_once_with(5, host=False)

    @patch("sysmon.metrics.get_top_processes")
    @patch("sysmon.metrics.collect_local")
    def test_process_collection_failure(self, collect, processes):
        collect.return_value = self.sample

        processes.side_effect = RuntimeError(
            "Collection failed"
        )

        result = get_metrics(processes=True)

        self.assertEqual(result["processes"], [])
        self.assertTrue(result["warnings"])
        self.assertIn(
            "Collection failed",
            result["warnings"][0],
        )

    @patch("sysmon.metrics.get_top_processes")
    @patch("sysmon.metrics.collect_local")
    def test_processes_excluded_by_default(self, collect, processes):
        collect.return_value = self.sample

        result = get_metrics()

        self.assertNotIn("processes", result)
        processes.assert_not_called()

    def test_invalid_cpu_interval(self):
        for value in (0, -1, float("nan"), float("inf")):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    get_metrics(cpu_interval=value)

    def test_invalid_top(self):
        for value in (0, -1, 1.5, True, "5"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    get_metrics(top=value)

    @patch("sysmon.metrics.collect_local")
    def test_json_serializable(self, collect):
        collect.return_value = self.sample

        result = get_metrics()
        encoded = json.dumps(result, allow_nan=False)

        self.assertEqual(json.loads(encoded), self.sample)

    @patch("sysmon.metrics.collect_local")
    def test_no_stdout_output(self, collect):
        collect.return_value = self.sample

        stdout = io.StringIO()

        with redirect_stdout(stdout):
            get_metrics()

        self.assertEqual(stdout.getvalue(), "")

    def test_public_process_function(self):
        self.assertTrue(callable(get_top_processes))


if __name__ == "__main__":
    unittest.main()