"""Check the transcribed slice. Generate one gate module per drawing."""
import csv
from pathlib import Path

PORTS = 'q4 q5 q6 q7 q10 q11 phase0 transfer sign'.split()
OUTPUTS = 'k_n negative select4_n minus_n plus_term'.split()
ARITY = {'and': (2,), 'nand': (2, 3), 'not': (1,), 'term': (2,), 'mux': (2,)}
SOURCES = {'rgm0_n', 'rgm1_n', 'rgm2_n', 'ground', 'absent', 'untraced', 'open'}


def generate(rows, variant):
    nets = set(PORTS)
    pins = {}
    gates = []
    for r in rows:
        if r['variant'] not in ('1', '2', 'both'):
            raise ValueError(r)
        if r['variant'] not in (variant, 'both'):
            continue
        kind, out = r['kind'], r['net']
        args, numbers = r['inputs'].split(), r['pins'].split()
        if len(args) not in ARITY[kind] or len(numbers) != len(args):
            raise ValueError(r)
        if kind == 'mux':
            if set(args) - SOURCES or out or r['out']:
                raise ValueError(r)
        else:
            if set(args) - nets or out in nets or not out or not r['out']:
                raise ValueError(r)
            nets.add(out)
            # D20 term before AOI inversion. Other products assumed inactive.
            gate = 'and' if kind == 'term' else kind
            gates.append(f"{gate} ({out},{','.join(args)});")
            numbers.append(r['out'])
            args.append(out)
        for pin, net in zip(numbers, args):
            key = (r['board'], r['part'], int(pin))
            if key in pins:
                raise ValueError(key)
            pins[key] = net
    if set(OUTPUTS) - nets or any(('P6', f'D{i}', p) not in pins
                                  for i in range(1, 9) for p in (14, 15)):
        raise ValueError('incomplete slice')
    internal = sorted(nets - set(PORTS + OUTPUTS))
    code = [f"module pins{variant}(input {','.join(PORTS)},output {','.join(OUTPUTS)});",
            f"wire {','.join(internal)};", *gates, 'endmodule']
    code.append(f"module mux{variant}(input [2:0] rgm,input [7:0] bias,output [7:0] k,short_addr);")
    for bit in range(8):
        for pin, output in ((15, 'k'), (14, 'short_addr')):
            source = pins['P6', f'D{bit+1}', pin]
            value = {'ground': "1'b0", 'open': "1'b1", 'absent': f'bias[{bit}]',
                     'untraced': f'bias[{bit}]'}.get(source)
            if value is None:
                value = f'~rgm[{source[3]}]'
            code.append(f'assign {output}[{bit}]={value};')
    code.append('endmodule')
    return pins, '\n'.join(code)


if __name__ == '__main__':
    with open('docs/pins.csv') as f:
        rows = list(csv.DictReader(f))
    (a, first), (b, second) = [generate(rows, v) for v in '12']
    Path('build/pins.sv').write_text(first + '\n' + second + '\n')
    with open('build/open_pins.h', 'w') as f:
        for pin in (14, 15):
            mask = sum(1 << bit for bit in range(8)
                       if a['P6', f'D{bit+1}', pin] == b['P6', f'D{bit+1}', pin] == 'open')
            print(f'#define OPEN_{pin} {mask}', file=f)
    for key in sorted(a.keys() | b.keys()):
        if a.get(key) != b.get(key) or a.get(key) in ('absent', 'untraced', 'open'):
            print(*key, a.get(key, '-'), b.get(key, '-'))
