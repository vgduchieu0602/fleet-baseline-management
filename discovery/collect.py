"""Read only selected system fields and metadata, never execute discovered programs."""
import json
import os
from pathlib import Path
import re
import subprocess

TOKEN = r"[a-zA-Z0-9_.+~:%@-]{1,220}"
STORE = r"/nix/store/[0-9a-z]{32}-" + TOKEN
HOST = "os os_version kernel arch cpu_model vcpu ram_bytes"


def query(tool, *args):
    return subprocess.check_output(
        ["/usr/bin/" + tool, *args], timeout=45, stderr=subprocess.DEVNULL,
        env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "SYSTEMD_COLORS": "0"}
    ).decode("utf8")


def package(data, name, version, arch, manager, evidence, artifact=None):
    if not all(re.fullmatch(TOKEN, x) for x in (name, version or "-", arch or "-")):
        raise ValueError()
    key = "p" + str(len(data["packages"]) + 1)
    data["packages"].append(dict(package_id=key, name=name, version=version, arch=arch,
                                 manager=manager, evidence=evidence, artifact=artifact,
                                 origin=None, category=None, review="pending", scope="system"))
    return key


def native(data):
    distro = data["host"]["os"]
    if distro in ("ubuntu", "debian"):
        rows = query("dpkg-query", "-W", "-f=" +
                     "${db:Status-Status}\t${Package}\t${Version}\t${Architecture}\t${Depends}\t${Pre-Depends}\n")
        for row in rows.splitlines():
            state, name, version, arch, deps, pre = row.split("\t")
            if state != "installed":
                continue
            key = package(data, name, version, arch, "dpkg", "dpkg_db")
            for relation, raw in (("depends", deps), ("pre_depends", pre)):
                for i, group in enumerate(raw.split(",")):
                    for item in group.split("|"):
                        match = re.fullmatch(r"(" + TOKEN + r")(?: \(([<>=]+ [\w.+~:-]+)\))?", item.strip())
                        if match:
                            dependency(data, key, relation, *match.groups(),
                                       str(i) if "|" in group else None)
    elif distro == "amzn":
        rows = query("rpm", "-qa", "--qf",
                     r"%{NAME}\t%{EPOCHNUM}:%{VERSION}-%{RELEASE}\t%{ARCH}\t[%{REQUIRENAME} ]\n")
        for row in rows.splitlines():
            name, version, arch, deps = row.split("\t")
            key = package(data, name, version, arch, "rpm", "rpm_db")
            for dep in deps.split():
                if re.fullmatch(TOKEN, dep):
                    dependency(data, key, "requires", dep, None, None)
    else:
        raise ValueError()


def dependency(data, key, relation, name, constraint, group):
    data["dependencies"].append(dict(from_id=key, relation=relation, requirement=name,
                                      constraint=constraint, alternative_group=group,
                                      to_id=None, resolution="unresolved"))


def host(data):
    info = {}
    for line in Path("/etc/os-release").read_text().splitlines():
        key, _, value = line.partition("=")
        if key in ("ID", "VERSION_ID"):
            info[key] = value.strip('"')
    if info["ID"] not in ("ubuntu", "debian", "amzn") or not re.fullmatch(r"[0-9.]+", info["VERSION_ID"]):
        raise ValueError()
    if info["ID"] == "amzn" and info["VERSION_ID"] != "2023":
        raise ValueError()
    h = data["host"]
    h.update(os=info["ID"], os_version=info["VERSION_ID"], kernel=os.uname().release,
             arch=os.uname().machine, vcpu=os.cpu_count())
    with open("/proc/meminfo") as f:
        h["ram_bytes"] = int(f.readline().split()[1]) * 1024
    for line in query("lscpu").splitlines():
        if line.startswith("Model name:"):
            h["cpu_model"] = line.partition(":")[2].strip() or None
            break
    if not h["cpu_model"]:
        return "missing_model"


def disks(data):
    for i, row in enumerate(query("lsblk", "-bnd", "-o", "TYPE,SIZE").splitlines()):
        kind, size = row.split()
        if kind == "disk":
            data["disks"].append(dict(disk_id="disk" + str(i), parent_id=None, kind="disk",
                                      mount_alias=None, fs_type=None, size_bytes=int(size), available_bytes=None))
    stat = os.statvfs("/")
    data["disks"].append(dict(disk_id="root", parent_id=None, kind="filesystem",
                              mount_alias="root", fs_type=None, size_bytes=stat.f_blocks * stat.f_frsize,
                              available_bytes=stat.f_bavail * stat.f_frsize))
    return "root_and_disks_only"


def binaries(data, nix):
    folders = ("/nix/var/nix/profiles/default/bin", "/opt/fleet/current/common/bin",
               "/opt/fleet/current/web/bin", "/opt/fleet/current/docker-client/bin") if nix else ("/usr/local/bin", "/usr/local/sbin")
    seen = set()
    for folder in folders:
        try:
            entries = sorted(Path(folder).iterdir())
        except FileNotFoundError:
            continue
        for path in entries:
            if not re.fullmatch(TOKEN, path.name):
                continue
            resolved = os.path.realpath(str(path))
            if nix:
                if not re.fullmatch(STORE + "/(?:s?bin)/" + TOKEN, resolved):
                    continue
                output = resolved.rsplit("/", 2)[0]
                if output not in seen:
                    package(data, output.split("-", 1)[1], None, None, "nix", "store_label", output)
                    seen.add(output)
            elif resolved == str(path) and path.is_file() and os.access(str(path), os.X_OK):
                package(data, path.name, None, None, "unknown", "file_only", resolved)
    return "bin_only"


def executable(pid):
    if not pid:
        return None, "no_pid"
    proc = Path("/proc") / str(pid)
    try:
        def start():
            return (proc / "stat").read_text().rsplit(")", 1)[1].split()[19]
        before = start()
        target = os.readlink(str(proc / "exe"))
        if target.endswith(" (deleted)"):
            return None, "deleted"
        if not re.fullmatch(r"(?:(?:/usr)?(?:/local)?|" + STORE + r")/s?bin/" + TOKEN, target):
            return None, "redacted"
        if not os.path.samefile(str(proc / "exe"), target) or start() != before:
            return None, "raced"
        return target, "observed"
    except PermissionError:
        return None, "denied"
    except (OSError, IndexError):
        return None, "raced"


def services(data):
    units = {}
    partial = False
    for row in query("systemctl", "list-unit-files", "--type=service", "--no-legend", "--no-pager").splitlines():
        unit, state, *_ = row.split()
        units[unit] = {"UnitFileState": state}
    props = "Id,LoadState,UnitFileState,ActiveState,SubState,MainPID"
    for block in query("systemctl", "show", "--no-pager", "--property=" + props, "*.service").split("\n\n"):
        fields = dict(line.split("=", 1) for line in block.splitlines() if "=" in line)
        if fields.get("Id"):
            units.setdefault(fields["Id"], {}).update(fields)
    for unit, fields in sorted(units.items()):
        if not re.fullmatch(r"[A-Za-z0-9_.:-]+@?\.service", unit):
            partial = True
            continue
        pid = int(fields.get("MainPID", "0")) or None
        path, state = executable(pid) if "MainPID" in fields else (None, "unknown")
        partial |= state not in ("observed", "no_pid")
        data["services"].append(dict(unit=unit, load_state=fields.get("LoadState") or None,
            unit_file_state=fields.get("UnitFileState") or None, active_state=fields.get("ActiveState") or None,
            sub_state=fields.get("SubState") or None, main_pid=pid, exe_path=path, exe_state=state))
    if partial:
        return "limited_visibility"


def ownership(data):
    packages = data["packages"]
    for service in data["services"]:
        path = service["exe_path"]
        matches = []
        kind = "unknown"
        if path:
            try:
                if path.startswith("/nix/"):
                    kind = "store_output"
                    matches = [p for p in packages if p["manager"] == "nix" and path.startswith(p["artifact"] + "/")]
                elif data["host"]["os"] == "amzn":
                    kind = "db_path"
                    records = query("rpm", "-qf", "--qf", r"%{NAME} %{EPOCHNUM}:%{VERSION}-%{RELEASE} %{ARCH}\n", path).splitlines()
                    matches = [p for p in packages if p["manager"] == "rpm" and
                               "{name} {version} {arch}".format(**p) in records]
                elif data["host"]["os"] in ("ubuntu", "debian"):
                    kind = "db_path"
                    rows = query("dpkg-query", "-S", path).splitlines()
                    names = [row.split(": ", 1)[0].split(":")[0] for row in rows if row.endswith(": " + path)]
                    matches = [p for p in packages if p["manager"] == "dpkg" and p["name"] in names]
            except (OSError, subprocess.SubprocessError):
                kind = "unknown"
        for p in matches or [None]:
            data["ownership"].append(dict(unit=service["unit"], package_id=p["package_id"] if p else None,
                match=("ambiguous" if len(matches) > 1 else kind) if p else "unknown", evidence=service["exe_state"]))
    return "path_only"


def collect(missing=None):
    data = {k: [] for k in ("coverage", "disks", "packages", "services", "ownership", "dependencies")}
    data["host"] = dict.fromkeys(HOST.split())
    sources = {"host": host, "disks": disks, "native": native, "dependencies": lambda d: "declared_only",
               "nix": lambda d: binaries(d, True), "other": lambda d: binaries(d, False),
               "services": services, "ownership": ownership}
    for source, fn in sources.items():
        status, reason = missing, missing
        if missing is None:
            try:
                reason = fn(data)
                status = "partial" if reason else "ok"
            except PermissionError:
                status, reason = "denied", "permission"
            except (OSError, ValueError, KeyError, IndexError, subprocess.SubprocessError):
                status, reason = "unavailable", "probe_failed"
        data["coverage"].append(dict(source=source, scope="system", status=status, reason=reason))
    return data


if __name__ == "__main__":
    print(json.dumps(collect()))
