import re
import unittest
from datetime import datetime
from unittest.mock import patch
import sys
from io import StringIO
import sysmon

class TestSysMon(unittest.TestCase):

    def assertEqualIgnoringWhitespace(self, expected, actual):
        # Collapse all whitespace runs to a single space, then strip ends
        norm = lambda s: re.sub(r'\s+', ' ', s).strip()
        self.assertEqual(norm(expected), norm(actual))

    @patch('sysmon.psutil.cpu_percent')
    @patch('sysmon.psutil.virtual_memory')
    @patch('sysmon.psutil.disk_usage')
    @patch('sysmon.datetime')
    def test_get_cpu_usage(self, mock_datetime, mock_disk_usage, mock_virtual_memory, mock_cpu_percent):
        mock_cpu_percent.return_value = 10.2
        self.assertEqual(sysmon.get_cpu_usage(), 10.2)

    @patch('sysmon.psutil.cpu_percent')
    @patch('sysmon.psutil.virtual_memory')
    @patch('sysmon.psutil.disk_usage')
    @patch('sysmon.datetime')
    def test_get_ram_usage(self, mock_datetime, mock_disk_usage, mock_virtual_memory, mock_cpu_percent):
        mock_virtual_memory.return_value.percent = 35.6
        self.assertEqual(sysmon.get_ram_usage(), 35.6)

    @patch('sysmon.psutil.cpu_percent')
    @patch('sysmon.psutil.virtual_memory')
    @patch('sysmon.psutil.disk_usage')
    @patch('sysmon.datetime')
    def test_get_disk_usage(self, mock_datetime, mock_disk_usage, mock_virtual_memory, mock_cpu_percent):
        mock_disk_usage.return_value.percent = 78.9
        self.assertEqual(sysmon.get_disk_usage(), 78.9)

    @patch('sysmon.psutil.cpu_percent')
    @patch('sysmon.psutil.virtual_memory')
    @patch('sysmon.psutil.disk_usage')
    @patch('sysmon.datetime')
    def test_get_system_uptime(self, mock_datetime, mock_disk_usage, mock_virtual_memory, mock_cpu_percent):
        mock_datetime.now.return_value = datetime(2023, 10, 1, 12, 0, 0)
        mock_datetime.fromtimestamp.return_value = datetime(2023, 9, 29, 12, 0, 0)
        uptime = sysmon.get_system_uptime()
        self.assertEqual(str(uptime), '2 days, 0:00:00')

    @patch('sysmon.sys.stdout', new_callable=StringIO)
    @patch('sysmon.psutil.cpu_percent')
    @patch('sysmon.psutil.virtual_memory')
    @patch('sysmon.psutil.disk_usage')
    @patch('sysmon.datetime')
    def test_main_json(self, mock_datetime, mock_disk_usage, mock_virtual_memory, mock_cpu_percent, mock_stdout):
        mock_cpu_percent.return_value = 10.2
        mock_virtual_memory.return_value.percent = 35.6
        mock_disk_usage.return_value.percent = 78.9
        mock_datetime.now.return_value = datetime(2023, 10, 1, 12, 0, 0)
        mock_datetime.fromtimestamp.return_value = datetime(2023, 9, 29, 12, 0, 0)

        sys.argv = ['sysmon.py', '--json']
        sysmon.main()
        expected_output = '{\n"cpu_usage": 10.2, "ram_usage": 35.6, "disk_usage": 78.9, "system_uptime": "2 days, 0:00:00"\n}'
        self.assertEqualIgnoringWhitespace(mock_stdout.getvalue(), expected_output)

    @patch('sysmon.sys.stdout', new_callable=StringIO)
    @patch('sysmon.psutil.cpu_percent')
    @patch('sysmon.psutil.virtual_memory')
    @patch('sysmon.psutil.disk_usage')
    @patch('sysmon.datetime')
    def test_main_human_readable(self, mock_datetime, mock_disk_usage, mock_virtual_memory, mock_cpu_percent, mock_stdout):
        mock_cpu_percent.return_value = 10.2
        mock_virtual_memory.return_value.percent = 35.6
        mock_disk_usage.return_value.percent = 78.9
        mock_datetime.now.return_value = datetime(2023, 10, 1, 12, 0, 0)
        mock_datetime.fromtimestamp.return_value = datetime(2023, 9, 29, 12, 0, 0)

        sys.argv = ['sysmon.py']
        sysmon.main()
        expected_output = 'CPU Usage: 10.2%\nRAM Usage: 35.6%\nDisk Usage: 78.9%\nSystem Uptime: 2 days, 0:00:00\n'
        self.assertEqual(mock_stdout.getvalue(), expected_output)

if __name__ == '__main__':
    unittest.main()
