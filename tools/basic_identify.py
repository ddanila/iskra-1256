"""Read-only comparison of recovered period records with PC cassette BASIC."""

import binascii
import hashlib
import json
from pathlib import Path

BUILD = Path(__file__).resolve().parents[1] / "build"
SIDE = "iskra1256_side2"
# Common Microsoft BASIC tokens. Preserve dialect-specific extensions.
TOKENS = dict(
    enumerate(
        [
            "END",
            "FOR",
            "NEXT",
            "DATA",
            "INPUT",
            "DIM",
            "READ",
            "LET",
            "GOTO",
            "RUN",
            "IF",
            "RESTORE",
            "GOSUB",
            "RETURN",
            "REM",
            "STOP",
            "PRINT",
            "CLEAR",
            "LIST",
            "NEW",
            "ON",
            "WAIT",
            "DEF",
            "POKE",
            "CONT",
        ],
        0x81,
    )
)
TOKENS.update(
    {
        0xA0: "WIDTH",
        0xBF: "COLOR",
        0xC0: "CLS",
        0xC8: "SCREEN",
        0xC9: "KEY",
        0xCA: "LOCATE",
        0xCC: "TO",
        0xCD: "THEN",
        0xCF: "STEP",
        0xDD: "OFF",
        0xE6: ">",
        0xE7: "=",
        0xE8: "<",
        0xE9: "+",
        0xEA: "-",
        0xEB: "*",
        0xEC: "/",
        0xED: "^",
        0xEE: "AND",
        0xEF: "OR",
    }
)
WIDTHS = {11: 2, 12: 2, 13: 2, 14: 2, 15: 1, 28: 2, 29: 4, 31: 8}


def listing(raw):
    i = 0
    quoted = comment = data = False
    while i < len(raw):
        b = raw[i]
        i += 1
        if b == 34 and not comment:
            quoted = not quoted
        if b == 58 and not quoted:
            data = False
        if quoted or comment or data or 32 <= b < 127:
            if 32 <= b < 127:
                yield chr(b)
            elif b == 217 and comment and i >= 2 and raw[i - 2] == 143:
                yield "'"
            elif 176 <= b <= 239:
                yield bytes([b]).decode("iso8859-5")
            else:
                yield f"<{b:02X}>"
        elif b in WIDTHS:
            value = raw[i : i + WIDTHS[b]]
            if len(value) != WIDTHS[b]:
                raise ValueError("short numeric operand")
            i += len(value)
            if b in (14, 15, 28):
                yield str(int.from_bytes(value, "little", signed=b == 28))
            else:
                yield f"<{b:02X}:{value.hex()}>"
        elif 17 <= b <= 27:
            yield str(b - 17)
        elif b in (253, 254, 255) and i < len(raw):
            yield f"<{b:02X}{raw[i]:02X}>"
            i += 1
        else:
            comment = b in (0x8F, 0xD9)
            data = b == 0x84
            yield TOKENS.get(b, f"<{b:02X}>")


def unpack(raw):
    blocks, remainder = divmod(len(raw), 258)
    payload = bytearray()
    for i in range(blocks):
        block = raw[258 * i : 258 * i + 258]
        if binascii.crc_hqx(block[:256], 65535) ^ 65535 != int.from_bytes(
            block[256:], "big"
        ):
            raise ValueError(f"bad CRC at block {i}")
        payload.extend(block[:256])
    tail = raw[258 * blocks :]
    if tail == b"\xff" * 3:
        return bytes(payload), blocks, False
    if remainder > 256:
        raise ValueError("partial trailer")
    return bytes(payload) + tail, blocks, True


def decode(header, record):
    h, count, partial = unpack(header)
    if count != 1 or partial or h[0] != 165 or h[9] != 128:
        raise ValueError("unexpected header")
    name = h[1:9].decode("ascii").rstrip()
    size, segment, base = (int.from_bytes(h[i : i + 2], "little") for i in (10, 12, 14))
    body, blocks, partial = unpack(record)
    if (len(body) < size) != partial or (not partial and len(body) - size >= 256):
        raise ValueError("length or framing mismatch")
    body = body[:size]
    lines = []
    pos = 0
    while pos + 2 <= len(body):
        link = int.from_bytes(body[pos : pos + 2], "little")
        if link == 0:
            break
        end = link - base
        if end > len(body) and partial:
            break
        if not pos + 4 < end <= len(body) or body[end - 1]:
            raise ValueError(f"{name} broken link at {pos}")
        number = int.from_bytes(body[pos + 2 : pos + 4], "little")
        if lines and number <= lines[-1]["number"]:
            raise ValueError(f"{name} unordered lines")
        raw = body[pos + 4 : end - 1]
        lines.append(
            {
                "offset": pos,
                "number": number,
                "raw": raw.hex(),
                "text": "".join(listing(raw)),
            }
        )
        pos = end
    if not partial and (size - pos != 3 or body[pos : pos + 2] != bytes(2)):
        raise ValueError("missing terminal link")
    return {
        "name": name,
        "address": f"{segment:04X}:{base:04X}",
        "size": size,
        "recovered": len(body),
        "crcBlocks": blocks + 1,
        "partial": partial,
        "lines": lines,
        "remainder": body[pos:].hex(),
        "sha256": hashlib.sha256(body).hexdigest(),
    }


def identify():
    folder = BUILD / "cassette-recovery"
    if not (folder / "periods.json").exists():
        raise SystemExit("Run make cassette-fetch cassette-analyze first")
    rows = json.loads((folder / "periods.json").read_text())[SIDE]
    results = []
    if len(rows) != 20:
        raise ValueError("unexpected period inventory")
    for i in range(0, len(rows), 2):
        result = decode(
            *[(folder / SIDE / f"period-{j:02}.bin").read_bytes() for j in (i, i + 1)]
        )
        meta = rows[i + 1]
        name = result["name"]
        if (
            name != meta["name"]
            or result["partial"] != meta["truncated"]
            or result["address"] != "0060:081E"
            or result["sha256"]
            != hashlib.sha256(
                (folder / SIDE / (name + ".bin")).read_bytes()
            ).hexdigest()
        ):
            raise ValueError(f"Review record {i}")
        result["repair"] = bool(meta["repair"])
        result["verdict"] = "PC cassette BASIC compatible · recording machine unknown"
        results.append(result)
    return results


if __name__ == "__main__":
    results = identify()
    out = BUILD / "literature"
    out.mkdir(exist_ok=True)
    (out / "basic.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n"
    )
    for row in results:
        print(
            row["name"],
            len(row["lines"]),
            row["crcBlocks"],
            row["lines"][0]["text"][:75],
        )
