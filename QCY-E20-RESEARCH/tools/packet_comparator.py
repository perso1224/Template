#!/usr/bin/env python3
"""Compare QCY E20 packets or whole captures (the core tool of the state-comparison experiments).

  python3 tools/packet_comparator.py bytes "FE DC BA 00 FF 00 02 00 16 EF" "FE DC BA 00 FF 00 02 00 17 EF"
  python3 tools/packet_comparator.py captures logs/before.txt logs/after.txt
  python3 tools/packet_comparator.py db PKT-0001 PKT-0002

A capture file is one HEX packet per line; '#' starts a comment. JSON output with --json.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol_decoder as pd  # noqa: E402
import packet_analyzer as pa  # noqa: E402


def field_name_at(raw: bytes, offset: int) -> str:
    frames, _, _ = pd.parse_frames(raw)
    for fr in frames:
        if fr.offset <= offset < fr.offset + len(fr.raw):
            rel = offset - fr.offset
            for f in pd.annotate_frame(fr):
                if f.offset <= rel < f.offset + max(f.length, 1):
                    return f.name
    return "?"


def compare_bytes(a: bytes, b: bytes) -> dict:
    n = max(len(a), len(b))
    diffs = []
    for i in range(n):
        x = a[i] if i < len(a) else None
        y = b[i] if i < len(b) else None
        if x != y:
            diffs.append({
                "offset": i,
                "a": None if x is None else f"{x:02X}",
                "b": None if y is None else f"{y:02X}",
                "field_a": field_name_at(a, i) if x is not None else None,
                "field_b": field_name_at(b, i) if y is not None else None,
                "xor": None if x is None or y is None else f"{x ^ y:02X}",
            })
    da, db_ = pd.decode(a), pd.decode(b)
    semantic = []
    for i, (fa, fb) in enumerate(zip(da["frames"], db_["frames"])):
        for key in ("type", "opcode_name", "sn", "status", "payload"):
            if fa[key] != fb[key]:
                semantic.append({"frame": i, "key": key, "a": fa[key], "b": fb[key]})
    if len(da["frames"]) != len(db_["frames"]):
        semantic.append({"frame": None, "key": "frame_count", "a": len(da["frames"]), "b": len(db_["frames"])})
    only_sn = bool(semantic) and all(s["key"] == "sn" for s in semantic)
    return {
        "a": pd.to_hex(a), "b": pd.to_hex(b),
        "length_a": len(a), "length_b": len(b),
        "identical": a == b,
        "byte_diffs": diffs,
        "semantic_diffs": semantic,
        "only_sequence_number_differs": only_sn,
    }


def frame_key(frame: dict) -> tuple:
    """Key used to align frames across captures: same type/opcode and, for custom frames, same item ids."""
    items = ()
    if frame["opcode"] == "0xFF" and frame["payload"]:
        parsed, _ = pd.parse_qcy_items(pd.parse_hex(frame["payload"]))
        items = tuple(i for i, _ in parsed)
    return (frame["type"], frame["opcode"], items)


def compare_captures(before: list[bytes], after: list[bytes]) -> dict:
    def frames(packets):
        out = []
        for p in packets:
            out.extend(pd.decode(p)["frames"])
        return out

    fa, fb = frames(before), frames(after)
    ka, kb = Counter(frame_key(f) for f in fa), Counter(frame_key(f) for f in fb)
    changed = []
    by_key_a = {}
    for f in fa:
        by_key_a.setdefault(frame_key(f), []).append(f)
    by_key_b = {}
    for f in fb:
        by_key_b.setdefault(frame_key(f), []).append(f)
    for k in sorted(set(by_key_a) & set(by_key_b), key=str):
        pa_ = {f["payload"] for f in by_key_a[k]}
        pb_ = {f["payload"] for f in by_key_b[k]}
        if pa_ != pb_:
            changed.append({"key": str(k), "before": sorted(pa_), "after": sorted(pb_)})
    return {
        "packets_before": len(before), "packets_after": len(after),
        "frames_before": len(fa), "frames_after": len(fb),
        "only_before": [str(k) for k in ka if k not in kb],
        "only_after": [str(k) for k in kb if k not in ka],
        "payload_changes": changed,
    }


def read_capture(path: Path) -> list[bytes]:
    with path.open(encoding="utf-8") as fh:
        return list(pd.iter_hex_lines(fh))


def print_bytes_diff(r: dict) -> None:
    print(f"A: {r['a']}  ({r['length_a']} B)")
    print(f"B: {r['b']}  ({r['length_b']} B)")
    if r["identical"]:
        print("identical")
        return
    print(f"{'off':>4}  A   B   xor field")
    for d in r["byte_diffs"]:
        print(f"{d['offset']:>4}  {d['a'] or '--':<3} {d['b'] or '--':<3} {d['xor'] or '--':<3} {d['field_a'] or d['field_b']}")
    for s in r["semantic_diffs"]:
        print(f"semantic: frame {s['frame']} {s['key']}: {s['a']} -> {s['b']}")
    if r["only_sequence_number_differs"]:
        print("NOTE: only the RCSP sequence number differs; the packets carry the same meaning.")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("bytes")
    s.add_argument("a")
    s.add_argument("b")
    s = sub.add_parser("captures")
    s.add_argument("before", type=Path)
    s.add_argument("after", type=Path)
    s = sub.add_parser("db")
    s.add_argument("id_a")
    s.add_argument("id_b")
    s.add_argument("--db", type=Path, default=pa.DEFAULT_DB)
    a = ap.parse_args(argv)

    if a.cmd == "bytes":
        r = compare_bytes(pd.parse_hex(a.a), pd.parse_hex(a.b))
    elif a.cmd == "db":
        recs = {p["id"]: p for p in pa.load_db(a.db)["packets"]}
        r = compare_bytes(pd.parse_hex(recs[a.id_a]["raw_hex"]), pd.parse_hex(recs[a.id_b]["raw_hex"]))
    else:
        r = compare_captures(read_capture(a.before), read_capture(a.after))
        print(json.dumps(r, indent=2))
        return 0
    print(json.dumps(r, indent=2)) if a.json else print_bytes_diff(r)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
