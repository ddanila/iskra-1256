"""Publish the active C renderer's 96 slots with the earlier DAC approximations."""
from html import escape
from pathlib import Path
import subprocess

from console import screen_text

# Only these visible patterns changed from DAC 1e829a1. The old renderer
# expanded DEL into '<7F>' in the text layer and clipped the following cells.
OLD = {0x2a: '0a4v4a0', 0x31: '4c4444e', 0x3a: '0040040',
       0x24: '4fke5u4', 0x5f: '000000v', 0x60: 'ijjrjji', 0x77: 'hhhllla',
       0x7f: '1248421'}


def atlas():
    cells = bytes(range(32, 128)).ljust(1024)
    raster = subprocess.check_output(['build/bosgi/reference'], input=bytes([64,0,0,0])+cells)
    yield '''<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="1110" viewBox="0 0 1040 1110">
<title>Искра 1256 · БОСГИ-1024 character generator</title>
<rect width="100%" height="100%" fill="#132321"/>
<style>text{font:16px monospace;fill:#d7e7e1}.title{font:bold 26px sans-serif}</style>
<text class="title" x="30" y="46">БОСГИ-1024 · 5 × 7 character generator</text>
<text x="30" y="79">Left · earlier DAC     Right · shared renderer     Gold · changed</text>
<text x="30" y="106">К155РЕ23 / РЕ22 / РЕ21 with a fifth column from РЕ24</text>'''
    for n in range(96):
        code = n + 32
        row, x = divmod(n, 64)
        bits = [raster[(row*12+2+y)*64+x] for y in range(7)]
        old = [int(i,32) for i in OLD[code]] if code in OLD else bits
        label = screen_text(bytes([code])).strip() or '␣'
        yield f'<g transform="translate({30+n%8*124} {130+n//8*73})">'
        yield f'<text y="31">{code:02X}</text><text x="5" y="54">{escape(label)}</text>'
        for offset, rows, color in [(32,old,'#899f99'),(74,bits,'#fac575' if bits!=old else '#a3fbc6')]:
            path = ''.join(f'M{offset+6*i} {8+7*j}h5v6h-5z'
                           for j,b in enumerate(rows) for i in range(5) if b & (16>>i))
            if path:
                yield f'<path fill="{color}" d="{path}"/>'
        yield '</g>'
    yield '''<text x="30" y="1030">Table 19 · 20 and 7F are spaces. Earlier 7F began with a literal &lt;.</text>
<text x="30" y="1057">60 Ю · Лебедев, p. 154. Photo estimates · * 1 6 : (Nzeemin). Other dots approximate.</text>
<text x="30" y="1084">19 ♦ · game placeholder outside the ROM banks. No original ROM dump.</text>
</svg>'''


if __name__ == '__main__':
    out = Path('build/browser')
    out.mkdir(parents=True, exist_ok=True)
    (out/'bosgi.svg').write_text('\n'.join(atlas())+'\n', encoding='utf-8')
