"""Local, read-only Docker option B preflight. No remote Docker contexts."""
import argparse
import json
from pathlib import Path
import platform
import re
import socket
import subprocess
import sys

CLI = "/opt/fleet/current/docker-client/bin/docker"
SOCKET = "/var/run/docker.sock"


def run(*args):
    return subprocess.run(args, check=True, timeout=15, text=True,
                          env={"PATH": "/usr/bin:/bin", "HOME": "/dev/null",
                               "LC_ALL": "C"}, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()


def distro():
    fields = {}
    for line in Path("/etc/os-release").read_text().splitlines():
        key, _, val = line.partition("=")
        fields[key] = val.strip('"')
    if fields["ID"] in ("ubuntu", "debian"):
        return "dpkg"
    if fields["ID"] == "amzn" and fields["VERSION_ID"] == "2023":
        return "rpm"
    raise ValueError("unsupported OS")


def owner(manager, path):
    if not path.startswith(("/usr/bin/", "/usr/sbin/", "/bin/", "/sbin/")):
        raise ValueError("unexpected native location")
    if manager == "rpm":
        record = run("rpm", "-qf", "--queryformat",
                     "%{NAME} %{VERSION}-%{RELEASE}\\n", path)
    else:
        result = run("dpkg-query", "-S", path)
        name, sep, matched = result.partition(": ")
        if not sep or matched != path or not re.fullmatch(r"[a-z0-9][a-z0-9+.:_-]*", name):
            raise ValueError("unknown owner")
        record = run("dpkg-query", "-W", "-f=${Status} ${Package} ${Version}", name)
        prefix = "install ok installed "
        if not record.startswith(prefix):
            raise ValueError("package not installed")
        record = record[len(prefix):]
    if len(record.split()) != 2:
        raise ValueError("ambiguous package")
    return record


def native(manager, name):
    if name == "runc":
        path = Path("/usr/bin/runc").resolve(strict=True)
    else:
        unit = "docker" if name == "dockerd" else "containerd"
        pid = int(run("systemctl", "show", "--property=MainPID", "--value", unit + ".service"))
        if pid <= 0:
            raise ValueError("inactive daemon")
        proc = Path("/proc") / str(pid) / "exe"
        path = proc.resolve(strict=True)
        if not proc.samefile(path):
            raise ValueError("replaced binary")
    if path.name != name:
        raise ValueError("unexpected executable")
    return {"path": str(path), "package": owner(manager, str(path))}


def probe():
    args = (CLI, "--config", "/dev/null", "--host", "unix://" + SOCKET)
    # Select only version fields. Do not export registry or proxy information.
    values = run(*args, "version", "--format",
                 "{{.Client.Version}} {{.Client.APIVersion}} {{.Server.Version}} "
                 "{{.Server.MinAPIVersion}} {{.Server.APIVersion}}").split()
    client, negotiated, engine, minimum, maximum = values
    def api(value):
        if not re.fullmatch(r"[0-9]+[.][0-9]+", value):
            raise ValueError("unknown API")
        return tuple(map(int, value.split(".")))
    if not api(minimum) <= api(negotiated) <= api(maximum):
        raise ValueError("API mismatch")
    driver = run(*args, "info", "--format", "{{.Driver}}")
    if not re.fullmatch(r"[a-zA-Z0-9._-]+", driver):
        raise ValueError("unknown driver")
    return dict(client=client, engine=engine, api=negotiated,
                minimum=minimum, maximum=maximum, storage_driver=driver)


def main(host):
    if not host or host != socket.gethostname() or platform.system() != "Linux":
        return 2
    stage = "platform"
    try:
        manager = distro()
        report = {"manager": manager}
        for stage in ("dockerd", "containerd", "runc"):
            report[stage] = native(manager, stage)
        stage = "nix-cli"
        cli = str(Path(CLI).resolve(strict=True))
        if not cli.startswith("/nix/store/"):
            raise ValueError("unexpected CLI")
        report["cli"] = cli
        stage = "socket"
        if not Path(SOCKET).is_socket():
            raise ValueError("socket missing")
        stage = "version-info"
        report.update(probe())
    except (OSError, KeyError, ValueError, subprocess.SubprocessError):
        print(json.dumps({"status": "blocked", "stage": stage}))
        return 1
    print(json.dumps(dict(report, status="basic_api_ok")))
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--approved-lab", required=True)
    sys.exit(main(parser.parse_args().approved_lab))
