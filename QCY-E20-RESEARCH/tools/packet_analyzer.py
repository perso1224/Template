#!/usr/bin/env python3
"""HEX packet viewer, annotator and packet-database manager for the QCY E20 project.

Usage examples
  python3 tools/packet_analyzer.py decode "FE DC BA 00 FF 00 02 00 16 EF"
  python3 tools/packet_analyzer.py decode --json "fedcba00ff00020016ef"
  python3 tools/packet_analyzer.py advert "1C52 4779 ..."
  python3 tools/packet_analyzer.py add --hex "..." --direction rx --trigger "..." \
        --experiment EXP-003 --confidence VERIFIED [--timestamp ...]
  python3 tools/packet_analyzer.py list
  python3 tools/packet_analyzer.py report > logs/report.md
  python3 tools/packet_analyzer.py safety "FE DC BA C0 FF 00 04 00 FE 01 17 EF"
  python3 tools/packet_analyzer.py build-request 0x17 --sn 0

The database is protocol/PACKET_DATABASE.json. Records are append-only: existing
records are never rewritten by this tool.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol_decoder as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "protocol" / "PACKET_DATABASE.json"
DIRECTIONS = {"rx", "tx", "adv"}
CONFIDENCES = {pd.VERIFIED, pd.SOURCE, pd.HYPOTHESIS, pd.UNKNOWN}


# --------------------------------------------------------------------------- database

def load_db(path: Path) -> dict:
    if not path.exists():
        return {"schema": 1, "packets": []}
    with path.open(encoding="utf-8") as fh:
        db = json.load(fh)
    db.setdefault("packets", [])
    return db


def save_db(path: Path, db: dict) -> None:
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        json.dump(db, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    tmp.replace(path)


def next_id(db: dict) -> str:
    n = 0
    for p in db["packets"]:
        try:
            n = max(n, int(str(p.get("id", "PKT-0")).split("-")[-1]))
        except ValueError:
            pass
    return f"PKT-{n + 1:04d}"


def make_record(db: dict, *, raw: bytes, direction: str, trigger: str, characteristic: str,
                experiment: str, confidence: str, timestamp: str | None, source: str,
                notes: str = "") -> dict:
    if direction not in DIRECTIONS:
        raise ValueError(f"direction must be one of {sorted(DIRECTIONS)}")
    if confidence not in CONFIDENCES:
        raise ValueError(f"confidence must be one of {sorted(CONFIDENCES)}")
    decoded = pd.decode(raw) if direction != "adv" else None
    interp = summarise(raw, direction)
    return {
        "id": next_id(db),
        "timestamp": timestamp or _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
        "timestamp_source": "user-reported" if timestamp else "time the record was added (not the capture time)",
        "direction": direction,
        "characteristic": characteristic,
        "raw_hex": pd.to_hex(raw),
        "length": len(raw),
        "trigger": trigger,
        "experiment": experiment,
        "interpretation": interp,
        "confidence": confidence,
        "source": source,
        "notes": notes,
        "decoded": decoded,
    }


def summarise(raw: bytes, direction: str) -> str:
    if direction == "adv":
        a = pd.parse_advert(raw)
        return (f"QCY advert vendor {a.get('vendor_id_hex')} ({'E20' if a.get('is_e20') else 'not E20'}), "
                f"chip family {a.get('chip_family')}")
    d = pd.decode(raw)
    if not d["frames"]:
        return f"no RCSP frame found ({d['protocol']})"
    parts = []
    for f in d["frames"]:
        s = f"RCSP {f['type']} {f['opcode_name']} sn={f['sn']}"
        if f["type"] == "answer":
            s += f" status={f['status']}"
        s += f" payload=[{f['payload'] or 'empty'}]"
        parts.append(s)
    return "; ".join(parts)


# --------------------------------------------------------------------------- printing

def print_decoded(d: dict) -> None:
    print(f"RAW     : {d['raw']}  ({d['length']} bytes)")
    print(f"PROTOCOL: {d['protocol']}")
    for w in d["warnings"]:
        print(f"WARNING : {w}")
    for n, f in enumerate(d["frames"], 1):
        print(f"\nFrame {n} @ offset {f['offset']}: {f['type'].upper()} {f['opcode']} {f['opcode_name']}"
              f"  sn={f['sn']}" + (f" status={f['status']}" if f['type'] == 'answer' else "")
              + f"  safety={f['safety']}")
        print(f"  {'off':>3} {'len':>3}  {'field':<13} {'bytes':<24} {'confidence':<10} meaning")
        for fl in f["fields"]:
            print(f"  {fl['offset']:>3} {fl['length']:>3}  {fl['name']:<13} {fl['raw']:<24} {fl['confidence']:<10} {fl['meaning']}")
    if d.get("qcy_items"):
        print("\nQCY A001 items:")
        for it in d["qcy_items"]:
            print(f"  {it['item']} {it['name']}: {it['value']}")
    if d["leftover"]:
        print(f"\nINCOMPLETE (waiting for more notifications): {d['leftover']}")


def report(db: dict) -> str:
    lines = ["# Packet database report", "",
             f"Generated {_dt.datetime.now(_dt.timezone.utc).isoformat(timespec='seconds')} from PACKET_DATABASE.json", "",
             "| ID | Time | Dir | Char | Raw HEX | Trigger | Interpretation | Confidence |",
             "|----|------|-----|------|---------|---------|----------------|------------|"]
    for p in db["packets"]:
        lines.append(f"| {p['id']} | {p['timestamp']} | {p['direction']} | {p.get('characteristic', '')} | "
                     f"`{p['raw_hex']}` | {p['trigger']} | {p['interpretation']} | {p['confidence']} |")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- CLI

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("decode", help="decode one HEX packet")
    s.add_argument("hex", nargs="+")
    s.add_argument("--json", action="store_true")

    s = sub.add_parser("advert", help="decode QCY manufacturer data")
    s.add_argument("hex", nargs="+")

    s = sub.add_parser("add", help="append a packet record to the database")
    s.add_argument("--hex", required=True)
    s.add_argument("--direction", required=True, choices=sorted(DIRECTIONS))
    s.add_argument("--trigger", required=True)
    s.add_argument("--characteristic", default="A002/0002")
    s.add_argument("--experiment", default="")
    s.add_argument("--confidence", default=pd.VERIFIED, choices=sorted(CONFIDENCES))
    s.add_argument("--timestamp")
    s.add_argument("--source", default="nRF Connect for Mobile (iOS) screenshot")
    s.add_argument("--notes", default="")

    sub.add_parser("list", help="list database records")
    sub.add_parser("report", help="markdown report of the database")

    s = sub.add_parser("safety", help="classify whether a frame may ever be sent")
    s.add_argument("hex", nargs="+")

    s = sub.add_parser("build-request", help="build a read-only QCY REQUEST frame for one item")
    s.add_argument("item", type=lambda v: int(v, 0))
    s.add_argument("--sn", type=lambda v: int(v, 0), default=0)

    a = ap.parse_args(argv)

    if a.cmd == "decode":
        d = pd.decode(pd.parse_hex(" ".join(a.hex)))
        print(json.dumps(d, indent=2)) if a.json else print_decoded(d)
    elif a.cmd == "advert":
        print(json.dumps(pd.parse_advert(pd.parse_hex(" ".join(a.hex))), indent=2))
    elif a.cmd == "add":
        db = load_db(a.db)
        rec = make_record(db, raw=pd.parse_hex(a.hex), direction=a.direction, trigger=a.trigger,
                          characteristic=a.characteristic, experiment=a.experiment, confidence=a.confidence,
                          timestamp=a.timestamp, source=a.source, notes=a.notes)
        db["packets"].append(rec)
        save_db(a.db, db)
        print(f"added {rec['id']}: {rec['interpretation']}")
    elif a.cmd == "list":
        for p in load_db(a.db)["packets"]:
            print(f"{p['id']}  {p['timestamp']}  {p['direction']:<3} {p['raw_hex']:<40} {p['confidence']:<10} {p['trigger']}")
    elif a.cmd == "report":
        print(report(load_db(a.db)), end="")
    elif a.cmd == "safety":
        print(json.dumps(pd.classify_safety(pd.parse_hex(" ".join(a.hex))), indent=2))
    elif a.cmd == "build-request":
        frame = pd.request_item(a.item, a.sn)
        print(pd.to_hex(frame))
        print(f"# asks the earbuds to report {pd.item_name(a.item)}; safety: {pd.classify_safety(frame)['level']}")
        print("# NOT sent by this tool. Sending requires explicit user approval (see BLE_PROTOCOL.md section 7).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
