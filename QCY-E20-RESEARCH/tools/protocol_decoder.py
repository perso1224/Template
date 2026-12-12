"""Offline decoder for the QCY AilyBuds E20 (HT13) control protocol.

Everything here is derived from inspected source code, never from guesses:

* RCSP framing (FE DC BA ... EF): PairFree `RcspFrame.kt` / `RcspParser`
  (android/protocol/.../qcy/RcspFrame.kt, commit 401e377), which documents JieLi's
  `jl_bt_rcsp` BasePacket as QCY app 4.0.7 uses it.
* Opcodes, ADV attributes, QCY item ids: PairFree `data/qcy/commands.json`.
* Advertising layout: PairFree `QcyPacket.kt` (QcyAdvert.parse) and OpenQCY-Desktop
  `Protocol/QcyAdvertisement.cs`, which agree.
* Chip-family rule from the vendor id: PairFree `docs/qcy/PROTOCOL.md` section 1
  (read from QCY app `Devicebind`).

Every decoded field carries a confidence level:
  VERIFIED   - observed on the user's own E20 (nRF Connect)
  SOURCE     - stated by inspected source code, not yet observed on the E20
  HYPOTHESIS - reasonable inference, needs an experiment
  UNKNOWN    - no evidence
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict
from typing import Iterable

VERIFIED = "VERIFIED"
SOURCE = "SOURCE"
HYPOTHESIS = "HYPOTHESIS"
UNKNOWN = "UNKNOWN"

# --------------------------------------------------------------------------- constants

RCSP_HEAD = bytes([0xFE, 0xDC, 0xBA])
RCSP_END = 0xEF
FLAG_COMMAND = 0x80
FLAG_ANSWER_WANTED = 0x40
RCSP_HEADER_LEN = 7          # FE DC BA flags opcode lenHi lenLo
RCSP_MAX_PARAM_LEN = 0x1000  # PairFree's sanity limit

COMPANY_ID_QCY = 0x521C
E20_VENDOR_ID = 0x4779       # 18297, data/qcy/devices.json "QCY AilyBuds E20"

# Opcodes (PairFree data/qcy/commands.json "jieli.opcodes").
OPCODES: dict[int, dict] = {
    0x03: {"name": "GET_TARGET_INFO", "safety": "read"},
    0x07: {"name": "GET_SYS_INFO", "safety": "read"},
    0x08: {"name": "SET_SYS_INFO", "safety": "write"},
    0x09: {"name": "SYS_INFO_AUTO_UPDATE", "safety": "device_push"},
    0x0B: {"name": "OTA_ENTER (per PairFree: first RCSP step of JieLi OTA)", "safety": "never"},
    0x0E: {"name": "FUNCTION", "safety": "never"},
    0xC0: {"name": "ADV_SET", "safety": "write"},
    0xC1: {"name": "ADV_GET", "safety": "read"},
    0xC2: {"name": "ADV_NOTIFY", "safety": "device_push"},
    0xC3: {"name": "ADV_NOTIFY_SETTINGS", "safety": "device_push"},
    0xC4: {"name": "ADV_REQUEST_OPERATION", "safety": "device_push"},
    0xC5: {"name": "ADV_SYSTEM_OPERATION (factory reset among them)", "safety": "never"},
    0xD1: {"name": "SETTINGS_MTU", "safety": "write"},
    0xE7: {"name": "REBOOT", "safety": "never"},
    0xFF: {"name": "CUSTOM (QCY items inside RCSP)", "safety": "depends_on_item"},
}

# JieLi ADV attributes (commands.json "jieli.adv").
ADV_ATTRIBUTES: dict[int, str] = {
    0: "BATTERY", 1: "DEVICE_NAME", 2: "KEY_SETTINGS", 3: "LED", 4: "MIC_CHANNEL",
    5: "WORK_MODE", 6: "PRODUCT", 8: "IN_EAR", 9: "LANGUAGE", 10: "SLEEP_MODE",
    11: "NOISE_MODE", 12: "BALANCE",
}
TARGET_INFO_FIRMWARE = 5
SYS_PUBLIC = 0xFF
SYS_EQ = 4

# QCY items (commands.json "items"); never_send ones flagged.
QCY_ITEMS: dict[int, tuple[str, bool]] = {
    0x01: ("RESET_DEFAULT", True), 0x02: ("CLEAR_PAIR", True), 0x03: ("FACTORY_RESET", True),
    0x04: ("MUSIC_ACTION", False), 0x05: ("LIGHT", False), 0x06: ("IN_EAR", False),
    0x07: ("NOISE_VALUE", False), 0x08: ("VOLUME", False), 0x09: ("GAME_MODE", False),
    0x0A: ("LISTEN", False), 0x0C: ("NOISE_MODE", False), 0x0D: ("TEST_MODE", True),
    0x10: ("SLEEP_MODE", False), 0x11: ("FIT_TEST", False), 0x12: ("LED_MODE", False),
    0x14: ("POWER_MANAGER", False), 0x16: ("BALANCE", False), 0x17: ("ANC_SETTING", False),
    0x18: ("PAIR_NAME", True), 0x19: ("VOICE_LANGUAGE", False), 0x1D: ("TONE_VOLUME", False),
    0x1E: ("TAKE_PHOTO", True), 0x1F: ("STANDBY", True), 0x20: ("MULTI_EQ", False),
    0x22: ("MULTI_EQ_2", False), 0x23: ("LDAC", False), 0x24: ("MULTIPOINT", False),
    0x25: ("RESTART", True), 0x26: ("RESET_KEYS", True), 0x27: ("ADAPTIVE_EQ", False),
    0x28: ("ANC_RESULT", False), 0x29: ("ANC_WEAR", False), 0x2A: ("WIND_DETECTION", False),
    0x2B: ("KEY_FUNCTION", False), 0x2C: ("WEARING", False), 0x2D: ("SPATIAL_AUDIO", False),
    0x2E: ("MUSIC_MODE", False), 0x2F: ("BATTERY", False), 0x30: ("VERSION", False),
    0x32: ("ENV_ADAPTATION", False), 0x34: ("TWS_ENABLE", True), 0x35: ("LED_SWITCH", False),
    0x36: ("LED_EFFECT", False), 0x37: ("PLAY_MODE", False), 0x39: ("FOCUS_MODE", False),
    0x3A: ("MUSIC_STATE", False), 0x3B: ("MUSIC_INFO", False), 0x3D: ("TONE_PLAY", False),
    0x3E: ("SYNC_TIME", True), 0x3F: ("ALARM", True), 0x40: ("ADAPTIVE_VOLUME", False),
    0x43: ("AI", False), 0x44: ("MAX_EQ_COUNT", False), 0x45: ("CUSTOM_EQ_TEST", False),
    0x46: ("MULTI_EQ_LEFT", False), 0x47: ("MULTI_EQ_RIGHT", False),
    0x48: ("IN_EAR_SENSITIVITY", False), 0xFE: ("REQUEST", False),
}

# Chip family from vendor id bits 4-7 (PairFree PROTOCOL.md section 1, QCY Devicebind).
CHIP_BY_NIBBLE = {0x10: "Qualcomm", 0x40: "WUQI", 0x70: "JieLi", 0x90: "ZR",
                  0xA0: "RD", 0xC0: "Realtek", 0xD0: "BES"}


# --------------------------------------------------------------------------- helpers

def parse_hex(text: str) -> bytes:
    """Accepts 'FE DC BA', 'fedcba', '0xFE,0xDC', 'FE:DC:BA', '<fedcba>' and nRF's '0x' prefix."""
    cleaned = re.sub(r"0x", "", text, flags=re.IGNORECASE)
    cleaned = re.sub(r"[^0-9a-fA-F]", "", cleaned)
    if len(cleaned) % 2:
        raise ValueError(f"odd number of hex digits in {text!r}")
    return bytes.fromhex(cleaned)


def to_hex(data: bytes, sep: str = " ") -> str:
    return sep.join(f"{b:02X}" for b in data)


@dataclass
class Field:
    offset: int
    length: int
    name: str
    raw: str
    meaning: str
    confidence: str


@dataclass
class RcspFrame:
    flags: int
    opcode: int
    params: bytes
    raw: bytes
    offset: int = 0

    @property
    def is_command(self) -> bool:
        return bool(self.flags & FLAG_COMMAND)

    @property
    def wants_answer(self) -> bool:
        return bool(self.flags & FLAG_ANSWER_WANTED)

    @property
    def sn(self) -> int | None:
        if self.is_command:
            return self.params[0] if self.params else None
        return self.params[1] if len(self.params) >= 2 else None

    @property
    def status(self) -> int | None:
        if self.is_command:
            return None
        return self.params[0] if self.params else None

    @property
    def payload(self) -> bytes:
        return self.params[1:] if self.is_command else self.params[2:]

    @property
    def opcode_name(self) -> str:
        return OPCODES.get(self.opcode, {}).get("name", f"UNKNOWN_0x{self.opcode:02X}")


# --------------------------------------------------------------------------- RCSP

def build_frame(opcode: int, sn: int, payload: bytes = b"", *, command: bool = True,
                wants_answer: bool = True, status: int = 0) -> bytes:
    """Build an RCSP frame exactly as PairFree's RcspFrame.bytes() does."""
    params = (bytes([sn & 0xFF]) if command else bytes([status & 0xFF, sn & 0xFF])) + payload
    flags = (FLAG_COMMAND if command else 0) | (FLAG_ANSWER_WANTED if wants_answer else 0)
    n = len(params)
    return RCSP_HEAD + bytes([flags, opcode & 0xFF, (n >> 8) & 0xFF, n & 0xFF]) + params + bytes([RCSP_END])


def parse_frames(data: bytes) -> tuple[list[RcspFrame], bytes, list[str]]:
    """Split a byte stream (one or more notifications concatenated) into RCSP frames.

    Returns (frames, leftover_incomplete_bytes, warnings). Mirrors PairFree's RcspParser:
    bytes before FE DC BA are skipped, a frame not ending in EF is rejected.
    """
    frames: list[RcspFrame] = []
    warnings: list[str] = []
    i = 0
    while True:
        start = data.find(RCSP_HEAD, i)
        if start < 0:
            tail = data[i:]
            # keep a possible partial head
            keep = b""
            for k in (2, 1):
                if tail.endswith(RCSP_HEAD[:k]):
                    keep = RCSP_HEAD[:k]
                    break
            if tail and tail != keep:
                warnings.append(f"skipped {len(tail) - len(keep)} byte(s) without an RCSP head")
            return frames, keep, warnings
        if start > i:
            warnings.append(f"skipped {start - i} byte(s) before RCSP head at offset {start}")
        if len(data) - start < RCSP_HEADER_LEN:
            return frames, data[start:], warnings
        flags, opcode = data[start + 3], data[start + 4]
        length = (data[start + 5] << 8) | data[start + 6]
        if length > RCSP_MAX_PARAM_LEN:
            warnings.append(f"implausible length {length} at offset {start}; resyncing")
            i = start + 1
            continue
        total = RCSP_HEADER_LEN + length + 1
        if len(data) - start < total:
            return frames, data[start:], warnings
        if data[start + total - 1] != RCSP_END:
            warnings.append(f"frame at offset {start} does not end with EF; resyncing")
            i = start + 1
            continue
        params = data[start + RCSP_HEADER_LEN:start + RCSP_HEADER_LEN + length]
        frames.append(RcspFrame(flags, opcode, params, data[start:start + total], start))
        i = start + total


def parse_ltv(payload: bytes) -> list[tuple[int, bytes]]:
    """JieLi length-type-value attributes: length counts the type byte."""
    out, at = [], 0
    while at + 2 <= len(payload):
        length = payload[at]
        if length < 1 or at + 1 + length > len(payload):
            break
        out.append((payload[at + 1], payload[at + 2:at + 1 + length]))
        at += 1 + length
    return out


def ltv_bytes(attr_type: int, value: bytes) -> bytes:
    """One JieLi LTV attribute (ParseDataUtil.packLTVPacket): length counts the type byte."""
    return bytes([len(value) + 1, attr_type & 0xFF]) + value


def parse_qcy_items(raw: bytes) -> tuple[list[tuple[int, bytes]], bytes]:
    """QCY items: id, length, value; repeated. Returns (items, trailing_bytes)."""
    out, at = [], 0
    while at + 2 <= len(raw):
        item, n = raw[at], raw[at + 1]
        if at + 2 + n > len(raw):
            break
        out.append((item, raw[at + 2:at + 2 + n]))
        at += 2 + n
    return out, raw[at:]


def parse_parametric_eq(v: bytes, typed: bool = True) -> dict | None:
    """QCY parametric EQ (items 20/22/46/47), as PairFree QcyParametric.parse: index, master gain (s16 LE,
    hundredths of dB), then per band hz (u16 LE), gain (s16 LE, 1/100 dB), Q (u16 LE, 1/100), [type]."""
    size = 7 if typed else 6
    if len(v) < 3 + size or (len(v) - 3) % size:
        return None
    def u16(at): return v[at] | (v[at + 1] << 8)
    def s16(at): x = u16(at); return x - 0x10000 if x >= 0x8000 else x
    bands = []
    for i in range((len(v) - 3) // size):
        at = 3 + i * size
        bands.append({"hz": u16(at), "gain_db": s16(at + 2) / 100, "q": u16(at + 4) / 100,
                      "type": v[at + 6] if typed else None})
    return {"index": v[0], "master_db": s16(1) / 100, "slots": len(bands), "bands": bands}


def build_parametric_eq(index: int, master_db: float, bands: list[tuple[float, float, float, int]],
                        slots: int = 10) -> bytes:
    """Item-22 value, as PairFree QcyParametric.bytes(): bands (hz, gain_db, q, type), padded with empty
    slots (0 Hz, 0, 0, type 255) up to `slots`. Gains are clamped to the range seen in QCY's E20 presets."""
    if len(bands) > slots:
        raise ValueError("more bands than slots")
    def le(v: int) -> bytes: return (v & 0xFFFF).to_bytes(2, "little")
    out = bytes([index & 0xFF]) + le(round(master_db * 100))
    for hz, gain, q, typ in bands:
        if not (20 <= hz <= 22000) or not (-15 <= gain <= 12) or not (0.1 <= q <= 10):
            raise ValueError(f"band out of the safe range: {hz} Hz {gain} dB Q{q}")
        out += le(int(hz)) + le(round(gain * 100)) + le(round(q * 100)) + bytes([typ & 0xFF])
    for _ in range(slots - len(bands)):
        out += bytes(6) + b"\xff"
    return out


def eq_write_frame(sn: int, index: int, master_db: float, bands, slots: int = 10) -> bytes:
    value = build_parametric_eq(index, master_db, bands, slots)
    return build_frame(0xFF, sn, bytes([0x22, len(value)]) + value)


def item_name(item: int) -> str:
    return QCY_ITEMS.get(item, (f"UNKNOWN_ITEM_0x{item:02X}", False))[0]


def annotate_frame(frame: RcspFrame) -> list[Field]:
    """Byte-by-byte annotation. Framing fields are SOURCE confidence (PairFree RcspFrame.kt)."""
    r = frame.raw
    f: list[Field] = [
        Field(0, 3, "head", to_hex(r[0:3]), "RCSP frame start FE DC BA", SOURCE),
        Field(3, 1, "flags", to_hex(r[3:4]),
              f"bit7 command={frame.is_command}, bit6 answer_wanted={frame.wants_answer}"
              + ("; this is an ANSWER (response) frame" if not frame.is_command else "; this is a COMMAND frame"),
              SOURCE),
        Field(4, 1, "opcode", to_hex(r[4:5]), frame.opcode_name,
              SOURCE if frame.opcode in OPCODES else UNKNOWN),
        Field(5, 2, "param_length", to_hex(r[5:7]), f"{len(frame.params)} parameter byte(s), big-endian", SOURCE),
    ]
    at = 7
    if frame.is_command:
        if frame.params:
            f.append(Field(at, 1, "sn", to_hex(r[at:at + 1]), f"sequence number {frame.sn} (0x{frame.sn:02X})", SOURCE))
            at += 1
    else:
        if len(frame.params) >= 1:
            st = frame.status
            f.append(Field(at, 1, "status", to_hex(r[at:at + 1]),
                           "success" if st == 0 else f"non-zero status {st} (meaning not documented in sources)",
                           SOURCE if st == 0 else UNKNOWN))
            at += 1
        if len(frame.params) >= 2:
            f.append(Field(at, 1, "sn", to_hex(r[at:at + 1]),
                           f"sequence number {frame.sn} (0x{frame.sn:02X}) of the command being answered", SOURCE))
            at += 1
    if frame.payload:
        conf = SOURCE if frame.opcode in (0xFF, 0xC1, 0x03, 0x07, 0x09) else UNKNOWN
        if frame.opcode in (0x07, 0x08, 0x09) and frame.payload[0] != SYS_PUBLIC:
            conf = UNKNOWN  # sources document only function FF (public) attribute 4 (EQ)
        f.append(Field(at, len(frame.payload), "payload", to_hex(frame.payload), describe_payload(frame), conf))
    else:
        f.append(Field(at, 0, "payload", "", "empty payload", SOURCE))
    f.append(Field(len(r) - 1, 1, "end", to_hex(r[-1:]), "RCSP frame end EF", SOURCE))
    return f


def describe_payload(frame: RcspFrame) -> str:
    p = frame.payload
    if frame.opcode == 0xFF:
        items, rest = parse_qcy_items(p)
        parts = []
        for i, v in items:
            text = f"{item_name(i)}(0x{i:02X})={to_hex(v, '')}"
            if i in (0x20, 0x22, 0x46, 0x47):
                eq = parse_parametric_eq(v, typed=i != 0x20)
                if eq:
                    text += (f" [EQ index {eq['index']}, master {eq['master_db']:+.2f} dB, "
                             + "; ".join(f"{b['hz']} Hz {b['gain_db']:+.2f} dB Q{b['q']:.2f} type {b['type']}" for b in eq["bands"]) + "]")
            parts.append(text)
        if rest:
            parts.append(f"trailing {to_hex(rest, '')}")
        return "QCY items: " + ", ".join(parts) if parts else "QCY custom payload (unparsed)"
    if frame.opcode in (0xC1, 0xC0) and not frame.is_command or frame.opcode == 0xC0:
        attrs = parse_ltv(p)
        return "ADV attributes: " + ", ".join(
            f"{ADV_ATTRIBUTES.get(t, f'attr{t}')}={to_hex(v, '')}" for t, v in attrs)
    if frame.opcode == 0xC1 and frame.is_command and len(p) == 4:
        mask = int.from_bytes(p, "big")
        names = [ADV_ATTRIBUTES.get(b, f"attr{b}") for b in range(32) if mask >> b & 1]
        return f"ADV read mask 0x{mask:08X}: {', '.join(names)}"
    if frame.opcode == 0x03:
        if frame.is_command and len(p) >= 4:
            mask = int.from_bytes(p[:4], "big")
            return f"target-info mask 0x{mask:08X}, platform {p[4] if len(p) > 4 else '?'}"
        attrs = parse_ltv(p)
        out = []
        for t, v in attrs:
            if t == TARGET_INFO_FIRMWARE and len(v) >= 2:
                code = (v[0] << 8) | v[1]
                out.append(f"firmware={code >> 12 & 15}.{code >> 8 & 15}.{code >> 4 & 15}.{code & 15}")
            else:
                out.append(f"attr{t}={to_hex(v, '')}")
        return "target info: " + ", ".join(out)
    if frame.opcode in (0x07, 0x08, 0x09) and p:
        func = p[0]
        attrs = parse_ltv(p[1:]) if not (frame.opcode == 0x07 and frame.is_command) else []
        if frame.opcode == 0x07 and frame.is_command:
            return f"sys-info read: function 0x{func:02X}, mask {to_hex(p[1:5], '')}"
        note = "" if func == SYS_PUBLIC else " (function not documented in inspected sources; LTV structure only)"
        return f"sys-info function 0x{func:02X}{note}: " + ", ".join(
            f"{'EQ' if t == SYS_EQ else f'attr{t}'}={to_hex(v, '')}" for t, v in attrs)
    return "payload meaning not documented"


# --------------------------------------------------------------------------- advert

def vendor_chip(vendor_id: int) -> dict:
    nib = vendor_id & 0xF0
    return {
        "vendor_id": vendor_id,
        "vendor_id_hex": f"0x{vendor_id:04X}",
        "chip_family": "JieLi" if vendor_id == 512 else CHIP_BY_NIBBLE.get(nib, "unknown"),
        "is_new_jieli": (vendor_id & 0x8070) == 0x8070,
        "not_tws": (vendor_id & 0xF00) == 0x100,
        "confidence": SOURCE,
        "note": "rule from QCY app Devicebind as documented by PairFree; the family is not the exact SoC part number",
    }


def parse_advert(manufacturer_data: bytes, *, includes_company_id: bool | None = None) -> dict:
    """Parse QCY manufacturer data. Accepts data with or without the leading 1C 52 company id.

    Layout (PairFree QcyAdvert / OpenQCY QcyAdvertisement): bytes 0-1 vendor id (big-endian),
    3 colour, 5/6/7 battery L/R/case (bit7 charging), 11-16 and 18-23 addresses.
    """
    d = manufacturer_data
    if includes_company_id is None:
        includes_company_id = len(d) >= 2 and d[0] == 0x1C and d[1] == 0x52
    if includes_company_id:
        d = d[2:]
    out: dict = {"length": len(d), "raw": to_hex(d), "warnings": []}
    if len(d) < 2:
        out["warnings"].append("too short for a vendor id")
        return out
    out.update(vendor_chip((d[0] << 8) | d[1]))
    out["is_e20"] = out["vendor_id"] == E20_VENDOR_ID

    def batt(b: int) -> dict:
        pct = b & 0x7F
        return {"raw": f"{b:02X}", "percent": pct if 1 <= pct <= 100 else None, "charging": bool(b & 0x80)}

    if len(d) >= 8:
        out["colour"] = (d[3] & 0x0E) >> 1
        out["battery"] = {"left": batt(d[5]), "right": batt(d[6]), "case": batt(d[7])}
    if len(d) >= 17:
        out["address_a"] = ":".join(f"{d[i]:02X}" for i in (12, 11, 13, 16, 15, 14))
    if len(d) >= 24:
        b = ":".join(f"{d[i]:02X}" for i in (19, 18, 20, 23, 22, 21))
        out["address_b"] = b if b != "00:00:00:00:00:00" else out.get("address_a")
    if len(d) < 20:
        out["warnings"].append("QCY app requires at least 20 bytes (Devicebind.refreshInfoFromAVData)")
    return out


# --------------------------------------------------------------------------- high level

def decode(data: bytes) -> dict:
    """Decode a notification or command; never raises on malformed input."""
    frames, leftover, warnings = parse_frames(data)
    result = {
        "raw": to_hex(data),
        "length": len(data),
        "protocol": "JieLi RCSP" if frames else ("QCY A001 packet" if data[:1] == b"\xFF" else "unknown"),
        "frames": [],
        "leftover": to_hex(leftover),
        "warnings": warnings,
    }
    for fr in frames:
        result["frames"].append({
            "offset": fr.offset,
            "type": "command" if fr.is_command else "answer",
            "wants_answer": fr.wants_answer,
            "opcode": f"0x{fr.opcode:02X}",
            "opcode_name": fr.opcode_name,
            "sn": fr.sn,
            "status": fr.status,
            "payload": to_hex(fr.payload),
            "fields": [asdict(x) for x in annotate_frame(fr)],
            "safety": ("n/a (answer)" if not fr.is_command
                       else "n/a (earbuds-initiated opcode)" if OPCODES.get(fr.opcode, {}).get("safety") == "device_push"
                       else classify_safety(fr.raw)["level"]),
        })
    if not frames and data[:1] == b"\xFF" and len(data) >= 2:
        items, rest = parse_qcy_items(data[2:])
        result["qcy_items"] = [{"item": f"0x{i:02X}", "name": item_name(i), "value": to_hex(v)} for i, v in items]
    return result


# --------------------------------------------------------------------------- safety gate

# The only frames this toolkit will ever generate for sending without a separate
# approval step: pure reads that QCY's own app / PairFree send on every connection.
READ_ONLY_CUSTOM_ITEMS = {0xFE}


def classify_safety(frame_bytes: bytes) -> dict:
    """Classify a frame the user might send. Levels:

    read_only        - a read that QCY's app itself sends (still needs user approval, never automatic)
    setting_write    - writes a documented user setting; needs explicit approval + recorded original value
    forbidden        - reboot/reset/OTA/rename/system ops/unknown: never send
    """
    frames, leftover, _ = parse_frames(frame_bytes)
    if len(frames) != 1 or leftover or frames[0].raw != frame_bytes:
        return {"level": "forbidden", "reason": "not exactly one well-formed RCSP frame"}
    f = frames[0]
    if not f.is_command:
        return {"level": "forbidden", "reason": "answer frames are only sent in reply to the earbuds' own commands"}
    meta = OPCODES.get(f.opcode)
    if meta is None:
        return {"level": "forbidden", "reason": f"undocumented opcode 0x{f.opcode:02X}"}
    if meta["safety"] == "never":
        return {"level": "forbidden", "reason": f"{meta['name']} is on the never-send list"}
    if f.opcode == 0x03:
        return {"level": "read_only", "reason": "target info read (JieLi SDK sends it every connection)"}
    if f.opcode == 0xC1:
        return {"level": "read_only", "reason": "ADV attribute read"}
    if f.opcode == 0x07:
        p = f.payload
        if len(p) == 5 and p[0] == SYS_PUBLIC and p[1:] == bytes([0, 0, 0, 1 << SYS_EQ]):
            return {"level": "read_only", "reason": "EQ system-info read, as QCY app getEQInfo"}
        return {"level": "forbidden", "reason": "only the EQ system-info read is documented"}
    if f.opcode == 0xFF:
        items, rest = parse_qcy_items(f.payload)
        if rest or not items:
            return {"level": "forbidden", "reason": "malformed QCY item payload"}
        for i, _v in items:
            if i not in QCY_ITEMS or QCY_ITEMS[i][1]:
                return {"level": "forbidden", "reason": f"item 0x{i:02X} ({item_name(i)}) is undocumented or never-send"}
        if all(i in READ_ONLY_CUSTOM_ITEMS for i, _ in items):
            return {"level": "read_only", "reason": "QCY REQUEST item (asks the earbuds to report a setting)"}
        return {"level": "setting_write", "reason": "documented QCY setting write"}
    if f.opcode == 0xC0:
        attrs = parse_ltv(f.payload)
        allowed = {2, 5, 8, 10, 11, 12}
        if attrs and all(t in allowed for t, _ in attrs):
            return {"level": "setting_write", "reason": "documented ADV setting write"}
        return {"level": "forbidden", "reason": "ADV attribute not on PairFree's writable list (e.g. rename)"}
    if f.opcode == 0x08:
        p = f.payload
        if p and p[0] == SYS_PUBLIC and [t for t, _ in parse_ltv(p[1:])] == [SYS_EQ]:
            return {"level": "setting_write", "reason": "EQ system-info write"}
        return {"level": "forbidden", "reason": "only the EQ system-info write is documented"}
    return {"level": "forbidden", "reason": "not on the documented allow-list"}


def request_item(item: int, sn: int) -> bytes:
    """A QCY REQUEST (FE) for one item, wrapped in RCSP custom command (JLDeviceImpl.getCustomCMDInfo)."""
    return build_frame(0xFF, sn, bytes([0xFE, 0x01, item & 0xFF]))


def adv_get(mask: int, sn: int) -> bytes:
    return build_frame(0xC1, sn, mask.to_bytes(4, "big"))


def target_info(mask: int, sn: int, platform: int = 0) -> bytes:
    return build_frame(0x03, sn, mask.to_bytes(4, "big") + bytes([platform]))


def iter_hex_lines(lines: Iterable[str]) -> Iterable[bytes]:
    for line in lines:
        line = line.split("#", 1)[0].strip()
        if line:
            yield parse_hex(line)
