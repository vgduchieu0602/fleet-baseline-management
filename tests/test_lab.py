import unittest
from lab import scenario, verify


class TestContract(unittest.TestCase):
    recap = "lab01 : ok=8 changed=0 unreachable=0 failed=0 skipped=3 rescued=0 ignored=0"

    def test_recap(self):
        verify("lab01", 0, self.recap, stable=True)
        for bad in ["", self.recap.replace("changed=0", "changed=1"),
                    self.recap.replace("lab01", "lab02"), self.recap + "\n" + self.recap]:
            with self.assertRaises(RuntimeError):
                verify("lab01", 0, bad, stable=True)

    def test_fault(self):
        failure = self.recap.replace("failed=0", "failed=1").replace("rescued=0", "rescued=1")
        with self.assertRaises(RuntimeError):
            verify("lab01", 2, failure, fault=True)
        verify("lab01", 2, "Synthetic lab failure after activation\n"
               "Stopping fleet rollout. Previous release=/opt/fleet/releases/A\n"
               + failure, fault=True)

    def test_order(self):
        calls = []
        scenario(lambda action, release, **flags: calls.append((action, release, flags)))
        self.assertEqual(calls[2:4], [("update", "B", {"fault": True}),
                                      ("health", "A", {"stable": True})])
        self.assertEqual(calls[-1], ("health", "A", {"stable": True}))
