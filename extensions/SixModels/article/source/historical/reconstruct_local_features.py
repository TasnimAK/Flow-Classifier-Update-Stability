"""Reproduce local feature correction from immutable CSV inputs.

Historical manifest audit. The portable entry point is reconstruct.py.
The output directory must not exist. No third-party libraries are required.
"""
import argparse
from collections import Counter
import csv
from decimal import Decimal, localcontext
import hashlib
import json
import math
from pathlib import Path

from .frozen_features import FEATURES, frozen_features

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    if not rows:
        raise ValueError(f"No records for {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: format(v, ".17g") if isinstance(v, float) else v
                             for k, v in row.items()})


def require(condition, message):
    if not condition:
        raise ValueError(message)


def independent_decimal(r):
    """Separate 50-digit reference read directly from the raw CSV strings."""
    with localcontext() as ctx:
        ctx.prec = 50
        pf = Decimal(r["packets_fwd"])
        pr = Decimal(r["packets_rev"])
        bf = Decimal(r["bytes_fwd"])
        br = Decimal(r["bytes_rev"])
        d = Decimal(r["duration_seconds"])
        g = Decimal(int(Decimal(r["bidirectional"]) > 0))
        one, eps = Decimal(1), Decimal("0.000001")
        return (
            g * (pf + pr) / (d + eps),
            g * (bf + br) / (d + eps),
            ((pf + one) / (pr + one)) / (((bf + one) / (br + one)) + eps),
            br / (pf + pr + one),
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    global ROOT
    parser.add_argument("--archive-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    ROOT = args.archive_root.resolve()
    out = args.output_dir.resolve()
    require(not out.exists(), "Output exists; refusing to overwrite any artifact")
    require(not out.is_relative_to(ROOT / "inputs"), "Cannot write inside inputs")
    manifest = json.loads((ROOT / "inputs/input_manifest.json").read_text())
    for item in manifest["files"]:
        p = ROOT / item["package_path"]
        require(sha(p) == item["sha256"], f"Input hash mismatch: {p}")
    out.mkdir(parents=True)
    combined, comparisons, registry, app_summaries = [], [], [], []
    mismatches = Counter({f: 0 for f in FEATURES})
    unique_ids, packet_signatures, original_ids = set(), set(), []
    max_decimal_error = 0.0
    max_time_error = Decimal(0)
    for app in manifest["applications"]:
        raw_path, old_path = ROOT / app["raw"], ROOT / app["historical"]
        raw, old = read_csv(raw_path), read_csv(old_path)
        raw_hash, old_hash = sha(raw_path), sha(old_path)
        require(len(raw) == len(old) == app["expected_rows"], "Row count changed")
        status = dict(line.split("=", 1) for line in
                      (ROOT / app["status"]).read_text().splitlines() if "=" in line)
        copied_signature_counts = Counter((r["bidirectional"], r["bytes_fwd"],
                                           r["bytes_rev"]) for r in raw)
        app_rows, changed_rows, two_way = [], 0, 0
        packet_sum, one_packet_sum, app_mismatches = 0, 0, Counter()
        for index, (r, h) in enumerate(zip(raw, old), 1):
            counts = [int(r[k]) for k in ("packets_fwd", "packets_rev",
                      "packet_count", "bytes_fwd", "bytes_rev", "bytes_total")]
            pf, pr, n, bf, br, b = counts
            require(min(counts) >= 0 and n > 0, "Invalid raw count")
            require(n == pf + pr and b == bf + br, "Raw totals disagree")
            require(int(r["bidirectional"]) == int(pf > 0 and pr > 0),
                    "Recorded bidirectional flag disagrees with counters")
            require(r["protocol"] == "UDP", "Unexpected transport")
            require(r["split"] == "local_benign_app5_validation", "Wrong source split")
            require(h["app_name"] == app["app_name"], "Wrong historical app")
            require(h["source_csv_path"] == status["out_csv"], "Wrong source pointer")
            require(r["primary_source_pcap"] == status["pcap_path"], "Wrong PCAP pointer")
            require(r["member_name"] == status["member_name"], "Wrong member")
            time_error = abs(Decimal(r["time_last"]) - Decimal(r["time_first"])
                             - Decimal(r["duration_seconds"]))
            require(Decimal(r["time_last"]) >= Decimal(r["time_first"]), "Time reversed")
            require(time_error <= Decimal("0.000001"), "Duration inconsistency")
            max_time_error = max(max_time_error, time_error)
            row_uid = f"sha256:{raw_hash}:data-row:{index:06d}"
            require(row_uid not in unique_ids, "Duplicate compound ID")
            unique_ids.add(row_uid)
            sig = tuple(r[k] for k in ("protocol", "initiator_ip", "initiator_port",
                "responder_ip", "responder_port", "time_first", "time_last",
                "packets_fwd", "packets_rev", "bytes_fwd", "bytes_rev"))
            require(sig not in packet_signatures, "Duplicate endpoint/time/counter signature")
            packet_signatures.add(sig)
            original_ids.append(r["combined_flow_id"])
            values = frozen_features(r)
            independent = independent_decimal(r)
            copied = (r["bidirectional"], r["bytes_fwd"], r["bytes_fwd"], r["bytes_rev"])
            bad = 0
            ambiguous = copied_signature_counts[(r["bidirectional"],r["bytes_fwd"],r["bytes_rev"])] > 1
            for feature, expected, wrong_column in zip(FEATURES, independent, copied):
                corrected, historical = values[feature], float(h[feature])
                require(Decimal(h[feature]) == Decimal(wrong_column),
                        "Historical wrong-column signature/order changed")
                require(math.isclose(corrected, float(expected), rel_tol=1e-12, abs_tol=1e-12),
                        "Decimal reference disagreement")
                error = abs(corrected - float(expected))
                max_decimal_error = max(max_decimal_error, error)
                match = math.isclose(corrected, historical, rel_tol=1e-8, abs_tol=1e-8)
                mismatches[feature] += not match
                app_mismatches[feature] += not match
                bad += not match
                comparisons.append(dict(row_uid=row_uid, app_name=app["app_name"],
                    raw_data_row_number=index, original_combined_flow_id=r["combined_flow_id"],
                    raw_sha256=raw_hash, historical_sha256=old_hash,
                    historical_data_row_number=index, historical_link_basis="source_pointer_and_ordinal",
                    copied_signature_ambiguous=ambiguous,
                    feature=feature, historical_value=h[feature], corrected_value=corrected,
                    decimal_reference=str(expected), decimal_absolute_error=error,
                    absolute_change=abs(corrected-historical), historical_matches_official=match,
                    decimal_verification_passed=True, packets_fwd=pf, packets_rev=pr,
                    bytes_fwd=bf, bytes_rev=br, duration_seconds=r["duration_seconds"],
                    recorded_bidirectional=r["bidirectional"]))
            row = dict(row_uid=row_uid, app_name=app["app_name"],
                       source_csv_path=status["out_csv"], raw_sha256=raw_hash,
                       raw_data_row_number=index, **r, **values)
            # No security label or model target is invented by data correction.
            app_rows.append(row)
            registry.append(dict(row_uid=row_uid, app_name=app["app_name"],
                session_id=app["session_id"], raw_csv=app["raw"],raw_sha256=raw_hash,
                raw_data_row_number=index,original_combined_flow_id=r["combined_flow_id"],
                source_pcap_path=r["primary_source_pcap"], source_pcap_bytes_available=False,
                historical_csv=app["historical"],historical_sha256=old_hash,
                historical_row_number=index,copied_signature_ambiguous=ambiguous))
            changed_rows += bad > 0
            two_way += int(r["bidirectional"])
            packet_sum += n
            one_packet_sum += n == 1
        for key, value in dict(flow_count=len(raw), total_packets_seen=packet_sum,
                udp_ipv4_packet_count=packet_sum, one_packet_count=one_packet_sum,
                bidirectional_count=two_way).items():
            require(int(status[key]) == value, f"Status mismatch: {key}")
        for key, value in dict(one_packet_ratio=one_packet_sum/len(raw),
                               bidirectional_ratio=two_way/len(raw)).items():
            require(abs(float(status[key])-value) <= 5e-7, f"Status ratio: {key}")
        write_csv(out / "corrected_by_app" / f"{app['app_name']}__official_corrected.csv", app_rows)
        combined.extend(app_rows)
        app_summaries.append(dict(app_name=app["app_name"],rows=len(raw),
            session_id=app["session_id"],raw_sha256=raw_hash,historical_sha256=old_hash,
            rows_changed=changed_rows, feature_mismatches=dict(app_mismatches),
            ambiguous_historical_signature_rows=sum(
                copied_signature_counts[(r["bidirectional"],r["bytes_fwd"],r["bytes_rev"])]>1 for r in raw)))
    require(len(combined) == 371 and len(comparisons) == 1484, "Unexpected total coverage")
    write_csv(out / "local_371_corrected.csv", combined)
    write_csv(out / "row_feature_comparison_1484.csv", comparisons)
    write_csv(out / "row_source_registry_371.csv", registry)
    summary = dict(feature_derivation="CLOSED",scope="raw CSV counters to frozen features only",
        rows=371,applications=app_summaries,decimal_checks=1484,decimal_failures=0,
        max_decimal_absolute_error=max_decimal_error,decimal_rtol=1e-12,decimal_atol=1e-12,
        historical_comparison_rtol=1e-8,historical_comparison_atol=1e-8,
        historical_mismatches=dict(mismatches),historical_mismatch_cells=sum(mismatches.values()),
        rows_with_feature_changes=sum(a["rows_changed"] for a in app_summaries),
        compound_ids_unique=True,plain_id_duplicate_excess=len(original_ids)-len(set(original_ids)),
        duplicate_endpoint_time_counter_signatures=0,
        historical_link_limit="Ordinal matching verified by source pointers and all copied cells; signatures are not unique. Corrections originate from raw counters, not reverse lookup.",
        original_pcap_reextraction_performed=False,
        udp_payload_counter_provenance="Recovered historical extractor source; PCAPs unavailable for local re-extraction",
        max_recorded_timestamp_duration_difference_seconds=str(max_time_error),
        one_direction_rows=sum(int(r["bidirectional"])==0 for r in combined),
        two_direction_rows=sum(int(r["bidirectional"])>0 for r in combined),
        total_packets=sum(int(r["packet_count"]) for r in combined),
        total_udp_payload_bytes=sum(int(r["bytes_total"]) for r in combined),
        no_models_loaded=True,no_fit=True,no_predictions=True,model_correction="REQUIRED_NOT_EXECUTED",
        historical_copied_column_mapping=dict(zip(FEATURES,["bidirectional","bytes_fwd","bytes_fwd","bytes_rev"])),
        input_hashes_verified=True)
    (out / "validation_summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
    hashes = [{"path":str(p.relative_to(out)),"sha256":sha(p),"bytes":p.stat().st_size}
              for p in sorted(out.rglob("*")) if p.is_file()]
    write_csv(out / "output_sha256.csv", hashes)
    for item in manifest["files"]:
        require(sha(ROOT/item["package_path"]) == item["sha256"], "Input modified during run")
    print(json.dumps({k:summary[k] for k in ("feature_derivation","rows","decimal_checks",
        "decimal_failures","historical_mismatch_cells","rows_with_feature_changes","model_correction")}))


if __name__ == "__main__":
    main()
