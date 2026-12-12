"""Packet database and comparator tests."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import packet_analyzer as pa  # noqa: E402
import packet_comparator as pc  # noqa: E402
import protocol_decoder as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def test_add_and_list_roundtrip(tmp_path, capsys):
    db = tmp_path / "db.json"
    assert pa.main(["--db", str(db), "add", "--hex", "FE DC BA 00 FF 00 02 00 16 EF", "--direction", "rx",
                    "--trigger", "test", "--timestamp", "2026-12-12T00:00:00Z"]) == 0
    assert pa.main(["--db", str(db), "add", "--hex", "FE DC BA 00 FF 00 02 00 17 EF", "--direction", "rx",
                    "--trigger", "test2"]) == 0
    data = json.loads(db.read_text())
    assert [p["id"] for p in data["packets"]] == ["PKT-0001", "PKT-0002"]
    first = data["packets"][0]
    assert first["timestamp_source"] == "user-reported"
    assert "CUSTOM" in first["interpretation"] and "sn=22" in first["interpretation"]
    for key in ("raw_hex", "timestamp", "direction", "trigger", "interpretation", "confidence"):
        assert key in first
    capsys.readouterr()
    pa.main(["--db", str(db), "list"])
    assert "PKT-0002" in capsys.readouterr().out


def test_report_markdown(tmp_path):
    db = tmp_path / "db.json"
    pa.main(["--db", str(db), "add", "--hex", "fedcba00ff00020016ef", "--direction", "rx", "--trigger", "t"])
    md = pa.report(pa.load_db(db))
    assert "| PKT-0001 |" in md and "`FE DC BA 00 FF 00 02 00 16 EF`" in md


def test_project_database_is_valid():
    data = json.loads((ROOT / "protocol" / "PACKET_DATABASE.json").read_text())
    ids = [p["id"] for p in data["packets"]]
    assert len(ids) == len(set(ids))
    for p in data["packets"]:
        pd.parse_hex(p["raw_hex"])
        assert p["confidence"] in pa.CONFIDENCES
        assert p["direction"] in pa.DIRECTIONS


def test_json_databases_parse():
    for name in ("UUID_DATABASE.json", "COMMAND_DATABASE.json", "PACKET_DATABASE.json"):
        json.loads((ROOT / "protocol" / name).read_text())


def test_compare_only_sn():
    r = pc.compare_bytes(pd.parse_hex("FE DC BA 00 FF 00 02 00 16 EF"), pd.parse_hex("FE DC BA 00 FF 00 02 00 17 EF"))
    assert not r["identical"]
    assert [d["offset"] for d in r["byte_diffs"]] == [8]
    assert r["byte_diffs"][0]["field_a"] == "sn"
    assert r["only_sequence_number_differs"]


def test_compare_payload_change_and_length():
    a = pd.build_frame(0xFF, 1, bytes.fromhex("17030105 00".replace(" ", "")), command=False, wants_answer=False)
    b = pd.build_frame(0xFF, 1, bytes.fromhex("1703020000"), command=False, wants_answer=False)
    r = pc.compare_bytes(a, b)
    assert {s["key"] for s in r["semantic_diffs"]} == {"payload"}
    assert not r["only_sequence_number_differs"]
    r2 = pc.compare_bytes(a, a + b"\x00")
    assert r2["byte_diffs"][-1]["b"] == "00" and r2["byte_diffs"][-1]["a"] is None


def test_compare_captures(tmp_path):
    before = tmp_path / "before.txt"
    after = tmp_path / "after.txt"
    on = pd.build_frame(0xFF, 4, bytes.fromhex("2a0101"), command=False, wants_answer=False)
    off = pd.build_frame(0xFF, 9, bytes.fromhex("2a0100"), command=False, wants_answer=False)
    before.write_text("# wind on\n" + pd.to_hex(on) + "\n")
    after.write_text(pd.to_hex(off) + "  # wind off\n")
    r = pc.compare_captures(pc.read_capture(before), pc.read_capture(after))
    assert r["payload_changes"] and r["payload_changes"][0]["before"] == ["2A 01 01"]
    assert r["payload_changes"][0]["after"] == ["2A 01 00"]
