"""Protocol decoder tests. Vectors come from inspected sources (cited) or from the user's E20."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import protocol_decoder as pd  # noqa: E402

# Observed on the user's E20 with nRF Connect (OBS-003).
E20_NOTIFY = "FE DC BA 00 FF 00 02 00 16 EF"


def test_parse_hex_formats():
    want = bytes([0xFE, 0xDC, 0xBA])
    for s in ("FE DC BA", "fedcba", "0xFE,0xDC,0xBA", "FE:DC:BA", "<fedcba>", "0xFEDCBA"):
        assert pd.parse_hex(s) == want
    with pytest.raises(ValueError):
        pd.parse_hex("FED")


def test_observed_e20_notification_is_custom_answer():
    frames, leftover, warnings = pd.parse_frames(pd.parse_hex(E20_NOTIFY))
    assert leftover == b"" and warnings == []
    (f,) = frames
    assert not f.is_command and not f.wants_answer
    assert f.opcode == 0xFF
    assert f.status == 0
    assert f.sn == 0x16
    assert f.payload == b""


def test_pairfree_vector_answer_to_custom():
    # PairFree QcyJieliTest.theEarbudsOwnCommandsAreAnswered: answer to custom sn 9.
    assert pd.build_frame(0xFF, 9, command=False, wants_answer=False) == pd.parse_hex("fedcba00ff00020009ef")


def test_pairfree_vector_adv_battery_read_and_answer():
    # PairFree QcyJieliTest.framesAsJieLisSdkPacksThem.
    assert pd.adv_get(1, 0) == pd.parse_hex("fedcbac0c100050000000001ef")
    raw = pd.build_frame(0xC1, 7, pd.parse_hex("0400bc602b"), command=False, wants_answer=False)
    assert raw == pd.parse_hex("fedcba00c1000700070400bc602bef")
    (f,) = pd.parse_frames(raw)[0]
    assert pd.parse_ltv(f.payload) == [(0, bytes([0xBC, 0x60, 0x2B]))]


def test_frame_split_across_notifications_and_stray_bytes():
    raw = pd.parse_hex("fedcba00c1000700070400bc602bef")
    frames, leftover, _ = pd.parse_frames(b"\x11" + raw[:5])
    assert frames == [] and leftover == raw[:5]
    frames, leftover, _ = pd.parse_frames(leftover + raw[5:])
    assert len(frames) == 1 and leftover == b""


def test_two_frames_in_one_buffer():
    a = pd.parse_hex(E20_NOTIFY)
    b = pd.build_frame(0xFF, 0x17, command=False, wants_answer=False)
    frames, leftover, _ = pd.parse_frames(a + b)
    assert [f.sn for f in frames] == [0x16, 0x17] and leftover == b""


def test_bad_end_byte_is_rejected():
    bad = bytearray(pd.parse_hex(E20_NOTIFY))
    bad[-1] = 0x00
    frames, _, warnings = pd.parse_frames(bytes(bad))
    assert frames == [] and any("EF" in w for w in warnings)


def test_request_item_matches_qcy_custom_layout():
    # QCY item REQUEST (FE 01 <item>) inside RCSP custom, command + answer wanted.
    assert pd.request_item(0x17, 0) == pd.parse_hex("FE DC BA C0 FF 00 04 00 FE 01 17 EF")


def test_custom_answer_with_items_decodes():
    # A hypothetical answer carrying ANC_SETTING adaptive (01 05 00), E20 panel value 010500.
    raw = pd.build_frame(0xFF, 3, pd.parse_hex("17 03 01 05 00"), command=False, wants_answer=False)
    d = pd.decode(raw)
    assert "ANC_SETTING(0x17)=010500" in d["frames"][0]["fields"][-2]["meaning"]


def test_target_info_firmware_decoding():
    raw = pd.build_frame(0x03, 1, pd.ltv_bytes(5, b"\x12\x34"),
                         command=False, wants_answer=False)
    d = pd.decode(raw)
    assert "firmware=1.2.3.4" in d["frames"][0]["fields"][-2]["meaning"]


def test_ltv_matches_pairfree():
    # PairFree QcyJieliTest: RcspFrame.ltv(5, 1234) == 0305 1234
    assert pd.ltv_bytes(5, bytes.fromhex("1234")) == bytes.fromhex("03051234")


def test_e20_vendor_id_is_jieli_old_family():
    info = pd.vendor_chip(0x4779)
    assert info["vendor_id"] == 18297
    assert info["chip_family"] == "JieLi"
    assert info["is_new_jieli"] is False
    assert info["not_tws"] is False


def test_advert_layout_pairfree_vector():
    # PairFree data/qcy/test_vectors.json "advert" (made-up address, N70 vendor id).
    a = pd.parse_advert(pd.parse_hex("5d45000500bc602b000000bbaaccffeedd00221133665544"))
    assert a["vendor_id"] == 23877
    assert a["battery"]["left"]["percent"] == 60 and a["battery"]["left"]["charging"]
    assert a["battery"]["right"]["percent"] == 96
    assert a["battery"]["case"]["percent"] == 43
    assert a["address_a"] == "AA:BB:CC:DD:EE:FF"
    assert a["address_b"] == "11:22:33:44:55:66"


def test_advert_with_company_prefix_and_e20():
    a = pd.parse_advert(bytes([0x1C, 0x52, 0x47, 0x79]))
    assert a["is_e20"] and a["chip_family"] == "JieLi"
    assert a["warnings"]


@pytest.mark.parametrize("hexframe,level", [
    ("FE DC BA C0 FF 00 04 00 FE 01 17 EF", "read_only"),           # request ANC setting
    ("fedcbac0c100050000000001ef", "read_only"),                    # ADV battery read
    ("FE DC BA C0 FF 00 06 00 17 03 01 05 00 EF", "setting_write"), # ANC adaptive write
    ("FE DC BA C0 E7 00 01 00 EF", "forbidden"),                    # reboot
    ("FE DC BA C0 FF 00 03 00 03 00 EF", "forbidden"),              # factory reset item
    ("FE DC BA C0 C5 00 01 00 EF", "forbidden"),                    # system op
    ("FE DC BA C0 0B 00 01 00 EF", "forbidden"),                    # OTA
    ("FE DC BA C0 C0 00 06 00 05 01 41 42 43 EF", "forbidden"),     # rename (ADV 1)
    ("FE DC BA C0 AA 00 01 00 EF", "forbidden"),                    # undocumented opcode
    (E20_NOTIFY, "forbidden"),                                      # answers are not sent
])
def test_safety_gate(hexframe, level):
    assert pd.classify_safety(pd.parse_hex(hexframe))["level"] == level


def test_qcy_a001_packet_fallback():
    d = pd.decode(pd.parse_hex("ff051703010302"))  # OpenQCY N70 transcript
    assert d["protocol"] == "QCY A001 packet"
    assert d["qcy_items"][0]["name"] == "ANC_SETTING"


def test_command_database_templates_match_their_safety_kind():
    import json
    db = json.loads((Path(__file__).resolve().parent.parent / "protocol" / "COMMAND_DATABASE.json").read_text())
    checked = 0
    for c in db["commands"]:
        t = c["frame_template"]
        t = t.replace("SN", "00").replace("VV", "32").replace("SIDE", "01").replace("GEST", "01").replace("ACT", "01")
        t = t.replace("TT G1..G10", "FF " + "00 " * 10)
        if "<" in t:
            continue
        raw = pd.parse_hex(t)
        frames, leftover, _ = pd.parse_frames(raw)
        assert len(frames) == 1 and leftover == b"", c["name"]
        assert pd.classify_safety(raw)["level"] == c["kind"], c["name"]
        checked += 1
    assert checked >= 18


def test_e20_sys_info_auto_update_exp003():
    # Observed on the user's E20, 2026-12-12 23:15 (PKT-0003).
    d = pd.decode(pd.parse_hex("FEDC BA80 0900 052F 0002 0700 EF"))
    (f,) = d["frames"]
    assert f["type"] == "command" and not f["wants_answer"]
    assert f["opcode_name"] == "SYS_INFO_AUTO_UPDATE" and f["sn"] == 0x2F
    assert f["payload"] == "00 02 07 00"
    payload = [x for x in f["fields"] if x["name"] == "payload"][0]
    assert payload["confidence"] == pd.UNKNOWN and "attr7=00" in payload["meaning"]
    assert f["safety"].startswith("n/a")


def test_e20_parametric_eq_answer_u2():
    # Observed on the user's E20, 2026-12-12 23:41 (PKT-0014).
    raw = pd.parse_hex("FEDC BA00 FF00 1500 0922 1109 0000 F401 6400 6400 0198 0864 0064 0001 EF")
    (f,) = pd.parse_frames(raw)[0]
    items, rest = pd.parse_qcy_items(f.payload)
    assert rest == b"" and items[0][0] == 0x22
    eq = pd.parse_parametric_eq(items[0][1])
    assert eq["index"] == 9 and eq["master_db"] == 0 and eq["slots"] == 2
    assert eq["bands"][0] == {"hz": 500, "gain_db": 1.0, "q": 1.0, "type": 1}
    assert eq["bands"][1] == {"hz": 2200, "gain_db": 1.0, "q": 1.0, "type": 1}


HEAVY_BASS_ANSWER = ("FEDC BA00 FF00 4D00 0922 4903 18FC 1400 D4FE 3C00 0237 0058 0232 0002 D700 E0FC 5000 0238 0240 "
                     "FC32 0002 2D06 38FF 6400 02B1 09F4 0182 0002 D011 2C01 6400 0201 18DA FD4A 0102 C422 9001 9600 "
                     "035F 5400 0046 0002 EF")
HEAVY_BASS_PANEL = [(20, -3.0, 0.6, 2), (55, 6.0, 0.5, 2), (215, -8.0, 0.8, 2), (568, -9.6, 0.5, 2), (1581, -2.0, 1.0, 2),
                    (2481, 5.0, 1.3, 2), (4560, 3.0, 1.0, 2), (6145, -5.5, 3.3, 2), (8900, 4.0, 1.5, 3), (21599, 0.0, 0.7, 2)]


def test_heavy_bass_answer_equals_panel_preset_and_builder_roundtrips():
    # Observed 2026-12-12 23:45 after selecting Heavy Bass in the QCY app (PKT-0016); panel: PairFree devices.json id 3.
    (f,) = pd.parse_frames(pd.parse_hex(HEAVY_BASS_ANSWER))[0]
    value = pd.parse_qcy_items(f.payload)[0][0][1]
    eq = pd.parse_parametric_eq(value)
    assert eq["index"] == 3 and eq["master_db"] == -10.0 and eq["slots"] == 10
    assert [(b["hz"], b["gain_db"], b["q"], b["type"]) for b in eq["bands"]] == HEAVY_BASS_PANEL
    assert pd.build_parametric_eq(3, -10.0, HEAVY_BASS_PANEL) == value
    frame = pd.eq_write_frame(0x0A, 3, -10.0, HEAVY_BASS_PANEL)
    assert pd.classify_safety(frame)["level"] == "setting_write"


def test_eq_builder_pads_and_rejects_unsafe():
    v = pd.build_parametric_eq(255, -6, [(100, 3, 0.7, 2)], slots=3)
    assert len(v) == 3 + 3 * 7 and v[-1] == 0xFF
    with pytest.raises(ValueError):
        pd.build_parametric_eq(255, 0, [(100, 20, 0.7, 2)])
