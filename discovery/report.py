"""Controller only. One directory per immutable snapshot."""
import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sys
from collect import collect, HOST

FIELDS = {
    "hosts": HOST,
    "coverage": "source scope status reason",
    "disks": "disk_id parent_id kind mount_alias fs_type size_bytes available_bytes",
    "packages": "package_id name version arch manager scope origin artifact category review evidence",
    "services": "unit load_state unit_file_state active_state sub_state main_pid exe_path exe_state",
    "ownership": "unit package_id match evidence",
    "dependencies": "from_id relation requirement constraint alternative_group to_id resolution"
}
PREFIX = "schema_version run_id host_id observed_at".split()


def cell(x):
    if isinstance(x, str):
        if not x or not x.isprintable():
            raise ValueError("invalid text")
        if x.startswith("'") or x.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + x
    elif x is not None and type(x) != int:
        raise ValueError("invalid type")
    return x


def export(root, run, probes):
    if not probes or not all(re.fullmatch("[a-zA-Z0-9_-]{1,64}", x) for x in [run, *probes]):
        raise ValueError("invalid id")
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    target = root / run
    staging = root / ("." + run)
    if target.exists():
        raise FileExistsError(run)
    staging.mkdir(parents=True, mode=0o777 if os.name == "nt" else 0o700)
    (staging / "hosts").mkdir()
    for table, fields in FIELDS.items():
        with (staging / (table + ".csv")).open("w", encoding="utf8", newline="") as f:
            csv.writer(f).writerow(PREFIX + fields.split())
    for alias, raw in sorted(probes.items()):
        data = collect(raw) if raw in ("unreachable", "unavailable") else json.loads(raw)
        if set(data) != set(FIELDS) - {"hosts"} | {"host"}:
            raise ValueError("unexpected payload")
        meta = ["0.1", run, alias, timestamp]
        data.update(zip(PREFIX, meta))
        for table, fields in FIELDS.items():
            rows = [data["host"]] if table == "hosts" else data[table]
            with (staging / (table + ".csv")).open("a", encoding="utf8", newline="") as f:
                writer = csv.writer(f)
                for row in rows:
                    if set(row) != set(fields.split()):
                        raise ValueError("unexpected columns")
                    writer.writerow([cell(x) for x in meta + [row[k] for k in fields.split()]])
        (staging / "hosts" / (alias + ".json")).write_text(json.dumps(data, indent=2), encoding="utf8")
    staging.rename(target)


if __name__ == "__main__":
    os.umask(0o077)
    if sys.stdin.readline().strip() != "fleet-v1":
        raise ValueError("expected fleet-v1 envelope")
    export(Path(__file__).parent / "reports", sys.argv[1], json.load(sys.stdin))
