"""Compare a normalized hardware trace prefix against original-ROM trials."""
import argparse
import csv
import re
from collections import defaultdict


def compare(observed, trials):
    if not observed:
        raise ValueError('empty capture')
    patterns = dict(capture='[0-7][0-9a-f]{3}', op='[0-9a-f]{2}', access='[RW][0-7][0-9a-f]{2}[LH]')
    for i, row in enumerate(observed, 1):
        if None in row.values() or not any(row.values()) or set(row) != set(patterns) or any(
                value and not re.fullmatch(patterns[key], value) for key, value in row.items()):
            raise ValueError(f'bad capture row {i}')
    for name, events in sorted(trials.items()):
        for i, row in enumerate(observed):
            if i >= len(events):
                yield name, i, 'model stopped'
                break
            if any(value and value != events[i][key] for key, value in row.items()):
                yield name, i, f"mismatch at row {i+1}"
                break
        else:
            yield name, len(observed), 'consistent prefix'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture')
    parser.add_argument('entry', choices=['power', 'immediate_reset', 'reset_after_stop', 'reset_again'])
    args = parser.parse_args()
    traces = defaultdict(list)
    with open('build/candidate/trials.csv') as f:
        for row in csv.DictReader(f):
            if row['entry'] != args.entry or row['seed'] != 'unknown':
                continue
            if row['event'] == '1' or row['access']:
                traces[tuple(row[k] for k in ('profile', 'x1_30', 'pin14', 'read', 'k'))].append(row)
    with open(args.capture) as f:
        results = list(compare(list(csv.DictReader(f)), traces))
    for name, matched, status in sorted(results, key=lambda x: -x[1]):
        print(*name, matched, status)
