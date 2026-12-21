"""Opt-in destructive lab rehearsal, one inventory alias at a time."""
import argparse
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def verify(host, code, output, fault=False, stable=False):
    rows = re.findall(r"^([\w-]+)\s+:\s+ok=([^\n]+)", output, re.M)
    if len(rows) != 1 or rows[0][0] != host:
        raise RuntimeError("Missing or unexpected target in recap")
    fields = dict(re.findall(r"(\w+)=(\d+)", "ok=" + rows[0][1]))
    expected = dict(unreachable="0", ignored="0", failed=str(int(fault)),
                    rescued=str(int(fault)))
    if stable:
        expected["changed"] = "0"
    if any(fields.get(k) != v for k, v in expected.items()):
        raise RuntimeError("Unexpected recap")
    if fault:
        if code != 2 or "Synthetic lab failure after activation" not in output or (
                "Stopping fleet rollout. Previous release=/opt/fleet/releases/A" not in output):
            raise RuntimeError("Missing evidence of controlled failure and recovery")
    elif code != 0:
        raise RuntimeError("Play failed")


def scenario(run):
    run("deploy", "A")
    run("deploy", "A", stable=True)
    run("update", "B", fault=True)
    run("health", "A", stable=True)
    run("update", "B")
    run("health", "B", stable=True)
    run("rollback", "A")
    run("rollback", "A", stable=True)
    run("health", "A", stable=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--approved-lab", required=True)
    host = parser.parse_args().approved_lab
    if not re.fullmatch(r"lab[A-Za-z0-9_-]+", host):
        parser.error("Supply one exact lab alias")

    def run(action, release, fault=False, stable=False):
        cmd = ["ansible-playbook", "-i", "ansible/lab.yml", "ansible/site.yml",
               "--limit", host, "-e", "fleet_confirm=approved-lab",
               "-e", "fleet_action=" + action, "-e", "fleet_release=" + release,
               "-e", "fleet_fail_health=" + str(fault).lower()]
        print(action, release, "fault" if fault else "", flush=True)
        result = subprocess.run(cmd, cwd=ROOT, text=True, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, env=dict(os.environ,
                                ANSIBLE_NOCOLOR="1", ANSIBLE_STDOUT_CALLBACK="default"))
        print(result.stdout)
        verify(host, result.returncode, result.stdout, fault, stable)

    scenario(run)
    print("Verified rollback to A on", host)


if __name__ == "__main__":
    main()
