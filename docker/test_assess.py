import subprocess
import unittest
from unittest.mock import patch

import assess


class HybridTests(unittest.TestCase):
    @patch("assess.run")
    def test_negotiated(self, run):
        run.side_effect = ["29.0 1.48 28.0 1.24 1.48", "overlay2"]
        self.assertEqual(assess.probe()["api"], "1.48")
        for call in run.call_args_list:
            self.assertEqual(call[0][0], assess.CLI)
            self.assertIn("unix:///var/run/docker.sock", call[0])

    @patch("assess.run")
    def test_block(self, run):
        for answer in ("29 1.9 28 1.24 1.48", "29 1.55 28 1.24 1.48", "missing"):
            run.return_value = answer
            with self.assertRaises(ValueError):
                assess.probe()
        run.side_effect = subprocess.TimeoutExpired("docker", 15)
        with self.assertRaises(subprocess.TimeoutExpired):
            assess.probe()

    @patch("assess.run")
    def test_owners(self, run):
        run.side_effect = ["docker.io: /usr/bin/dockerd", "install ok installed docker.io 27",
                           "containerd 2.1-1"]
        self.assertEqual(assess.owner("dpkg", "/usr/bin/dockerd"), "docker.io 27")
        self.assertEqual(assess.owner("rpm", "/usr/bin/containerd"), "containerd 2.1-1")
        with self.assertRaises(ValueError):
            assess.owner("rpm", "/nix/store/other/runc")

    @patch("assess.socket.gethostname", return_value="lab01")
    @patch("assess.run")
    def test_wrong_host(self, run, _):
        self.assertEqual(assess.main("lab02"), 2)
        run.assert_not_called()
