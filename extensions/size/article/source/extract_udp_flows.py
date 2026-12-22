from __future__ import annotations

from pathlib import Path
import argparse
import csv
from scapy.all import PcapReader, IP, UDP


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract a direction-preserving UDP/IPv4 flow table from a USTC member pcap."
    )
    parser.add_argument("--member-name", required=True, help="USTC member name, e.g. Geodo")
    parser.add_argument("--split", required=True, help="Member split, e.g. Malware or Benign")
    parser.add_argument("--pcap-path", required=True, help="Absolute path to the source pcap")
    parser.add_argument("--out-csv", required=True, help="Absolute path to output flow CSV")
    parser.add_argument("--out-status", required=True, help="Absolute path to output status TXT")
    parser.add_argument(
        "--flow-id-prefix",
        required=False,
        default="ustc_dp",
        help="Prefix for generated combined_flow_id values",
    )
    return parser.parse_args()


def unordered_key(src_ip: str, src_port: int, dst_ip: str, dst_port: int):
    a = (src_ip, int(src_port))
    b = (dst_ip, int(dst_port))
    return tuple(sorted([a, b]))


def main() -> None:
    args = parse_args()

    member_name = args.member_name.strip()
    split = args.split.strip()
    pcap_path = Path(args.pcap_path).expanduser().resolve()
    out_csv = Path(args.out_csv).expanduser().resolve()
    out_status = Path(args.out_status).expanduser().resolve()
    flow_id_prefix = args.flow_id_prefix.strip()

    if not member_name:
        raise SystemExit("member_name is empty")
    if not split:
        raise SystemExit("split is empty")
    if not pcap_path.exists():
        raise SystemExit(f"Source pcap does not exist: {pcap_path}")

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    out_status.parent.mkdir(parents=True, exist_ok=True)

    flows = {}
    total_packets_seen = 0
    udp_ipv4_packet_count = 0

    with PcapReader(str(pcap_path)) as reader:
        for pkt in reader:
            total_packets_seen += 1

            if IP not in pkt or UDP not in pkt:
                continue

            ip = pkt[IP]
            udp = pkt[UDP]

            src_ip = str(ip.src)
            dst_ip = str(ip.dst)
            src_port = int(udp.sport)
            dst_port = int(udp.dport)
            payload_len = len(bytes(udp.payload))
            ts = float(pkt.time)

            udp_ipv4_packet_count += 1
            key = unordered_key(src_ip, src_port, dst_ip, dst_port)

            if key not in flows:
                flows[key] = {
                    "member_name": member_name,
                    "split": split,
                    "primary_source_pcap": str(pcap_path),
                    "initiator_ip": src_ip,
                    "initiator_port": src_port,
                    "responder_ip": dst_ip,
                    "responder_port": dst_port,
                    "protocol": "UDP",
                    "packets_fwd": 0,
                    "packets_rev": 0,
                    "bytes_fwd": 0,
                    "bytes_rev": 0,
                    "time_first": ts,
                    "time_last": ts,
                }

            rec = flows[key]

            if ts < rec["time_first"]:
                rec["time_first"] = ts
            if ts > rec["time_last"]:
                rec["time_last"] = ts

            if (
                (src_ip, src_port) == (rec["initiator_ip"], rec["initiator_port"])
                and (dst_ip, dst_port) == (rec["responder_ip"], rec["responder_port"])
            ):
                rec["packets_fwd"] += 1
                rec["bytes_fwd"] += payload_len
            elif (
                (src_ip, src_port) == (rec["responder_ip"], rec["responder_port"])
                and (dst_ip, dst_port) == (rec["initiator_ip"], rec["initiator_port"])
            ):
                rec["packets_rev"] += 1
                rec["bytes_rev"] += payload_len
            else:
                raise SystemExit(
                    "Unexpected packet orientation inside unordered flow key: "
                    f"{src_ip}:{src_port} -> {dst_ip}:{dst_port}"
                )

    rows_out = []
    for idx, (_, rec) in enumerate(
        sorted(
            flows.items(),
            key=lambda kv: (
                kv[1]["initiator_ip"],
                kv[1]["initiator_port"],
                kv[1]["responder_ip"],
                kv[1]["responder_port"],
            ),
        ),
        start=1,
    ):
        packet_count = rec["packets_fwd"] + rec["packets_rev"]
        bytes_total = rec["bytes_fwd"] + rec["bytes_rev"]
        duration_seconds = rec["time_last"] - rec["time_first"]
        bidirectional = 1 if rec["packets_fwd"] > 0 and rec["packets_rev"] > 0 else 0

        rows_out.append(
            {
                "combined_flow_id": f"{flow_id_prefix}_{idx:06d}",
                "member_name": rec["member_name"],
                "split": rec["split"],
                "primary_source_pcap": rec["primary_source_pcap"],
                "initiator_ip": rec["initiator_ip"],
                "responder_ip": rec["responder_ip"],
                "initiator_port": rec["initiator_port"],
                "responder_port": rec["responder_port"],
                "protocol": rec["protocol"],
                "packets_fwd": rec["packets_fwd"],
                "packets_rev": rec["packets_rev"],
                "packet_count": packet_count,
                "bytes_fwd": rec["bytes_fwd"],
                "bytes_rev": rec["bytes_rev"],
                "bytes_total": bytes_total,
                "time_first": f"{rec['time_first']:.6f}",
                "time_last": f"{rec['time_last']:.6f}",
                "duration_seconds": f"{duration_seconds:.6f}",
                "bidirectional": bidirectional,
            }
        )

    fieldnames = [
        "combined_flow_id",
        "member_name",
        "split",
        "primary_source_pcap",
        "initiator_ip",
        "responder_ip",
        "initiator_port",
        "responder_port",
        "protocol",
        "packets_fwd",
        "packets_rev",
        "packet_count",
        "bytes_fwd",
        "bytes_rev",
        "bytes_total",
        "time_first",
        "time_last",
        "duration_seconds",
        "bidirectional",
    ]

    with out_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows_out)

    flow_count = len(rows_out)
    bidirectional_count = sum(1 for r in rows_out if int(r["bidirectional"]) == 1)
    one_packet_count = sum(1 for r in rows_out if int(r["packet_count"]) == 1)

    with out_status.open("w", encoding="utf-8") as f:
        f.write("ustc_direction_preserving_extractor_status\n")
        f.write(f"member_name={member_name}\n")
        f.write(f"split={split}\n")
        f.write(f"pcap_path={pcap_path}\n")
        f.write(f"out_csv={out_csv}\n")
        f.write(f"total_packets_seen={total_packets_seen}\n")
        f.write(f"udp_ipv4_packet_count={udp_ipv4_packet_count}\n")
        f.write(f"flow_count={flow_count}\n")
        f.write(f"one_packet_count={one_packet_count}\n")
        f.write(f"bidirectional_count={bidirectional_count}\n")
        f.write(f"one_packet_ratio={(one_packet_count / flow_count) if flow_count else 0.0:.6f}\n")
        f.write(f"bidirectional_ratio={(bidirectional_count / flow_count) if flow_count else 0.0:.6f}\n")

    print(f"WROTE: {out_csv}")
    print(f"WROTE: {out_status}")
    print(
        f"SUMMARY: member_name={member_name}, udp_ipv4_packet_count={udp_ipv4_packet_count}, "
        f"flow_count={flow_count}, one_packet_count={one_packet_count}, "
        f"bidirectional_count={bidirectional_count}"
    )


if __name__ == "__main__":
    main()
