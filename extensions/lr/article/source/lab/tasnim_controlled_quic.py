#!/usr/bin/env python3
"""One preregistered, local QUIC experiment. Never reads historical models.

The source package is NOT an executed experiment. --run requires Ubuntu tools.
Only harmless operations on freshly generated in-memory values are supported.
"""
from __future__ import annotations

import argparse
import asyncio
import collections
import csv
import hashlib
import importlib.metadata
import importlib.util
import json
import math
import os
from pathlib import Path
import platform
import random
import re
import shutil
import signal
import socket
import ssl
import struct
import subprocess
import sys
import time
import traceback
import zipfile
from datetime import datetime, timezone
from decimal import Decimal, localcontext

from frozen_features import FEATURES, frozen_features

VERSION = "1.0.0"
MASTER_SEED = 2026102302
MODEL_SEED = 42
BOOTSTRAP_SEED = 2026102303
HOST, PORT = "127.0.0.1", 44543
ALPN = "tasnim-controlled-rpc-v1"
EPS = 1e-6
HEADER = struct.Struct("!IB16sIB")
BASE = ("duration_seconds", "packets_total", "bytes_total", "bidirectional",
        "packets_per_second", "bytes_per_second")
RF = dict(n_estimators=300, random_state=MODEL_SEED, class_weight="balanced",
          n_jobs=1, max_depth=None)
FEATURE_SOURCE_SHA = "245e5edba1a042229e8597e0ba5126d2d6d8ff8c5ca88f288f3f6e9c6c3086d1"
THESIS_MODEL_SHA = "75904df420491cbb5dc8432cde9e02ae427d046ae438c3263539a9eb50bdcbe8"
# Each family contains BOTH labels and BOTH directions. Families, not sessions,
# determine the train/test boundary. All schedules are shared across labels.
FAMILIES = (
    ("fixed", "train", "periodic_sync", "periodic_beacon"),
    ("renewal", "train", "background_polling", "irregular_signaling"),
    ("bursts", "train", "bursty_bidirectional", "bursty_control"),
    ("alternating", "train", "small_request_response", "task_response"),
    ("ramp", "train", "ordinary_bulk_transfer", "bulk_task_result"),
    ("sawtooth", "train", "bidirectional_sync", "mixed_control"),
    ("two_stage", "test", "backup_or_delta_delivery", "staged_task_response"),
    ("sinusoidal", "test", "jittered_periodic_sync", "jittered_beacon"),
    ("unequal_bursts", "test", "interactive_updates", "batched_task_response"),
    ("interleaved", "test", "polling_with_bulk_updates", "interleaved_control"),
)
CRITERIA = dict(min_balanced_accuracy=0.80, min_baseline_ba_advantage=0.15,
                max_fpr=0.10, max_benign_upload_fpr=0.10,
                max_nuisance_abs_log_smd=0.35, max_nuisance_ks=0.30,
                min_factor_two_pair_fraction=0.90,
                min_observed_direction_agreement=0.95,
                max_single_nuisance_orientation_free_auc=0.80)
NUISANCE = ("duration_seconds", "packets_total", "bytes_total",
            "packets_per_second", "bytes_per_second", "forward_byte_fraction")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def dump(path, obj):
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2,
                                   allow_nan=False) + "\n", encoding="utf-8")


def save_csv(path, rows, fields=None):
    rows = list(rows)
    if fields is None:
        fields = list(rows[0]) if rows else []
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="raise")
        w.writeheader()
        w.writerows(rows)


def load_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def seed_for(domain, token):
    return int.from_bytes(hashlib.sha256(
        f"{MASTER_SEED}:{domain}:{token}".encode()).digest()[:8], "big")


def allocate(total, count, rng, weights=None):
    floor = 64
    if total < floor * count:
        raise ValueError("Insufficient application bytes for planned frames")
    if weights is None:
        weights = [rng.lognormvariate(0, 0.65) for _ in range(count)]
    remaining = total - floor * count
    parts = [floor + int(remaining * w / sum(weights)) for w in weights]
    for i in range(total - sum(parts)):
        parts[i % count] += 1
    return parts


def application_layout(behavior, n, rng):
    """Transaction workloads, not desired feature values or class thresholds.

    Equal-size calls, bulk records, polling updates and small control records
    occur in BOTH classes. These are explicitly synthetic workload assumptions.
    Neither packet counts nor the four features are prescribed here.
    """
    equal = {"small_request_response", "periodic_beacon", "jittered_beacon"}
    bulk = {"ordinary_bulk_transfer", "backup_or_delta_delivery", "bulk_task_result"}
    polling = {"background_polling", "polling_with_bulk_updates", "irregular_signaling"}
    burst = {"bursty_bidirectional", "interactive_updates", "bursty_control"}
    task = {"task_response", "staged_task_response", "batched_task_response", "interleaved_control"}
    if behavior in equal:
        return ([rng.uniform(0.7,1.3) for _ in range(n)],
                [rng.uniform(0.7,1.3) for _ in range(n)])
    if behavior in bulk:
        def chunks():
            large=set(rng.sample(range(n),rng.randint(3,6)))
            return [rng.uniform(2,5) if j in large else rng.uniform(.08,.25) for j in range(n)]
        return chunks(),chunks()
    if behavior in polling:
        # Ordinary polls can contain queued client updates as well as replies.
        return ([rng.uniform(.08,.25) if rng.random()<.65 else rng.uniform(1,3) for _ in range(n)],
                [rng.uniform(.08,.25) if rng.random()<.65 else rng.uniform(1,3) for _ in range(n)])
    if behavior in burst:
        def bursts():
            onset=rng.randrange(3)
            return [rng.uniform(1,3) if (j+onset)%5<2 else rng.uniform(.1,.4) for j in range(n)]
        return bursts(),bursts()
    if behavior in task:
        # Small status/acknowledgment records interleave with task/result data.
        # Directional totals remain independently drawn from the shared budget.
        phase=rng.randrange(2)
        return ([rng.uniform(.08,.3) if (j+phase)%2==0 else rng.uniform(1,3) for j in range(n)],
                [rng.uniform(1,3) if (j+phase)%2==0 else rng.uniform(.08,.3) for j in range(n)])
    # Periodic synchronization and mixed control both allow variable records.
    return ([rng.lognormvariate(0,.65) for _ in range(n)],
            [rng.lognormvariate(0,.65) for _ in range(n)])


def schedule(family, n, duration, rng):
    """Distinct held-out schedule algorithms, shared by the two classes."""
    weights = []
    for j in range(n - 1):
        x = j / max(1, n - 2)
        if family == "fixed": w = 1.0
        elif family == "renewal": w = rng.expovariate(1.0) + 0.1
        elif family == "bursts": w = 3.0 if j % 4 == 3 else 0.3
        elif family == "alternating": w = 1.8 if j % 2 else 0.5
        elif family == "ramp": w = 0.4 + 1.6 * x
        elif family == "sawtooth": w = 0.3 + (j % 5) / 2
        elif family == "two_stage": w = 0.4 if x < 0.4 else 1.8
        elif family == "sinusoidal": w = 1.1 + 0.8 * math.sin(x * 4 * math.pi)
        elif family == "unequal_bursts": w = 3.5 if j % 7 in (2, 6) else 0.25
        elif family == "interleaved": w = (0.3, 1.3, 0.6, 2.1, 0.4)[j % 5]
        else: raise ValueError(family)
        weights.append(w * rng.uniform(0.85, 1.15))
    out = [0.0]
    for w in weights:
        out.append(out[-1] + duration * w / sum(weights))
    return out


def make_cases():
    """400 fresh connections. No labels or feature values enter nuisance RNG."""
    order = random.Random(seed_for("order", "all"))
    cases = []
    for family, split, benign, control in FAMILIES:
        for b in range(10):
            block = f"{family}.{b:02d}"
            block_rng = random.Random(seed_for("block", block))
            target_duration = block_rng.uniform(2.0, 4.0)
            target_bytes = int(2 ** block_rng.uniform(15, 17))
            target_rounds = block_rng.randint(16, 32)
            persistent_stream = bool(block_rng.getrandbits(1))
            # Assign the four group slots randomly BEFORE independent case RNG.
            groups = [(0, "upload"), (0, "download"),
                      (1, "upload"), (1, "download")]
            order.shuffle(groups)
            for slot, (label, direction) in enumerate(groups):
                sid = hashlib.sha256(f"{MASTER_SEED}:{block}:{slot}".encode()).hexdigest()[:20]
                rng = random.Random(seed_for("case", sid))
                duration = target_duration * rng.uniform(0.93, 1.07)
                total = int(target_bytes * rng.uniform(0.88, 1.12))
                n = target_rounds + rng.randint(-2, 2)
                dominant_share = rng.uniform(0.62, 0.82)
                forward_share = dominant_share if direction == "upload" else 1 - dominant_share
                cf = int(total * forward_share)
                rf = total - cf
                behavior = control if label else benign
                client_weights, server_weights = application_layout(behavior,n,rng)
                lengths_c = allocate(cf, n, rng, client_weights)
                lengths_s = allocate(rf, n, rng, server_weights)
                times = schedule(family, n, duration,
                                 random.Random(seed_for("schedule",sid)))
                messages = [dict(at=times[j], client_len=lengths_c[j], server_len=lengths_s[j])
                            for j in range(n)]
                cases.append(dict(session_id=sid, family=family, block=block, split=split,
                    label=label, direction=direction, behavior=behavior,
                    seed=seed_for("case", sid), persistent_stream=persistent_stream,
                    periodic_benign=(label == 0 and family in ("fixed", "sinusoidal")),
                    target_duration=duration, application_bytes=total, messages=messages))
    order.shuffle(cases)
    assert len(cases) == 400
    return cases


def registered_design(cases):
    return dict(version=VERSION, experiment="new controlled simulated QUIC behaviors",
        sessions=400, train=240, untouched_final_test=160,
        group_counts={f"{y}_{d}": sum(c["label"] == y and c["direction"] == d for c in cases)
                      for y in (0, 1) for d in ("upload", "download")},
        families=[dict(family=f, split=s, benign=b, c2_like=c) for f, s, b, c in FAMILIES],
        seeds=dict(master=MASTER_SEED, rf=MODEL_SEED, bootstrap=BOOTSTRAP_SEED),
        four_features=list(FEATURES), baseline=list(BASE), rf=RF, threshold=0.5,
        preprocessing="float64 in registered column order; no scaling, imputation, selection or tuning",
        criteria=CRITERIA, primary="final-test balanced accuracy and paired BA difference",
        uncertainty="95% family-cluster bootstrap, 5000 resamples; Wilson intervals for proportions",
        capture=dict(host=HOST, port=PORT, interface="lo", quic_version=1, alpn=ALPN,
                     http3=False, active_timeout=None, idle_segmentation=None,
                     orientation="first observed IPv4 UDP datagram", bytes="UDP payload",
                     duration="last minus first datagram timestamp, full connection incl handshake/close"),
        behavioral_ground_truth="benign user-initiated service operations versus server-directed, verified safe in-memory tasks",
        benign_operations="upload/download, synchronization, request-response, polling and bursts",
        c2_operations="registration, beacon/status, server-selected task, result verification, next task",
        transport_control="same code/library/cert/ALPN/framing; direction and budgets shared across classes; fresh TLS sessions",
        workload_assumptions="application_layout defines record granularity from service/task operations. Equal-size, polling, bulk and burst workloads occur in both classes. These are declared synthetic assumptions, not measurements from real applications. Per-message layouts and directional packetization are not forced to match.",
        important_limit="Synthetic application roles; not real malware, HTTP/3, real application benchmarks or external validation. Timing is compressed to seconds. The four aggregate features do not encode task meaning or periodicity directly.",
        no_forced_feature_matching="Only overlapping application budgets are planned. No captured rows are edited, selected or replaced. F3, F4 and directional packet counters are not matched or prescribed.",
        possible_null="Matching traffic totals may remove easy discrimination. A negative result is accepted and does not establish impossibility for all real C2 traffic.",
        decision_order=["missing/invalid capture, feature or protocol evidence => INCONCLUSIVE",
                        "confirmed leakage, duplicate crossing or failed nuisance controls => NO-GO, control failure",
                        "all validity controls and all performance criteria => GO, simulated behaviors only",
                        "valid experiment but performance criteria fail => NO-GO, performance failure"],
        no_development_partition=True, no_hyperparameter_search=True,
        no_manual_sample_selection=True, no_sample_replacement=True,
        maximum_generation_seconds=2700, one_run_lock=True,
        frozen_feature_source_sha256=FEATURE_SOURCE_SHA,
        historical_S01_sha256_for_distinction_only=THESIS_MODEL_SHA,
        historical_models_loaded=False)


def preflight():
    modules = {}
    errors = []
    for name in ("aioquic", "numpy", "sklearn", "joblib"):
        if importlib.util.find_spec(name) is None:
            errors.append(f"Missing Python module: {name}")
            modules[name] = None
        else:
            package = "scikit-learn" if name == "sklearn" else name
            modules[name] = importlib.metadata.version(package)
    tools = {x: shutil.which(x) for x in ("tcpdump", "tshark", "openssl", "sudo")}
    for x in ("tcpdump", "tshark", "openssl"):
        if not tools[x]: errors.append(f"Missing executable: {x}")
    raw = False
    raw_error = None
    try:
        s = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(3))
        s.bind(("lo", 0))
        s.close()
        raw = True
    except Exception as e:
        raw_error = f"{type(e).__name__}: {e}"
    prefix = []
    if not raw:
        if os.geteuid() == 0:
            errors.append("Raw loopback capture denied to this runtime; no capability escalation attempted")
        elif tools["sudo"]:
            r = subprocess.run(["sudo", "-n", "true"], capture_output=True, timeout=5)
            if r.returncode: errors.append("Capture requires an existing sudo session. Run sudo -v on the authorized Ubuntu host")
            else: prefix = ["sudo", "-n"]
        else: errors.append("No raw capture access or sudo")
    source = Path(__file__).with_name("frozen_features.py")
    if not source.exists() or sha(source) != FEATURE_SOURCE_SHA:
        errors.append("Official feature module hash mismatch")
    return dict(status="READY" if not errors else "BLOCKED", errors=errors,
                platform=platform.platform(), python=sys.version, executable=sys.executable,
                versions=modules, tools=tools, raw_loopback_capture=raw,
                raw_capture_error=raw_error, capture_prefix=prefix,
                thesis_ubuntu_path_present=(Path.home()/"quic_c2_project").exists(),
                simulated_sessions_generated=0, models_trained=0)


def read_packets(path):
    """Strict independent classic-PCAP reader. No keys, labels or app logs."""
    with open(path, "rb") as f:
        h = f.read(24)
        formats = {b"\xd4\xc3\xb2\xa1": ("<", 1e-6), b"\xa1\xb2\xc3\xd4": (">", 1e-6),
                   b"\x4d\x3c\xb2\xa1": ("<", 1e-9), b"\xa1\xb2\x3c\x4d": (">", 1e-9)}
        if len(h) != 24 or h[:4] not in formats: raise ValueError("Invalid classic PCAP")
        endian, tick = formats[h[:4]]
        dlt = struct.unpack(endian + "I", h[20:24])[0]
        if dlt not in (0, 1, 101, 113, 276): raise ValueError(f"Unsupported link type {dlt}")
        last_ts = -math.inf
        while True:
            rh = f.read(16)
            if not rh: break
            if len(rh) != 16: raise ValueError("Truncated packet header")
            sec, sub, incl, orig = struct.unpack(endian + "IIII", rh)
            if incl != orig or incl > 1000000: raise ValueError("Truncated or excessive frame")
            frame = f.read(incl)
            if len(frame) != incl: raise ValueError("Truncated frame")
            ts = sec + sub * tick
            if ts < last_ts: raise ValueError("Nonmonotonic capture timestamps")
            last_ts = ts
            if dlt == 1:
                if len(frame) < 14: raise ValueError("Short Ethernet frame")
                et, off = struct.unpack("!H", frame[12:14])[0], 14
                while et in (0x8100, 0x88a8):
                    if len(frame) < off + 4: raise ValueError("Short VLAN frame")
                    et = struct.unpack("!H", frame[off + 2:off + 4])[0]
                    off += 4
                if et != 0x0800: continue
            elif dlt == 113:
                if len(frame) < 16 or frame[14:16] != b"\x08\x00": continue
                off = 16
            elif dlt == 276:
                if len(frame) < 20 or frame[:2] != b"\x08\x00": continue
                off = 20
            elif dlt == 0: off = 4
            else: off = 0
            ip = frame[off:]
            if len(ip) < 28 or ip[0] >> 4 != 4 or ip[9] != 17: continue
            ihl = (ip[0] & 15) * 4
            total = struct.unpack("!H", ip[2:4])[0]
            if ihl < 20 or total > len(ip) or total < ihl + 8: raise ValueError("Invalid IPv4 lengths")
            frag = struct.unpack("!H", ip[6:8])[0]
            if frag & 0x3fff: raise ValueError("Fragmented UDP not supported")
            sp, dp, ulen = struct.unpack("!HHH", ip[ihl:ihl+6])
            if PORT not in (sp, dp): continue
            if ulen < 8 or ihl + ulen != total: raise ValueError("Inconsistent UDP/IP length")
            src, dst = socket.inet_ntoa(ip[12:16]), socket.inet_ntoa(ip[16:20])
            yield ts, (src, sp, dst, dp), bytes(ip[ihl+8:ihl+ulen])


def extract_capture(path):
    packets = list(read_packets(path))
    if not packets: raise ValueError("No captured datagrams")
    orientation = packets[0][1]
    if orientation[3] != PORT or orientation[1] == PORT: raise ValueError("Capture missed client Initial")
    rev = (orientation[2], orientation[3], orientation[0], orientation[1])
    counts, volumes = [0, 0], [0, 0]
    initials, short = [0, 0], [0, 0]
    trace = []
    for ts, endpoints, payload in packets:
        if endpoints not in (orientation, rev): raise ValueError("Multiple four-tuples in session capture")
        side = 0 if endpoints == orientation else 1
        counts[side] += 1
        volumes[side] += len(payload)
        trace.append([side, len(payload), round(ts - packets[0][0], 6)])
        if len(payload) >= 6 and payload[0] & 0x80:
            version = int.from_bytes(payload[1:5], "big")
            if version != 1: raise ValueError("Unexpected QUIC long-header version")
            if payload[0] & 0xf0 == 0xc0: initials[side] += 1
        elif payload and payload[0] & 0x40: short[side] += 1
    if not all(initials) or not all(short): raise ValueError("QUIC v1 Initial/short-header evidence absent")
    pf, pr = counts
    bf, br = volumes
    d = packets[-1][0] - packets[0][0]
    if min(pf, pr) < 2 or d <= 0: raise ValueError("Incomplete bidirectional flow")
    raw = dict(packets_fwd=pf, packets_rev=pr, bytes_fwd=bf, bytes_rev=br,
               duration_seconds=d, bidirectional=int(pf > 0 and pr > 0))
    raw.update(packets_total=pf+pr, bytes_total=bf+br,
               packets_per_second=(pf+pr)/(d+EPS), bytes_per_second=(bf+br)/(d+EPS),
               forward_byte_fraction=bf/(bf+br))
    raw.update(frozen_features(raw))
    check_decimal(raw)
    return raw, dict(client_initials=initials[0], server_initials=initials[1],
                     client_short_headers=short[0], server_short_headers=short[1],
                     client_port=orientation[1], udp_datagrams=sum(counts)), trace


def check_decimal(r):
    with localcontext() as ctx:
        ctx.prec = 50
        pf, pr, bf, br = (Decimal(str(r[k])) for k in
                          ("packets_fwd", "packets_rev", "bytes_fwd", "bytes_rev"))
        d, e = Decimal(str(r["duration_seconds"])), Decimal("0.000001")
        g = Decimal(int(float(r["bidirectional"]) > 0))
        expected = (g*(pf+pr)/(d+e), g*(bf+br)/(d+e),
                    ((pf+1)/(pr+1))/(((bf+1)/(br+1))+e), br/(pf+pr+1))
        for k, v in zip(FEATURES, expected):
            if not math.isclose(float(r[k]), float(v), rel_tol=1e-12, abs_tol=1e-12):
                raise ValueError(f"Independent equation reconstruction failed: {k}")


def safe_operation(op, token):
    """Fixed, tiny operations only on the 16-byte synthetic challenge."""
    if op == 1: result = token[::-1]
    elif op == 2: result = bytes(x ^ 0x5a for x in token)
    elif op == 3: result = bytes(sorted(token))
    elif op == 4: result = token[8:] + token[:8]
    else: raise ValueError("Unknown in-memory operation")
    return hashlib.blake2s(result, digest_size=16).digest()


def frame_bytes(seq, op, token, reply_len, close, length, rng):
    header = HEADER.pack(seq, op, token, reply_len, int(close))
    if length < len(header): raise ValueError("Frame shorter than common RPC header")
    body = header + rng.randbytes(length - len(header))
    return struct.pack("!I", len(body)) + body


async def read_frame(reader):
    p = await asyncio.wait_for(reader.readexactly(4), 8)
    n = struct.unpack("!I", p)[0]
    if not HEADER.size <= n <= 131072: raise ValueError("Invalid common frame size")
    data = await asyncio.wait_for(reader.readexactly(n), 8)
    return HEADER.unpack(data[:HEADER.size]), n


def capture_start(path, prefix):
    log = path.with_suffix(".tcpdump.txt")
    err = open(log, "wb")
    command = prefix + ["tcpdump", "-i", "lo", "-nn", "-s", "0", "-B", "4096", "-U",
                        "-w", str(path), f"udp port {PORT}"]
    proc = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=err)
    start = time.monotonic()
    while time.monotonic() - start < 5:
        if proc.poll() is not None:
            err.close()
            raise RuntimeError("tcpdump failed: " + log.read_text(errors="replace"))
        if "listening on lo" in log.read_text(errors="replace"):
            return proc, err, log
        time.sleep(0.02)
    proc.terminate()
    proc.wait(timeout=5)
    err.close()
    raise RuntimeError("Capture readiness not established")


def capture_stop(handle):
    proc, err, log = handle
    try:
        if proc.poll() is None: proc.send_signal(signal.SIGINT)
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        proc.terminate()
        proc.wait(timeout=5)
        raise RuntimeError("Capture shutdown timeout")
    finally: err.close()
    text = log.read_text(errors="replace")
    drops = re.search(r"(\d+) packets dropped by kernel", text)
    if proc.returncode not in (0, -signal.SIGINT) or not drops or int(drops[1]) != 0:
        raise RuntimeError("Capture failure or unknown/nonzero kernel drops: " + text)


def tshark_check(path):
    r = subprocess.run(["tshark", "-n", "-r", str(path), "-d", f"udp.port=={PORT},quic",
                        "-Y", "quic.version == 0x00000001", "-T", "fields",
                        "-e", "frame.number", "-e", "quic.version"],
                       capture_output=True, text=True, timeout=15)
    evidence = r.stdout.strip().splitlines()
    if r.returncode or not evidence:
        raise RuntimeError("Independent tshark QUIC v1 evidence absent: " + r.stderr[-1000:])
    path.with_suffix(".quic_headers.tsv").write_text(r.stdout, encoding="utf-8")
    return len(evidence)


async def generate(cases, out, prefix, started):
    from aioquic.asyncio import connect, serve, QuicConnectionProtocol
    from aioquic.quic.configuration import QuicConfiguration
    from aioquic.quic.events import HandshakeCompleted
    from aioquic.quic.packet import QuicProtocolVersion

    cert, key = out / "certificate.pem", out / "ephemeral_key.pem"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                    "-keyout", str(key), "-out", str(cert), "-days", "2",
                    "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost,IP:127.0.0.1"],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
    state = {}

    class ObservedProtocol(QuicConnectionProtocol):
        def quic_event_received(self, event):
            if isinstance(event, HandshakeCompleted):
                state["handshakes"].append(dict(alpn=event.alpn_protocol,
                    resumed=event.session_resumed, early_data=event.early_data_accepted))
            super().quic_event_received(event)

    async def server_stream(reader, writer):
        try:
            case = state["case"]
            while True:
                fields, n = await read_frame(reader)
                seq, op, token, reply_len, close = fields
                if seq != state["next_seq"]: raise ValueError("Unexpected operation sequence")
                message = case["messages"][seq]
                if n != message["client_len"] or reply_len != message["server_len"]:
                    raise ValueError("Application plan execution mismatch")
                last = seq == len(case["messages"]) - 1
                rng = state["server_rng"]
                if case["label"] == 1:
                    if seq == 0:
                        if op != 0: raise ValueError("Missing simulated registration")
                        action = "registration"
                    else:
                        prev_op, challenge = state["pending_task"]
                        if op != prev_op or token != safe_operation(prev_op, challenge):
                            raise ValueError("Simulated task result was not independently verified")
                        action = "verified_in_memory_task_result"
                    response_op = 0 if last else rng.randint(1, 4)
                    response_token = rng.randbytes(16)
                    state["pending_task"] = (response_op, response_token)
                else:
                    response_op = op
                    response_token = safe_operation(op, token)
                    action = "user_initiated_" + case["behavior"]
                state["events"].append(dict(seq=seq, action=action, op=op,
                    reply_op=response_op, elapsed=time.monotonic()-state["app_started"],
                    request_bytes=n, response_bytes=reply_len, verified=True))
                writer.write(frame_bytes(seq, response_op, response_token, 0, close,
                                         reply_len, rng))
                await writer.drain()
                state["next_seq"] += 1
                if close:
                    writer.write_eof()
                    await writer.drain()
                    return
        except Exception as e:
            state["errors"].append(f"{type(e).__name__}: {e}")
            writer.close()
            raise

    def stream_handler(reader, writer):
        state["tasks"].append(asyncio.create_task(server_stream(reader, writer)))

    server_config = QuicConfiguration(is_client=False, alpn_protocols=[ALPN],
                                     supported_versions=[QuicProtocolVersion.VERSION_1])
    server_config.load_cert_chain(str(cert), str(key))
    server = await serve(HOST, PORT, configuration=server_config,
                         create_protocol=ObservedProtocol, stream_handler=stream_handler)
    (out / "pcaps").mkdir()
    (out / "application_ground_truth").mkdir(mode=0o700)
    (out / "packet_observations").mkdir()
    rows = []
    try:
        for index, case in enumerate(cases):
            if time.monotonic()-started > 2700: raise TimeoutError("Registered wall-time budget exhausted")
            state.clear()
            state.update(case=case, handshakes=[], next_seq=0, events=[], tasks=[], errors=[],
                         pending_task=None, server_rng=random.Random(seed_for("server", case["session_id"])),
                         app_started=time.monotonic())
            sid = case["session_id"]
            capture = out / "pcaps" / f"{sid}.pcap"
            handle = capture_start(capture, prefix)
            try:
                client = QuicConfiguration(is_client=True, alpn_protocols=[ALPN],
                                           supported_versions=[QuicProtocolVersion.VERSION_1], server_name="localhost")
                client.load_verify_locations(cafile=str(cert))
                client_rng = random.Random(seed_for("client", sid))
                async with connect(HOST, PORT, configuration=client,
                                   create_protocol=ObservedProtocol, wait_connected=True) as proto:
                    state["app_started"] = time.monotonic()
                    reader = writer = None
                    pending = None
                    for seq, msg in enumerate(case["messages"]):
                        delay = state["app_started"] + msg["at"] - time.monotonic()
                        if delay > 0: await asyncio.sleep(delay)
                        if reader is None or not case["persistent_stream"]:
                            reader, writer = await proto.create_stream()
                        if case["label"] == 1:
                            op, token = (0, bytes(16)) if pending is None else (
                                pending[0], safe_operation(*pending))
                        else:
                            op, token = client_rng.randint(1, 4), client_rng.randbytes(16)
                        close = (not case["persistent_stream"]) or seq == len(case["messages"])-1
                        writer.write(frame_bytes(seq, op, token, msg["server_len"], close,
                                                 msg["client_len"], client_rng))
                        if close: writer.write_eof()
                        await writer.drain()
                        reply, received = await read_frame(reader)
                        if reply[0] != seq or received != msg["server_len"]:
                            raise ValueError("Reply sequence/length mismatch")
                        if case["label"] == 0 and reply[2] != safe_operation(op, token):
                            raise ValueError("Benign service response verification failed")
                        pending = (reply[1], reply[2])
                    if state["tasks"]:
                        await asyncio.wait_for(asyncio.gather(*state["tasks"]), 3)
                    await asyncio.sleep(0.10)
                # Context-manager closure completes before the capture stops.
                await asyncio.sleep(0.10)
            finally:
                capture_stop(handle)
            if state["errors"] or state["next_seq"] != len(case["messages"]):
                raise ValueError("Incomplete application behavior")
            if len(state["handshakes"]) != 2 or any(
                h["alpn"] != ALPN or h["resumed"] or h["early_data"] for h in state["handshakes"]):
                raise ValueError("Fresh client/server QUIC handshake not verified")
            raw, wire, trace = extract_capture(capture)
            wire["tshark_v1_frames"] = tshark_check(capture)
            wire["handshakes"] = list(state["handshakes"])
            dump(out / "application_ground_truth" / f"{sid}.json", dict(
                session_id=sid, label=case["label"], behavior=case["behavior"],
                events=state["events"], wire=wire,
                task_results_verified=max(0, len(case["messages"])-1) if case["label"] else 0))
            dump(out / "packet_observations" / f"{sid}.json", trace)
            row = dict(session_id=sid, family=case["family"], block=case["block"],
                       split=case["split"], label=case["label"], direction=case["direction"],
                       behavior=case["behavior"], periodic_benign=int(case["periodic_benign"]),
                       persistent_stream=int(case["persistent_stream"]),
                       pcap_sha256=sha(capture), **raw)
            rows.append(row)
            save_csv(out / "captured_rows.partial.csv", rows)
            print(f"Captured {index+1}/400, id={sid}", flush=True)
    finally:
        server.close()
        # Only the new ephemeral key is removed; it is never a prediction input.
        key.unlink(missing_ok=True)
    save_csv(out / "dataset.csv", rows)
    # Procedural isolation: the trainer sees no test labels or test metadata.
    save_csv(out / "train.csv", [r for r in rows if r["split"] == "train"])
    save_csv(out / "final_test_features.csv", [
        {k:r[k] for k in ("session_id",) + tuple(FEATURES) + BASE}
        for r in rows if r["split"] == "test"])
    save_csv(out / "final_test_ground_truth.csv", [
        {k:r[k] for k in ("session_id", "label", "family", "block", "direction", "behavior", "periodic_benign")}
        for r in rows if r["split"] == "test"])
    return rows


def metrics(y, scores):
    """Independent numerical definitions, with tied-score AUC and AP."""
    y = [int(v) for v in y]
    scores = [float(v) for v in scores]
    pred = [int(v >= 0.5) for v in scores]
    tn = sum(a == 0 and b == 0 for a,b in zip(y,pred))
    fp = sum(a == 0 and b == 1 for a,b in zip(y,pred))
    fn = sum(a == 1 and b == 0 for a,b in zip(y,pred))
    tp = sum(a == 1 and b == 1 for a,b in zip(y,pred))
    def div(a,b): return a/b if b else None
    recall, fpr = div(tp,tp+fn), div(fp,fp+tn)
    precision = div(tp,tp+fp)
    if tp+fp == 0: precision = 0.0
    auc = ap = None
    if 0 in y and 1 in y:
        pos = [p for a,p in zip(y,scores) if a == 1]
        neg = [p for a,p in zip(y,scores) if a == 0]
        auc = sum((a > b) + 0.5*(a == b) for a in pos for b in neg)/(len(pos)*len(neg))
        bins = collections.defaultdict(lambda:[0,0])
        for a,p in zip(y,scores): bins[p][a] += 1
        ctp = seen = 0
        ap = 0.0
        for p in sorted(bins, reverse=True):
            nn, np = bins[p]
            ctp += np
            seen += nn+np
            ap += (np/len(pos))*(ctp/seen)
    return dict(n=len(y), positives=sum(y), negatives=len(y)-sum(y), prevalence=div(sum(y),len(y)),
        tn=tn, fp=fp, fn=fn, tp=tp, confusion_matrix=[[tn,fp],[fn,tp]],
        balanced_accuracy=(recall+1-fpr)/2 if recall is not None and fpr is not None else None,
        precision=precision, recall=recall, f1=div(2*tp,2*tp+fp+fn),
        fpr=fpr, fnr=div(fn,tp+fn), roc_auc=auc, pr_auc_average_precision=ap)


def wilson(k, n):
    if not n: return None
    z = 1.959963984540054
    p = k/n
    a = (p+z*z/(2*n))/(1+z*z/n)
    b = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return [max(0.0,a-b), min(1.0,a+b)]


def fit_and_predict(out):
    """Fits exactly two experimental RFs once, before opening final labels."""
    import numpy as np
    import joblib
    from sklearn.ensemble import RandomForestClassifier
    train = load_csv(out / "train.csv")
    test_x = load_csv(out / "final_test_features.csv")
    if len(train) != 240 or len(test_x) != 160: raise ValueError("Registered sample count mismatch")
    y = np.array([int(r["label"]) for r in train])
    (out / "experimental_models").mkdir()
    model_manifest, probabilities, costs = {}, {}, {}
    trained = {}
    for name, columns in (("four", tuple(FEATURES)), ("baseline", BASE)):
        x = np.asarray([[float(r[k]) for k in columns] for r in train], dtype="float64")
        if not np.isfinite(x).all(): raise ValueError("Nonfinite training predictor")
        model = RandomForestClassifier(**RF)
        t0 = time.perf_counter()
        model.fit(x, y)
        cost = time.perf_counter()-t0
        path = out / "experimental_models" / f"{name}.joblib"
        joblib.dump(dict(model=model, features=list(columns), threshold=0.5,
                         experiment_version=VERSION, historical_S01=False), path)
        trained[name] = (model, columns)
        model_manifest[name] = dict(sha256=sha(path), columns=list(columns), rf=RF,
                                    threshold=0.5, train_sha256=sha(out/"train.csv"))
        costs[name] = dict(training_wall_seconds=cost)
    # Both models and all decisions are frozen before any test prediction or label read.
    dump(out / "FROZEN_EXPERIMENTAL_MODELS.json", model_manifest)
    for name, (model, columns) in trained.items():
        x = np.asarray([[float(r[k]) for k in columns] for r in test_x], dtype="float64")
        if not np.isfinite(x).all(): raise ValueError("Nonfinite final predictor")
        t0 = time.perf_counter()
        p = model.predict_proba(x)[:,list(model.classes_).index(1)]
        elapsed = time.perf_counter()-t0
        costs[name].update(batch_inference_wall_seconds=elapsed,
            batch_amortized_seconds_per_flow=elapsed/len(x), measured_on_edge_device=False,
            scope="model inference only, excludes traffic generation and capture")
        probabilities[name] = p
    predictions = [dict(session_id=r["session_id"], four_score=float(probabilities["four"][i]),
                        baseline_score=float(probabilities["baseline"][i])) for i,r in enumerate(test_x)]
    save_csv(out / "PREDICTIONS_BEFORE_TEST_LABEL_READ.csv", predictions)
    dump(out / "COMPUTATIONAL_COST.json", costs)
    return model_manifest


def ks_smd(a, b):
    import numpy as np
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    z = sorted(set(a.tolist()+b.tolist()))
    ks = max(abs(float((a <= t).mean())-float((b <= t).mean())) for t in z)
    den = math.sqrt((float(a.var(ddof=1))+float(b.var(ddof=1)))/2)
    delta = float(a.mean()-b.mean())
    smd = abs(delta)/den if den > 0 else (0.0 if delta == 0 else 1e99)
    return dict(ks=ks, absolute_smd=smd)


def scientific_controls(rows, out):
    import numpy as np
    failures = []
    nuisance = {}
    for direction in ("upload", "download"):
        for split in ("all", "test"):
            selected = [r for r in rows if r["direction"] == direction and (split == "all" or r["split"] == split)]
            for key in NUISANCE:
                transform = (lambda x:x) if key == "forward_byte_fraction" else math.log1p
                a = [transform(float(r[key])) for r in selected if int(r["label"]) == 0]
                b = [transform(float(r[key])) for r in selected if int(r["label"]) == 1]
                result = ks_smd(a,b)
                # Final subset is reported but does not independently impose
                # a noisy small-sample threshold. Eligibility uses all 400.
                passed = result["ks"] <= CRITERIA["max_nuisance_ks"] and result["absolute_smd"] <= CRITERIA["max_nuisance_abs_log_smd"]
                nuisance[f"{direction}.{split}.{key}"] = dict(**result, passed=passed)
                if split == "all" and not passed: failures.append(f"Nuisance imbalance: {direction}.{key}")
    pair_pass = []
    for block in sorted({r["block"] for r in rows}):
        for direction in ("upload", "download"):
            p = {int(r["label"]):r for r in rows if r["block"] == block and r["direction"] == direction}
            if set(p) != {0,1}: raise ValueError("Incomplete controlled block")
            ratios = {k:max((float(p[0][k])+EPS)/(float(p[1][k])+EPS),
                           (float(p[1][k])+EPS)/(float(p[0][k])+EPS)) for k in NUISANCE[:-1]}
            pair_pass.append(dict(block=block, direction=direction, passed=all(v <= 2 for v in ratios.values()), **ratios))
    fraction = sum(r["passed"] for r in pair_pass)/len(pair_pass)
    save_csv(out / "paired_nuisance_control.csv", pair_pass)
    if fraction < CRITERIA["min_factor_two_pair_fraction"]: failures.append("Insufficient paired nuisance overlap")
    agreement = sum((float(r["forward_byte_fraction"]) > 0.5) == (r["direction"] == "upload") for r in rows)/len(rows)
    if agreement < CRITERIA["min_observed_direction_agreement"]: failures.append("Intended directional groups not observed")
    train_f = {r["family"] for r in rows if r["split"] == "train"}
    test_f = {r["family"] for r in rows if r["split"] == "test"}
    if train_f & test_f: failures.append("Family leakage")
    train_blocks = {r["block"] for r in rows if r["split"] == "train"}
    test_blocks = {r["block"] for r in rows if r["split"] == "test"}
    if train_blocks & test_blocks: failures.append("Block leakage")
    train_hashes = {r["pcap_sha256"] for r in rows if r["split"] == "train"}
    if any(r["pcap_sha256"] in train_hashes for r in rows if r["split"] == "test"):
        failures.append("Exact captured-file duplicate crosses split")
    traces = {r["session_id"]:json.loads((out/"packet_observations"/(r["session_id"]+".json")).read_text()) for r in rows}
    near = []
    # Compare complete ordered size/direction traces and normalized timing.
    # Similar four-feature vectors alone are deliberately NOT called duplicates.
    for a in [r for r in rows if r["split"] == "train"]:
        ta = np.asarray(traces[a["session_id"]], dtype=float)
        for b in [r for r in rows if r["split"] == "test"]:
            tb = np.asarray(traces[b["session_id"]], dtype=float)
            if ta.shape != tb.shape or not np.array_equal(ta[:,0],tb[:,0]): continue
            size = float(np.abs(ta[:,1]-tb[:,1]).mean()/max(1,ta[:,1].mean(),tb[:,1].mean()))
            timing = float(np.abs(ta[:,2]/max(EPS,ta[-1,2])-tb[:,2]/max(EPS,tb[-1,2])).mean())
            if size <= 0.005 and timing <= 0.002:
                near.append(dict(train=a["session_id"],test=b["session_id"],size_distance=size,time_distance=timing))
    if near: failures.append("Near-duplicate full packet trace crosses split")
    for r in rows: check_decimal(r)
    association = {}
    final = [r for r in rows if r["split"] == "test"]
    y = [int(r["label"]) for r in final]
    saved_scores = {r["session_id"]:float(r["four_score"]) for r in load_csv(out/"PREDICTIONS_BEFORE_TEST_LABEL_READ.csv")}
    four_scores = np.asarray([saved_scores[r["session_id"]] for r in final])
    for k in tuple(FEATURES) + NUISANCE:
        scores = [float(r[k]) for r in final]
        # Rank-only diagnostics are NOT added to predictors or used for tuning.
        ranks = {v:i/max(1,len(set(scores))-1) for i,v in enumerate(sorted(set(scores)))}
        auc = metrics(y,[ranks[v] for v in scores])["roc_auc"]
        ranked = np.asarray([ranks[v] for v in scores])
        corr = float(np.corrcoef(ranked,four_scores)[0,1]) if ranked.std()>0 and four_scores.std()>0 else None
        association[k] = dict(univariate_auc=auc, orientation_free_auc=max(auc,1-auc),
                              rank_correlation_with_four_scores=corr)
        if k in NUISANCE and max(auc,1-auc)>CRITERIA["max_single_nuisance_orientation_free_auc"]:
            failures.append("A single nuisance variable discriminates final labels: "+k)
    result = dict(passed=not failures, failures=failures, nuisance=nuisance,
        pair_factor_two_pass_fraction=fraction, observed_direction_agreement=agreement,
        families_disjoint=not bool(train_f & test_f), blocks_disjoint=not bool(train_blocks & test_blocks),
        near_duplicates=near, univariate_rank_diagnostics=association,
        feature_whitelist=list(FEATURES), baseline_whitelist=list(BASE),
        feature_reconstruction_checks=len(rows)*4,
        caveat="Controls detect defined shortcuts, not every possible simulator artifact. One implementation, ten families and four final-test families limit generalization.")
    dump(out / "SCIENTIFIC_CONTROLS.json", result)
    return result


def reconstruct_predictions(out):
    """Read already-saved probabilities, never load, fit or alter a model."""
    from sklearn import metrics as sm
    truth = load_csv(out / "final_test_ground_truth.csv")
    pred = load_csv(out / "PREDICTIONS_BEFORE_TEST_LABEL_READ.csv")
    pmap = {r["session_id"]:r for r in pred}
    if len(pmap) != 160 or len(truth) != 160 or {r["session_id"] for r in truth} != set(pmap):
        raise ValueError("Missing, duplicate or mismatched saved final predictions")
    joined = [dict(**r, **{k:float(v) for k,v in pmap[r["session_id"]].items() if k != "session_id"}) for r in truth]
    result = {}
    for name, column in (("four", "four_score"), ("baseline", "baseline_score")):
        y, p = [int(r["label"]) for r in joined], [float(r[column]) for r in joined]
        m = metrics(y,p)
        yhat = [int(v >= 0.5) for v in p]
        independent = dict(balanced_accuracy=sm.balanced_accuracy_score(y,yhat),
            precision=sm.precision_score(y,yhat,zero_division=0),
            recall=sm.recall_score(y,yhat), f1=sm.f1_score(y,yhat),
            roc_auc=sm.roc_auc_score(y,p), pr_auc_average_precision=sm.average_precision_score(y,p))
        for k,v in independent.items():
            if not math.isclose(m[k],float(v),rel_tol=1e-12,abs_tol=1e-12):
                raise ValueError(f"Independent metric reconstruction failed: {name}.{k}")
        m["wilson_95"] = dict(precision=wilson(m["tp"],m["tp"]+m["fp"]),
            recall=wilson(m["tp"],m["positives"]), fpr=wilson(m["fp"],m["negatives"]),
            fnr=wilson(m["fn"],m["positives"]))
        group = {}
        for label in (0,1):
            for direction in ("upload","download"):
                selected = [r for r in joined if int(r["label"]) == label and r["direction"] == direction]
                gm = metrics([label]*len(selected),[r[column] for r in selected])
                gm["class_error_wilson_95"] = wilson(gm["fp"] if label == 0 else gm["fn"],len(selected))
                group[f"{label}_{direction}"] = gm
        periodic = [r for r in joined if int(r["periodic_benign"]) == 1]
        group["benign_periodic"] = metrics([0]*len(periodic),[r[column] for r in periodic]) if periodic else None
        for direction in ("upload","download"):
            selected = [r for r in joined if r["direction"] == direction]
            group["both_classes_"+direction] = metrics([int(r["label"]) for r in selected],[r[column] for r in selected])
        m["groups"] = group
        m["family_performance"] = {f:metrics([int(r["label"]) for r in joined if r["family"]==f],
            [r[column] for r in joined if r["family"]==f]) for f in sorted({r["family"] for r in joined})}
        result[name] = m
    result["balanced_accuracy_advantage"] = result["four"]["balanced_accuracy"]-result["baseline"]["balanced_accuracy"]
    families = sorted({r["family"] for r in joined})
    clusters = {f:[r for r in joined if r["family"] == f] for f in families}
    samples = collections.defaultdict(list)
    rng = random.Random(BOOTSTRAP_SEED)
    for _ in range(5000):
        selected = [r for _ in families for r in clusters[rng.choice(families)]]
        y = [int(r["label"]) for r in selected]
        a, b = metrics(y,[r["four_score"] for r in selected]), metrics(y,[r["baseline_score"] for r in selected])
        for name,m in (("four",a),("baseline",b)):
            for k in ("balanced_accuracy","precision","recall","f1","fpr","fnr","roc_auc","pr_auc_average_precision"):
                samples[name+"."+k].append(m[k])
            bu = [r for r in selected if int(r["label"]) == 0 and r["direction"] == "upload"]
            samples[name+".benign_upload_fpr"].append(sum(r[name+"_score"] >= 0.5 for r in bu)/len(bu))
        samples["balanced_accuracy_advantage"].append(a["balanced_accuracy"]-b["balanced_accuracy"])
    import numpy as np
    result["family_cluster_bootstrap_95"] = {k:[float(v) for v in np.quantile(a,[0.025,0.975])] for k,a in samples.items()}
    result["uncertainty_limits"] = dict(final_families=len(families), resamples=5000,
        warning="Four final families give imprecise family-level uncertainty. Zero-error bootstrap intervals can collapse; Wilson bounds remain nonzero and assume independent Bernoulli sessions. Neither proves population-wide zero error.")
    four_only = baseline_only = both = neither = 0
    paired = []
    for r in joined:
        y = int(r["label"])
        af, ab = int(r["four_score"] >= 0.5), int(r["baseline_score"] >= 0.5)
        ac, bc = af == y, ab == y
        four_only += ac and not bc
        baseline_only += bc and not ac
        both += ac and bc
        neither += not ac and not bc
        paired.append(dict(**r,four_prediction=af,baseline_prediction=ab,
                           four_error=int(not ac),baseline_error=int(not bc)))
    discord = four_only+baseline_only
    pvalue = min(1.0,2*sum(math.comb(discord,j) for j in range(min(four_only,baseline_only)+1))/2**discord) if discord else 1.0
    result["paired_comparison"] = dict(four_only_correct=int(four_only), baseline_only_correct=int(baseline_only),
        both_correct=int(both), both_wrong=int(neither), exact_mcnemar_p=pvalue,
        inference_limit="McNemar is descriptive here because family dependence is not modeled; primary uncertainty is clustered")
    save_csv(out / "sample_predictions.csv",paired)
    dump(out / "FULL_EVALUATION.json",result)
    return result


def decide(evaluation, controls):
    a = evaluation["four"]
    conditions = dict(
        scientific_controls=controls["passed"],
        balanced_accuracy=a["balanced_accuracy"] >= CRITERIA["min_balanced_accuracy"],
        baseline_advantage=evaluation["balanced_accuracy_advantage"] >= CRITERIA["min_baseline_ba_advantage"],
        overall_fpr=a["fpr"] <= CRITERIA["max_fpr"],
        benign_upload_fpr=a["groups"]["0_upload"]["fpr"] <= CRITERIA["max_benign_upload_fpr"])
    favorable = all(conditions.values())
    return dict(decision="GO" if favorable else "NO-GO",conditions=conditions,
        reason="all preregistered criteria met" if favorable else
               ("scientific-control failure" if not controls["passed"] else "predictive-performance failure"),
        scope="only the newly simulated QUIC behaviors, not real C2 detection or historical S01 validation",
        next_experiments_authorized=False)


def report_ar(out, decision, evaluation=None, controls=None, error=None):
    lines = ["تجربة Thesis Tasnim الجديدة المضبوطة", "القرار، "+decision["decision"]+"."]
    if error:
        lines += ["تعذر إكمال تجربة صالحة. السبب، "+error,
                  "لا تمثل هذه الحالة فشلًا علميًا للميزات. لا توجد مقاييس أداء نهائية صالحة."]
    if evaluation:
        lines += ["اكتملت 400 جلسة QUIC جديدة. استخدم التدريب 240 جلسة، وبقيت 160 جلسة للاختبار النهائي، بواقع 40 لكل مجموعة اتجاهية.",
                  "هذه محاكاة آمنة لدوري التطبيق، وليست برمجيات C2 حقيقية أو اختبارًا خارجيًا. لا يستخدم البرنامج HTTP/3.",
                  "استخدم البرنامج Random Forest تجريبيين جديدين. لم يقرأ S01 أو يعِد تدريبه."]
        for name,title in (("four","الميزات الأربع"),("baseline","المقارن الأساسي")):
            m = evaluation[name]
            lines.append(title+"، "+", ".join(f"{k} = {m[k]:.6f}" for k in
                ("balanced_accuracy","precision","recall","f1","fpr","fnr","roc_auc","pr_auc_average_precision"))+".")
            lines.append("مصفوفة الالتباس، TN = %d, FP = %d, FN = %d, TP = %d." % (m["tn"],m["fp"],m["fn"],m["tp"]))
            for group_name,title_g in (("0_upload","الحميد الغالب عليه الرفع"),("0_download","الحميد الغالب عليه التنزيل"),
                                       ("1_upload","C2-like الغالب عليه الرفع"),("1_download","C2-like الغالب عليه التنزيل")):
                gm=m["groups"][group_name]
                error_rate=gm["fpr"] if group_name.startswith("0") else gm["fnr"]
                lines.append(title_g+"، العدد = %d, معدل الخطأ = %.6f, مجال Wilson = %s." % (gm["n"],error_rate,gm["class_error_wilson_95"]))
            interval=evaluation["family_cluster_bootstrap_95"][name+".balanced_accuracy"]
            lines.append("مجال الدقة المتوازنة بإعادة معاينة العائلات، "+str(interval)+".")
        lines.append("فرق الدقة المتوازنة، %.6f." % evaluation["balanced_accuracy_advantage"])
        lines.append("ضوابط التحيز، "+("اجتازت الحدود المحددة مسبقًا." if controls["passed"] else "لم تجتز الحدود المحددة مسبقًا."))
        lines += ["تُحفظ أسباب فشل الضبط في SCIENTIFIC_CONTROLS.json. لا تُحذف أي حالة ولا تُستبدل بعد الالتقاط.",
                  "تُحفظ فواصل الثقة، ومقاييس المجموعات الأربع، وأخطاء المزامنة الدورية، والمقارنة المقترنة في FULL_EVALUATION.json.",
                  "يعتمد تقدير عدم اليقين على أربع عائلات اختبار فقط. لا تعني الأخطاء الصفرية انعدام احتمال الخطأ في المجتمع.",
                  "تعكس كلفة التنفيذ استدلال النموذج على هذا الجهاز فقط. لا تثبت قابلية النشر على جهاز طرفي."]
    lines += ["تقتصر النتيجة على السيناريوهات المعلنة. لا تثبت نتيجة إيجابية أصالة دكتوراه أو كشف QUIC-C2 خبيث حقيقي.",
              "يتوقف البرنامج بعد هذه النتيجة. لا يغير المولد أو البذور أو الميزات أو العتبة، ولا يبدأ تجربة إنقاذ."]
    (out / "FINAL_REPORT_AR.txt").write_text("\n\n".join(lines)+"\n",encoding="utf-8")


def archive(out):
    files = [p for p in sorted(out.rglob("*")) if p.is_file() and p.name != "SHA256SUMS.json"]
    dump(out / "SHA256SUMS.json",{str(p.relative_to(out)):sha(p) for p in files})
    target = out.with_name(out.name+"_RESULT.zip")
    with zipfile.ZipFile(target,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(out.rglob("*")):
            if p.is_file(): z.write(p,str(p.relative_to(out)))
    print("RETURN_THIS_FILE:",str(target),flush=True)
    print("ARCHIVE_SHA256:",sha(target),flush=True)


def run_once(root):
    root = root.expanduser().resolve()
    if root.exists(): raise FileExistsError("Output already exists. Re-running/replacing samples is prohibited")
    if "/quic_c2_project" in str(root) or "/tasnim_quic_lab_results" in str(root):
        raise ValueError("Output must be outside historical project and lab results")
    root.mkdir(parents=True,exist_ok=False)
    status = preflight()
    dump(root / "ENVIRONMENT.json",status)
    cases = make_cases()
    design = registered_design(cases)
    for name in ("tasnim_controlled_quic.py","frozen_features.py"):
        shutil.copyfile(Path(__file__).with_name(name),root/name)
    dump(root / "REGISTERED_DESIGN.json",design)
    dump(root / "REGISTERED_SESSION_PLANS.json",cases)
    dump(root / "REGISTRATION_SHA256.json",{n:sha(root/n) for n in (
        "REGISTERED_DESIGN.json","REGISTERED_SESSION_PLANS.json","tasnim_controlled_quic.py","frozen_features.py")})
    if status["status"] != "READY":
        decision = dict(decision="INCONCLUSIVE",reason="environment blocked",errors=status["errors"],
                        generated_sessions=0,trained_models=0)
        dump(root / "FINAL_DECISION.json",decision)
        report_ar(root,decision,error=". ".join(status["errors"]))
        archive(root)
        return 2
    (root / "ONE_EXPERIMENT_STARTED.lock").write_text(datetime.now(timezone.utc).isoformat()+"\n")
    started = time.monotonic()
    try:
        rows = asyncio.run(asyncio.wait_for(generate(cases,root,status["capture_prefix"],started),2700))
        if len(rows) != 400: raise ValueError("Incomplete experiment, no replacement permitted")
        for name,digest in json.loads((root/"REGISTRATION_SHA256.json").read_text()).items():
            if sha(root/name)!=digest: raise ValueError("Registered input changed during generation: "+name)
        fit_and_predict(root)
        controls = scientific_controls(rows,root)
        evaluation = reconstruct_predictions(root)
        decision = decide(evaluation,controls)
        dump(root / "FINAL_DECISION.json",decision)
        report_ar(root,decision,evaluation,controls)
        print("FINAL DECISION:",decision["decision"],flush=True)
        print("Four-feature balanced accuracy:",evaluation["four"]["balanced_accuracy"],flush=True)
        print("Baseline balanced accuracy:",evaluation["baseline"]["balanced_accuracy"],flush=True)
    except BaseException as e:
        (root / "TECHNICAL_EXCEPTION.txt").write_text(traceback.format_exc(),encoding="utf-8")
        decision = dict(decision="INCONCLUSIVE",reason="technical or essential validity failure",
                        error=f"{type(e).__name__}: {e}",partial_data_not_replaced=True)
        dump(root / "FINAL_DECISION.json",decision)
        report_ar(root,decision,error=decision["error"])
        print("FINAL DECISION: INCONCLUSIVE",flush=True)
        archive(root)
        return 2
    archive(root)
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--run",action="store_true")
    group.add_argument("--preflight",action="store_true")
    group.add_argument("--design",action="store_true")
    group.add_argument("--verify-existing",type=Path)
    ap.add_argument("--output-root",type=Path,default=Path.home()/"tasnim_controlled_quic_results_20261023")
    args = ap.parse_args()
    if args.preflight:
        result = preflight()
        print(json.dumps(result,indent=2,ensure_ascii=False))
        return 0 if result["status"] == "READY" else 2
    if args.design:
        print(json.dumps(registered_design(make_cases()),indent=2,ensure_ascii=False))
        return 0
    if args.verify_existing:
        # Reconstruct in a new verification directory, preserving all originals.
        original = args.verify_existing.expanduser().resolve()
        target = original.with_name(original.name+"_METRIC_RECONSTRUCTION")
        target.mkdir(exist_ok=False)
        for name in ("final_test_ground_truth.csv","PREDICTIONS_BEFORE_TEST_LABEL_READ.csv"):
            shutil.copyfile(original/name,target/name)
        result = reconstruct_predictions(target)
        print("Saved independent metric reconstruction:",str(target))
        print("balanced_accuracy_advantage:",result["balanced_accuracy_advantage"])
        return 0
    return run_once(args.output_root)


if __name__ == "__main__":
    sys.exit(main())
