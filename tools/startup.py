"""Report autonomous C execution and prepare independent HDL comparisons."""
import csv
from collections import defaultdict
from pathlib import Path
import subprocess
import argparse
from rom import local_mirrors

ROOT = Path('build/candidate')


def summarize(rows, mirrors):
    first = None
    captures = []
    for row in rows:
        if row['event'] == 'capture':
            addr = int(row['pc'], 16)
            captures.append(addr)
        elif row['event'] == 'operand':
            addr = int(row['address'], 16)
        else:
            continue
        if first is None and any(m['start'] <= addr < m['end'] for m in mirrors):
            first = addr
    return first, captures


def vectors(rows, image):
    Path('build/startup.hex').write_text(''.join(f'{v:02x}\n' for v in image))
    with Path('build/startup.vec').open('w') as f:
        for row in rows:
            event = row['event']
            if event == 'capture':
                assert row['mask'] == 'ff'
                print(0, row['pc'], row['op'], row['acc'], row['w2'], file=f)
                if int(row['op'], 16) < 32:
                    return
            elif event in ('read', 'write'):
                assert row['known'] == 'ff'
                print(1 if event == 'read' else 2, row['address'], row['data'], file=f)
            elif event == 'timeout':
                print(3, row['address'], 0, file=f)
    raise ValueError('power did not reach a call')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--power', action='store_true', help='run once from cold power without Reset')
    parser.add_argument('--p7', type=Path, help='independent full 16384-byte P7 reader dump')
    args = parser.parse_args()
    image = (ROOT / 'rom.bin').read_bytes()
    path = ROOT / 'startup.csv'
    if args.p7:
        p7 = args.p7.read_bytes()
        if len(p7) != 16384:
            parser.error('expected 16 KiB P7 reader image')
        changes = [i for i, v in enumerate(p7) if v != image[i]]
        print('P7 changes', len(changes), 'outside mirrored range',
              sum(not 0x2000 <= a < 0x2400 for a in changes))
        image = p7 + image[16384:]
    if args.power or args.p7:
        path = Path('build/alternate-startup.csv' if args.p7 else 'build/power.csv')
        with path.open('wb') as f:
            subprocess.run(['build/startup'], input=image, stdout=f, check=True)
    mirrors = local_mirrors(image)
    for m in mirrors:
        print(f"Suspect reader range {m['start']:04x}-{m['end']-1:04x}, A{m['bit']} mirrored")
    runs = defaultdict(list)
    with path.open() as f:
        for r in csv.DictReader(f):
            runs[r['stage'], r['seed']].append(r)
    if args.power or args.p7:
        rows = runs['power', 'unknown']
        first, captures = summarize(rows, mirrors)
        if first is not None:
            print(f'First fetch in a mirrored selection at {first:04x}. Subsequent execution is suspect.')
        end = rows[-1]
        print(f"Experimental power run, {len(captures)} captures, {end['edge']} edges, trace in {path}")
        print(f"Boot incomplete at {end['pc']} {end['op']} ({end['event']})")
        return
    for stage in ('power', 'reset_after_stop', 'immediate_reset'):
        rows = runs[stage, 'unknown']
        first, captures = summarize(rows, mirrors)
        same = sum(summarize(other, mirrors)[1] == captures
                   for (s, _), other in runs.items() if s == stage)
        suspect = 'none' if first is None else f'{first:04x}'
        print(f"{stage} captures={len(captures)} same_path={same}/13 first_suspect={suspect} "
              f"stop={rows[-1]['pc']} {rows[-1]['op']} {rows[-1]['event']}")
    power = runs['power', 'unknown']
    vectors(power, image)
    for (stage, _seed), rows in runs.items():
        if stage == 'power':
            clears = [int(r['address'], 16) for r in rows if r['pc'] == '0003' and
                      r['event'] == 'write' and r['known'] == 'ff' and r['data'] == '00']
            assert clears == list(range(255, 7, -1))
            probes = [int(r['address'], 16) for r in rows if r['pc'] == '000c'
                      and r['event'] in ('write', 'timeout')]
            assert probes == list(range(0xff00, 0, -4096))
            assert any(r['event'] == 'write' and r['address'] == '0050' and
                       r['data'] == '10' and r['known'] == 'ff' for r in rows)
        elif stage == 'reset_after_stop':
            reads = [r for r in rows if r['event'] == 'read' and r['address'] == '008a']
            assert len(reads) >= 3 and all(r['data'] == '00' and r['known'] == 'ff' for r in reads[:3])
    assert len(runs) == 39


if __name__ == '__main__':
    main()
