"""Check packet grouping, order, orientation, elapsed time and payload accounting offline."""

import tempfile
from pathlib import Path
import dpkt, socket
from reconstruct import extract, records


def check():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, group in [
            ("Cridex", "Malware"),
            ("FTP", "Benign"),
            ("youtube", "local"),
        ]:
            a, b = "192.0.2.20", "192.0.2.10"
            with open(root / (name + ".pcap"), "wb") as fp:
                writer = dpkt.pcap.Writer(fp)
                for i, (src, dst, sp, dp, body) in enumerate(
                    [
                        (a, b, 5000, 443, b"abc"),
                        (b, a, 443, 5000, b"12345"),
                        (a, b, 4999, 443, b"xy"),
                        (a, b, 4999, 443, b""),
                    ]
                ):
                    seg = (
                        dpkt.udp.UDP(sport=sp, dport=dp, data=body, ulen=8 + len(body))
                        if i != 3
                        else dpkt.tcp.TCP(sport=sp, dport=dp)
                    )
                    ip = dpkt.ip.IP(
                        src=socket.inet_aton(src),
                        dst=socket.inet_aton(dst),
                        p=17 if i != 3 else 6,
                        data=seg,
                    )
                    writer.writepkt(
                        dpkt.ethernet.Ethernet(src=bytes(6), dst=bytes(6), data=ip),
                        ts=1000 + i * 0.25,
                    )
            extract(root, root / (name + ".csv"), name, group, offline=True)
            got = [list(r.values()) for r in records(root, name, group)]
            if got != [[1, 0, 2, 0, "0.000000", 0], [1, 1, 3, 5, "0.250000", 1]]:
                raise ValueError(got)
    print("Offline extraction checks passed")


if __name__ == "__main__":
    check()
