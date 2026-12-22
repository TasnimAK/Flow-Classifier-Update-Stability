"""Rebuild ordered source groups, local features, and paired source holdouts."""

from pathlib import Path
import csv, sys, subprocess, hashlib, json
from source.lab.frozen_features import COUNTERS, FEATURES, frozen_features
from source.historical.reconstruct_local_features import independent_decimal
import math

ROOT = Path(__file__).resolve().parent
RAW = COUNTERS + ("duration_seconds", "bidirectional")
GROUPS = {
    "Cridex": (7, "cridex_v2_20260407_"),
    "FTP": (6151, "ftp_v2_20260407_"),
    "Geodo": (667, "geodo_v2_20260407_"),
    "MySQL": (6948, "mysql_v2_20260407_"),
    "Htbot": (1650, "ustc_dp_htbot_"),
    "Miuref": (52, "ustc_dp_"),
    "Tinba": (8503, "Tinba::ustc_dp_"),
    "Zeus": (5190, "Zeus::ustc_dp_"),
    "Neris": (2787, "Neris::reid::2026-04-11::"),
}
LOCAL = {
    "facebook-graph": 44,
    "google-play": 56,
    "google-services": 50,
    "instagram": 198,
    "youtube": 23,
}
NEG = ("FTP", "MySQL")


def save(path, rows):
    with path.open("x", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def counters(row):
    if row.get("protocol", "UDP") != "UDP":
        raise ValueError("UDP input required")
    x = {key: int(row[key]) for key in COUNTERS}
    x["duration_seconds"] = format(float(row["duration_seconds"]), ".6f")
    x["bidirectional"] = int(row["bidirectional"])
    if x["bidirectional"] != int(min(x["packets_fwd"], x["packets_rev"]) > 0):
        raise ValueError("Invalid direction indicator")
    return x


def study_values(r):
    direct = frozen_features(r)
    p, q, b, h = [r[k] for k in COUNTERS]

    def fixed(v):
        return float(format(v, ".12f"))

    values = list(direct.values())
    values[2] = fixed((p + 1) / (q + 1)) / (fixed((b + 1) / (h + 1)) + 1e-6)
    values[3] = fixed(h / (q + 1)) * (1 - fixed(p / (p + q + 1)))
    out = {f: format(v, ".12f") for f, v in zip(FEATURES, values)}
    for f in FEATURES:
        if not math.isclose(float(out[f]), direct[f], abs_tol=1e-8, rel_tol=1e-8):
            raise ValueError(f)
    return out


def extract(src, dest, name, group, offline=False):
    path = src / (name + ".pcap")
    if not path.exists():
        path = src / (name + ".pcapng")
    if not path.is_file():
        raise FileNotFoundError(path)
    if offline:
        from source.offline import read_rows

        rows = read_rows(path)
        if not rows:
            raise ValueError("No UDP rows")
        save(dest, rows)
        return
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "source/extract_udp_flows.py"),
            "--pcap-path",
            str(path),
            "--member-name",
            name,
            "--split",
            group,
            "--out-csv",
            str(dest),
            "--out-status",
            str(dest.with_suffix(".txt")),
        ],
        check=True,
    )


def records(src, name, group):
    file = src / (name + ".csv")
    if not file.exists():
        matches = list(src.glob(name + "__*__flows.csv"))
        if len(matches) != 1:
            raise ValueError(f"Expected one counter file for {name}")
        file = matches[0]
    rows = load(file)
    for r in rows:
        if r.get("member_name", name).split("__")[0] != name:
            raise ValueError(name)
        if group != "local" and r.get("split", group) != group:
            raise ValueError(group)
    return [counters(r) for r in rows]


def build(src, out):
    out.mkdir(parents=True, exist_ok=False)
    raw = []
    local = []
    digests = {}
    for folder, groups in [("ustc", GROUPS), ("local", LOCAL)]:
        for name in groups:
            group = (
                "local"
                if folder == "local"
                else ("Benign" if name in NEG else "Malware")
            )
            rows = records(src / folder, name, group)
            count = LOCAL[name] if group == "local" else GROUPS[name][0]
            if len(rows) != count:
                raise ValueError((name, len(rows), count))
            digests[name] = hashlib.sha256(
                json.dumps(rows, separators=(",", ":")).encode()
            ).hexdigest()
            for j, row in enumerate(rows, 1):
                if group == "local":
                    fx = frozen_features(row)
                    if not all(
                        math.isclose(a, float(b), abs_tol=1e-12, rel_tol=1e-12)
                        for a, b in zip(fx.values(), independent_decimal(row))
                    ):
                        raise ValueError(name)
                    local.append(
                        dict(
                            app_name=name,
                            **row,
                            **{k: format(v, ".17g") for k, v in fx.items()},
                        )
                    )
                else:
                    raw.append(
                        dict(
                            combined_flow_id=GROUPS[name][1] + format(j, "06d"),
                            member_name=name,
                            split=group,
                            y=int(group == "Malware"),
                            **row,
                            **study_values(row),
                        )
                    )
    (out / "input_hashes.json").write_text(json.dumps(digests, indent=2))
    expected = json.loads((ROOT / "evidence/input_hashes.json").read_text())
    if digests != expected:
        raise ValueError(
            "Ordered counters differ for "
            + str([k for k in digests if digests[k] != expected.get(k)])
        )
    if (
        len(raw) != 31955
        or len(set(r["combined_flow_id"] for r in raw)) != 31955
        or len(local) != 371
    ):
        raise ValueError("Invalid basis")
    save(out / "basis.csv", raw)
    save(out / "local_371_corrected.csv", local)
    total = 0
    manifest = []
    for i, positive in enumerate(sorted(set(GROUPS) - set(NEG))):
        for j, negative in enumerate(NEG):
            sid = f"S{2*i+j+1:02d}"
            directory = out / sid
            directory.mkdir()
            tests = {positive, negative}
            for role in ["train", "test"]:
                rows = [
                    dict(**r, set_role=role)
                    for r in raw
                    if (r["member_name"] in tests) == (role == "test")
                ]
                save(directory / (role + ".csv"), rows)
                if role == "test":
                    total += len(rows)
                manifest.append(
                    dict(
                        scenario=sid,
                        role=role,
                        held_out_positive=positive,
                        held_out_negative=negative,
                        n=len(rows),
                        n1=sum(r["y"] for r in rows),
                    )
                )
    save(out / "splits.csv", manifest)
    if total != 129405:
        raise ValueError(total)
    print(
        "31955 source rows, 371 corrected local rows, 28 partitions, 129405 test assignments"
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--pcaps", choices=["ustc", "local", "both"])
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Use the Ethernet dpkt reader in PCAP mode",
    )
    args = parser.parse_args()
    if args.pcaps:
        folder = args.output
        folder.mkdir(parents=True, exist_ok=False)
        for sub, names in [("ustc", GROUPS), ("local", LOCAL)]:
            if args.pcaps in (sub, "both"):
                (folder / sub).mkdir()
                for name in names:
                    extract(
                        args.inputs / sub,
                        folder / sub / (name + ".csv"),
                        name,
                        (
                            "local"
                            if sub == "local"
                            else "Benign" if name in NEG else "Malware"
                        ),
                        offline=args.offline,
                    )
    else:
        build(args.inputs, args.output)
