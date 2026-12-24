"""Specialize a short ISV clip into a looping stock П7 listing."""

from .video_codec import HEADER, check, paint, records


def compile_clip(stream):
    frames = list(records(stream))
    _, width, _, fps, _ = HEADER.unpack_from(stream)
    commands = ["СЕЛЕКТ(0,0,0)", "СЕЛЕКТ(3,5,255)", "ПЕЧАТЬ(HEX(0F),,)", "М00"]
    previous = None
    writes = []
    for count, _, frame in frames:
        data = paint(previous, frame, width)
        previous = frame
        writes.append(data)
        # 72-byte HEX strings stay inside the numbered statement limit.
        for j in range(0, len(data), 72):
            commands.append(f"ПЕЧАТЬ(HEX({data[j : j + 72].hex().upper()}),,)")
        # Measured incremental print costs, then empty integer loop iterations.
        ms = 1000 * count / fps - 11.2 * ((len(data) + 71) // 72) - 0.191 * len(data)
        while ms > 18:
            delay = min(240, max(1, round((ms - 14) / 3.52)))
            commands.extend(["1=>И00", f"ЦИКЛ(И00,1,{delay})", "ЦИКЛ*"])
            ms -= 14 + 3.52 * delay
    commands.append("ПЕРЕХ М00")
    check(len(commands) <= 240, "clip has too many statements, reduce --limit")
    return "".join("#" + s + "\n" for s in commands) + "СЧЕТ\n", writes


def export(stream, out):
    from .video import run

    text, writes = compile_clip(stream)
    _, _, _, fps, n = HEADER.unpack_from(stream)
    check(n <= fps * 20, "stock clip exceeds 20 seconds")
    _, events, _ = run(text, round(1000 * n / fps) + len(writes) * 320 + 1000)
    data = bytes(v[2] & 127 for v in events)
    start = data.find(b"\x0f\x01")
    check(
        start >= 0 and data[start + 1 :].startswith(b"".join(writes) + b"\x01"),
        "stock replay failed, reduce --limit or size",
    )
    elapsed = events[start + 1 + sum(map(len, writes))][0] - events[start + 1][0]
    (out / "stock.txt").write_text(text)
    return n * 1e7 / elapsed
