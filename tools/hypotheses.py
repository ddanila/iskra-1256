"""Validate the candidate fixture, retain ties and separate reach from evidence."""
import csv
from collections import Counter, defaultdict
from firmware import ROOT


def main():
    runs = defaultdict(list)
    branches = Counter()
    with (ROOT / 'trials.csv').open() as f:
        for r in csv.DictReader(f):
            key = tuple(r[k] for k in ('profile', 'x1_30', 'pin14', 'read', 'k', 'seed', 'entry', 'fixture'))
            runs[key].append(r)
    scores = []
    for key, rows in runs.items():
        name, level, pins, read, k, _seed, entry, fixture = key
        end = rows[-1]
        assert end['stop'] and end['stop'] != 'unexpected'
        accesses = [(r['access'], r['data']) for r in rows if r['access']]
        if name == 'synthetic':
            v = int(fixture)
            test = v if read == '2' else 0
            target = '02fd' if test & 1 else '02d3' if test & 2 else '02db' if test & 4 else '02dd'
            assert end['stop'] == 'break' and end['ap'] == target
            n = 1 if test & 1 else 2 if test & 2 else 3
            assert accesses == [(op, f'{v:02x}/ff') for op in ['W045L'] + ['R045L'] * n]
            branches[read, target] += 1
            continue
        if name == 'ttl-open-high':
            assert rows == [dict(r, profile=name) for r in runs[('strict', *key[1:])]]
            continue
        if name == 'strict':
            assert end['capture'] == (('0000' if entry == 'power' else '0102') if level == '1'
                                      else ('4000' if entry == 'power' else '4100'))
            assert not accesses
            continue
        if level == '0':
            assert end['capture'] == ('4000' if entry == 'power' else '4100')
            assert not accesses
        else:
            if entry == 'power':
                assert end['capture'] == '0003' and len(accesses) == 1
                expected = '00/00' if read == '2' else 'ff/ff' if k == '2' else '00/ff'
                assert end['rso'] == expected
                assert [r['edge'] for r in rows if r['event'] == '8000'] == ['35']
                assert accesses[0][0] == f'R{((240-int(pins,16))//2+4):03x}L'
            elif read == '1':
                assert end['capture'] == '1e90' and end['edge'] == '460'
                assert [op for op, _ in accesses] == ['W022H', 'W03fH', 'W03fL'] + ['R045L'] * 3
                assert all(data == '00/00' for _, data in accesses[:3])
            else:
                assert end['capture'] == '02cb' and end['stop'] == 'P4_D5_condition'
                assert [op for op, _ in accesses] == ['W022H', 'W03fH', 'W03fL', 'R045L']
        baseline = runs[(*key[:5], 'unknown', entry, fixture)]
        diff = next((r['edge'] for r, b in zip(rows, baseline) if dict(r, seed='unknown') != b), '')
        path = [r['capture'] for r in rows if r['event'] == '1']
        same = path == [r['capture'] for r in baseline if r['event'] == '1']
        assert same and len(rows) == len(baseline)
        scores.append((end['stop'], -len(set(path)), -len(accesses), *key[1:7],
                       end['capture'], end['edge'], end['rso'], diff, int(same)))
    assert len(scores) == 2*16*2*2*13*4 and sum(branches.values()) == 512
    print('Synthetic branches by consumer and target', dict(branches))
    print('Trial stops', Counter((r[0], r[9]) for r in scores))
    with (ROOT / 'hypotheses.csv').open('w') as f:
        out = csv.writer(f)
        out.writerow('stop captures answers x1_30 pin14 read k seed entry capture edge rso first_seed_difference same_path'.split())
        for stop, n, a, *rest in sorted(scores):
            out.writerow([stop, -n, -a, *rest])


if __name__ == '__main__':
    main()
