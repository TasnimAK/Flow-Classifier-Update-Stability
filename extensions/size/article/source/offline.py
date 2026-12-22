"""Read Ethernet IPv4 UDP captures without interface access."""

import socket
import dpkt


def read_rows(path):
    stats = {}
    with path.open("rb") as f:
        cap = (
            dpkt.pcapng.Reader if path.suffix.lower() == ".pcapng" else dpkt.pcap.Reader
        )(f)
        if cap.datalink() != dpkt.pcap.DLT_EN10MB:
            raise ValueError("Ethernet capture required by offline reader")
        for stamp, buf in cap:
            ip = dpkt.ethernet.Ethernet(buf).data
            if not isinstance(ip, dpkt.ip.IP) or not isinstance(ip.data, dpkt.udp.UDP):
                continue
            udp = ip.data
            a = (socket.inet_ntoa(ip.src), udp.sport)
            b = (socket.inet_ntoa(ip.dst), udp.dport)
            key = tuple(sorted((a, b)))
            ts = float(stamp)
            s = stats.setdefault(key, [(a, b), 0, 0, 0, 0, ts, ts])
            direction = int(s[0] != (a, b))
            s[1 + direction] += 1
            s[3 + direction] += len(udp.data)
            s[5] = min(s[5], ts)
            s[6] = max(s[6], ts)
    return [
        dict(
            packets_fwd=p,
            packets_rev=q,
            bytes_fwd=b,
            bytes_rev=h,
            duration_seconds=format(end - start, ".6f"),
            bidirectional=int(min(p, q) > 0),
        )
        for _, p, q, b, h, start, end in sorted(stats.values(), key=lambda x: x[0])
    ]
