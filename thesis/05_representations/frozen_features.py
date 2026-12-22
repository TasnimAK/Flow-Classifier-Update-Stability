"""Four historical Thesis Tasnim equations, version frozen-2026-04-v1.

Only Python standard-library arithmetic. No model loading, fitting or inference.
N/B are recomputed from directional counters; duration uses recorded seconds.
No QUIC identity or security label is inferred by this module.
"""
import math

FEATURES = (
    "bidirectional_rate_gate", "bidirectional_byte_gate",
    "ratio_conflict_packet_byte", "granularity_asymmetry_rev",
)
COUNTERS = ("packets_fwd", "packets_rev", "bytes_fwd", "bytes_rev")
EPSILON = 1e-6


def frozen_features(record):
    """Calculate F1..F4 without modifying counters or historical definitions.

    Forward means the first observed UDP/IPv4 endpoint orientation under the
    historical extractor. Bytes mean UDP payload, not IP bytes. Flow duration
    and gate must be supplied; they are not reconstructed from packet counts.
    """
    values = []
    for key in COUNTERS:
        v = float(record[key])
        if not math.isfinite(v) or v < 0 or not v.is_integer():
            raise ValueError(f"Invalid nonnegative integer counter: {key}")
        values.append(v)
    pf, pr, bf, br = values
    d = float(record["duration_seconds"])
    indicator = float(record["bidirectional"])
    if not math.isfinite(d) or d < 0 or not math.isfinite(indicator):
        raise ValueError("Invalid recorded duration or bidirectional indicator")
    n, b = pf + pr, bf + br
    if n <= 0:
        raise ValueError("A flow must contain at least one observed datagram")
    g = 1 if indicator > 0 else 0
    result = (
        g * n / (d + EPSILON),
        g * b / (d + EPSILON),
        ((pf + 1) / (pr + 1)) / (((bf + 1) / (br + 1)) + EPSILON),
        br / (n + 1),
    )
    if not all(math.isfinite(v) for v in result):
        raise ValueError("Nonfinite feature output")
    return dict(zip(FEATURES, result))
