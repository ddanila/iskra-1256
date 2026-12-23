"""Candidate instruction boundaries and control flow, independent of trial scores."""
import csv
import re
from collections import deque, Counter
from pathlib import Path

ROOT = Path('build/candidate')


def advance(pc, count=1):
    return (pc & ~255) | ((pc + count) & 255)


def classify(op, row):
    if op < 32:
        return 'pv', 2
    if op in (0x33, 0x3b):
        return 'return', 1
    if op in (0x31, 0x39):
        return 'page', 1
    if op in (0x30, 0x38, 0x26):
        return 'm2', None
    if 0x2c <= op <= 0x2f:
        return 'jump' if op == 0x2f else 'conditional', 2
    if 0x20 <= op <= 0x25:
        return ('literal' if op < 0x24 else 'direct'), 2
    if op in (0x37, 0x3f):
        return 'rso', 1
    if int(row['p5_d3'], 16) & 0xcc0:
        return 'K', 1
    if int(row['p5_d2'], 16) & 0x8080:
        return 'indirect?', 1
    if 0xf0 <= op <= 0xf7:
        return 'short', 1
    return 'cycle?', 1 + int(row['cycle_n'])


def walk(rom, table, entry, limit=50000):
    # Project sequential execution across unverified data effects. Keep the
    # actual return context. No fallthrough edge for a call without a return.
    queue = deque([(entry, 0, ())])
    seen, starts, operands, arcs = set(), set(), set(), set()
    counts = Counter()
    while queue and len(seen) < limit:
        state = queue.popleft()
        if state in seen:
            continue
        seen.add(state)
        pc, usp, stack = state
        starts.add(pc)
        kind, width = table[pc]
        if width is None:
            counts['unresolved'] += 1
            continue
        if width == 2:
            operands.add(advance(pc))
        arg = rom[advance(pc)]
        after = advance(pc, width)

        def edge(target, label, page=usp, frames=stack, pc=pc):
            arcs.add((pc, label, target))
            queue.append((target, page, frames))

        if kind == 'pv':
            if len(stack) == 16:
                counts['depth_limit'] += 1
                continue
            target = (pc & 0x4000) | (usp << 13) | (rom[pc] << 8) | arg
            edge(target, 'call', usp, stack + (after,))
        elif kind == 'return':
            if stack:
                edge(stack[-1], 'return', (stack[-1] >> 13) & 1, stack[:-1])
            else:
                counts['empty_return'] += 1
        else:
            if kind in ('conditional', 'jump'):
                edge((pc & ~255) | arg, 'taken')
            if kind != 'jump':
                edge(after, 'next', 1 - ((pc >> 13) & 1) if kind == 'page' else usp)
    counts.update(states=len(seen), queued=len(queue), conflicts=len(starts & operands),
                  call_into_operand=sum(label == 'call' and dst in operands for _, label, dst in arcs))
    return starts, operands, arcs, counts


def main():
    rom = (ROOT / 'rom.bin').read_bytes()
    with (ROOT / 'decode.csv').open() as f:
        rows = {int(r['reader_offset'], 16): r for r in csv.DictReader(f)}
    assert len(rows) == len(rom) == 32768
    table = [classify(op, rows[i]) for i, op in enumerate(rom)]
    reached, operands, captured = {}, {}, {}
    with (ROOT / 'trials.csv').open() as f:
        for r in csv.DictReader(f):
            if r['event'] == '1' and r['profile'] != 'synthetic':
                captured.setdefault(int(r['capture'], 16), set()).add(r['profile'])
    with (ROOT / 'arcs.csv').open('w') as f:
        out = csv.writer(f)
        out.writerow(['entry', 'source', 'edge', 'target', 'target_is_operand'])
        for entry in (0, 0x100, 0x4000, 0x4100):
            starts, args, arcs, counts = walk(rom, table, entry)
            print(f'{entry:04x} projected starts={len(starts)}', dict(counts))
            for items, index in ((starts, reached), (args, operands)):
                for pc in items:
                    index.setdefault(pc, set()).add(f'{entry:04x}')
            for pc, label, target in sorted(arcs):
                out.writerow([f'{entry:04x}', f'{pc:04x}', label, f'{target:04x}', int(target in args)])
    # Contiguous candidates using the unambiguous populated ranges of
    # hardware/docs/text-encoding.md. No assumed ASCII colon.
    text = {i for m in re.finditer(rb'[ 0-9=A-Z\x60-\x7e]{6,}', rom)
            for i in range(m.start(), m.end())}
    with (ROOT / 'firmware.csv').open('w') as f:
        out = csv.writer(f)
        out.writerow(['offset', 'op', 'kind', 'size', 'arg', 'projected', 'operand_of_entry',
                      'captured', 'possible_text', 'direct_8a'])
        refs = Counter()
        for pc, (kind, width) in enumerate(table):
            op = rom[pc]
            arg = f'{rom[advance(pc)]:02x}' if width == 2 else ''
            ref = kind == 'direct' and arg == '8a'
            if ref:
                refs[op] += 1
            out.writerow([f'{pc:04x}', f'{op:02x}', kind, width, arg,
                          *(' '.join(sorted(idx.get(pc, ()))) for idx in (reached, operands, captured)),
                          int(pc in text), int(ref)])
    print('8A candidate reads', refs[0x24], 'stores', refs[0x25])


if __name__ == '__main__':
    main()
