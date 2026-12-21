import csv
import json
from pathlib import Path
from uuid import uuid4
import shutil
import unittest
from unittest.mock import patch
import collect
import report


class Offline(unittest.TestCase):
    def setUp(self):
        self.data = collect.collect("unavailable")

    @patch("collect.query", return_value="installed\ttool\t1:2-3\tamd64\ta | b\t\n")
    def test_deb(self, query):
        self.data["host"]["os"] = "ubuntu"
        collect.native(self.data)
        self.assertEqual(self.data["packages"][0]["version"], "1:2-3")
        self.assertEqual([d["alternative_group"] for d in self.data["dependencies"]], ["0", "0"])

    @patch("collect.query", return_value="tool\t0:2-3\tx86_64\ta b \n")
    def test_rpm(self, query):
        self.data["host"]["os"] = "amzn"
        collect.native(self.data)
        self.assertEqual(self.data["packages"][0]["manager"], "rpm")
        self.assertEqual(len(self.data["dependencies"]), 2)

    @patch("collect.query", side_effect=["a.service disabled\nx@secret.service static\n",
                                       "Id=a.service\nActiveState=active\nMainPID=0\n"])
    def test_units(self, query):
        collect.services(self.data)
        self.assertNotIn("secret", json.dumps(self.data))
        row, = self.data["services"]
        self.assertEqual((row["unit_file_state"], row["active_state"], row["exe_state"]),
                         ("disabled", "active", "no_pid"))

    @patch("collect.Path.read_text", side_effect=PermissionError)
    def test_denied(self, read):
        self.assertEqual(collect.executable(100), (None, "denied"))

    def test_export(self):
        root = Path(__file__).parent / ("test-" + uuid4().hex)
        root.mkdir()
        try:
            report.export(root, "demo", {"a": json.dumps(self.data), "b": "unreachable"})
            with (root / "demo/coverage.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 16)
            self.assertEqual(rows[-1]["status"], "unreachable")
            self.assertEqual(report.cell(" +123"), "' +123")
            with self.assertRaises(FileExistsError):
                report.export(root, "demo", {"a": "unavailable"})
            with self.assertRaises(ValueError):
                report.export(root, "../x", {"b": "unavailable"})
        finally:
            shutil.rmtree(root)
