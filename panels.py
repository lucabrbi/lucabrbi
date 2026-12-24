# Draws one animated panel per project, wide and small. Runs render.py first.
import base64, io, re, urllib.request
from pathlib import Path
from render import *

RAW = 'https://raw.githubusercontent.com/lucabrbi/'
BG = '#050505'
get = lambda path: Image.open(io.BytesIO(urllib.request.urlopen(RAW + path).read()))
uri = lambda im, q=80: 'data:image/jpeg;base64,' + base64.b64encode(jpg(im, q)).decode()
loop = lambda name, vals, dur, extra='': f'<animate attributeName="{name}" dur="{dur}s" repeatCount="indefinite" values="{";".join(map(str, vals))}" {extra}/>'
def glow(x, y, r, s=5): return f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="url(#g)">{loop("r", [r, r * 1.3, r], s)}</circle>'

DEFS = '''<defs><radialGradient id="g"><stop stop-color="#fff1e2"/><stop offset=".12" stop-color="#ffc89a" stop-opacity=".95"/><stop offset=".45" stop-color="#f08a4b" stop-opacity=".4"/><stop offset="1" stop-color="#e0672a" stop-opacity="0"/></radialGradient>
<linearGradient id="f"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".16" stop-color="#fff"/><stop offset=".9" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>'''

def panel(name, title, body, specs, art, h, wide, small, sh):
    """art is drawn once; wide and small are transforms that place it."""
    for w, hh, place, file in [(1280, h, wide, name), (640, sh, small, name + '-small')]:
        big = w == 640
        x, y, ts, bs, lh = (36, 78, 50 if len(title) < 23 else 45, 28, 38) if big else (64, 104, 48, 25, 35)
        t = f'<text x="{x}" y="{y}" {SANS} font-size="{ts}" fill="#fff">{title}</text>'
        for i, line in enumerate(body):
            t += f'<text x="{x}" y="{y + 54 + i * lh}" {SANS} font-size="{bs}" fill="#b4b4b4">{line}</text>'
        y0 = hh - 36 - 30 * (len(specs) - 1)
        for i, (a, b) in enumerate(specs):
            t += f'<text x="{x}" y="{y0 + i * 30}" fill="#8f8f8f">{a}</text><text x="{x + 130}" y="{y0 + i * 30}" fill="#e4e4e4">{b}</text>'
        cross = ''.join(f'M{a - 5} {b}h10M{a} {b - 5}v10' for a in range(36, w, 86) for b in range(40, hh, 86))
        Path(file + '.svg').write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {hh}" role="img" aria-label="{title}. {' '.join(body)}">{DEFS}<rect width="{w}" height="{hh}" fill="{BG}"/><g transform="{place}">{art}</g>
<path d="{cross}" stroke="#fff" stroke-opacity=".16"/><path d="M0 .5H{w}" stroke="#fff" stroke-opacity=".3" stroke-dasharray="3 5"/><g {MONO}>{t}</g></svg>''')

# square off the banner so the panels continue from it
s = Path('banner.svg').read_text(); Path('banner.svg').write_text(s.replace('rx="10"', 'rx="0"'))

# robot arm: the film from the repo, as stepped frames so it plays inside an svg
gif = get('robot-arm-collab/main/docs/assets/stills/build.gif')
fr = list(range(0, gif.n_frames, 2)); art = '<mask id="m"><rect width="1280" height="538" fill="url(#f)"/></mask><g mask="url(#m)">'
for k, i in enumerate(fr):
    gif.seek(i); a, b = k / len(fr), (k + 1) / len(fr)
    im = Image.fromarray(np.maximum(np.asarray(gif.convert('RGB')), 5))
    keys = f'0;{b:.4f};1' if k == 0 else f'0;{a:.4f};{b:.4f};1' if k < len(fr) - 1 else f'0;{a:.4f};1'
    vals = [1, 0, 0] if k == 0 else [0, 1, 0, 0] if k < len(fr) - 1 else [0, 1, 1]
    art += f'<image width="1280" height="538" href="{uri(im, 62)}" opacity="{int(k == 0)}">{loop("opacity", vals, 6.1, f"""keyTimes="{keys}" calcMode="discrete" """)}</image>'
panel('robot', 'Robot Arm Simulator', ['An industrial-style arm that runs', 'in your browser. Pick a shape and', 'it plans and stacks the blocks itself.'],
      [('Built with', 'aluinn'), ('Physics', 'Rigid body, 120 Hz')], art + '</g>', 538, 'translate(250 0)', 'translate(-268 226) scale(.98)', 810)
for w, fs, file in [(1280, 25, 'live'), (640, 28, 'live-small')]:
    x = 36 if w == 640 else 64
    Path(file + '.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 88" role="img" aria-label="Drive the robot arm in your browser">{DEFS}<rect width="{w}" height="88" fill="{BG}"/><path d="M0 .5H{w}" stroke="#fff" stroke-opacity=".3" stroke-dasharray="3 5"/>{glow(x + 12, 44, 26, 2)}<text x="{x + 48}" y="53" {SANS} font-size="{fs}" fill="#fff">Drive the arm live in your browser</text></svg>')

# polyphonic polynomials: true roots of a cubic whose coefficients turn like clock hands
S, turns = 160, np.array([0, -4, -3, 0]); amp = np.array([np.exp(1j), 2.2, 2.2, 1])
tr = [np.roots((amp)[::-1])]
for k in range(1, S * 4 + 1):
    q = np.roots((amp * np.exp(2j * np.pi * turns * k / S / 4))[::-1]); o = []
    for v in tr[-1]: i = int(np.argmin(abs(q - v))); o.append(q[i]); q[i] = 1e9
    tr.append(np.array(o))
tr = np.array(tr); perm = [int(np.argmin(abs(tr[0] - v))) for v in tr[-1]]
sc = 190 / abs(tr).max(); PX = lambda z: f'{210 + z.real * sc:.1f}'; PY = lambda z: f'{220 - z.imag * sc:.1f}'
art = '<g fill="none" stroke="#fff">'
for j in range(3): art += f'<path stroke-opacity=".38" d="M{"L".join(PX(z) + " " + PY(z) for z in tr[::3, j])}"/>'
art += f'<circle cx="210" cy="220" r="204" stroke-opacity=".5" stroke-dasharray="4 6"/>'
BX = lambda z: 560 + (z.real * .92 + z.imag * .3) * sc * .52; BY = lambda k: 22 + k / (S * 4) * 396
seg = []
for j in range(3):
    for a in range(0, S * 4, 10):
        ks = range(a, min(a + 13, S * 4 + 1)); dep = tr[a + 5, j].imag
        seg.append((dep, 'M' + 'L'.join(f'{BX(tr[k, j]):.1f} {BY(k):.1f}' for k in ks[::3])))
for dep, d in sorted(seg):
    c = int(np.clip(150 + dep * sc * .6, 60, 255)); art += f'<path d="{d}" stroke="{BG}" stroke-width="13"/><path d="{d}" stroke="rgb({c},{c},{c})" stroke-width="5"/>'
art += '</g>'
for j in range(3):
    way, i = [], j
    for _ in range(6): way += list(tr[:-1:8, i]); i = perm[i]
    way.append(tr[0, i]); dur = 60
    ax, ay = [PX(z) for z in way], [PY(z) for z in way]
    if j == 0: art += f'<circle r="42" cx="{ax[0]}" cy="{ay[0]}" fill="url(#g)">{loop("cx", ax, dur)}{loop("cy", ay, dur)}</circle>'
    art += f'<circle r="7" cx="{ax[0]}" cy="{ay[0]}" fill="#fff">{loop("cx", ax, dur)}{loop("cy", ay, dur)}</circle>'
art += f'<path d="M450 0h220" stroke="#fff" stroke-dasharray="3 5"><animateTransform attributeName="transform" type="translate" dur="10s" repeatCount="indefinite" values="0 22;0 418"/></path>'
print('root order after one turn', perm)
panel('polynomials', 'Polyphonic Polynomials', ['Let every coefficient of a polynomial', 'play a note. Its roots start to dance,', 'their paths form a braid, and some of', 'those braids are chaotic.'],
      [('Written in', 'Python'), ('Theory', 'Ten theorems, with proofs')], art, 440, 'translate(622 14) scale(.94)', 'translate(14 292) scale(.94)', 800)

# bot census: the real map from the repo, on black
im = np.asarray(get('bot-census/main/docs/banner-dark.png').convert('RGB').crop((965, 0, 2560, 1104)).resize((636, 440), Image.LANCZOS), float)
im = ((im - [20, 24, 27]) * 1.12).clip(0) + 5
art = f'<mask id="m"><rect width="636" height="440" fill="url(#f)"/></mask><image width="636" height="440" href="{uri(Image.fromarray(im.clip(0, 255).astype("uint8")), 88)}" mask="url(#m)"/>'
panel('census', 'Bot Census', ['A live map of bots and AI agents on', 'the public web. Every dot is one real', 'action from the last ten minutes.'],
      [('Watches', 'Eight platforms'), ('Runs on', 'Node, nothing to install')], art, 440, 'translate(620 0)', 'translate(0 236)', 740)

# mass gap: a turning lattice with one lit cell
n, F = 4, 24
def spin(p, a):
    x, y, z = np.array(p, float) - (n - 1) / 2; c, s = np.cos(a), np.sin(a)
    x, z = x * c - z * s, x * s + z * c; y, z = y * .93 - z * .36, y * .36 + z * .93
    f = 900 / (z + 10); return 330 + x * f, 220 + y * f
grid = list(np.ndindex(n, n, n)); lines, nodes = [], []
for k in range(F + 1):
    a = .4 + np.pi / 2 * k / F; P2 = {p: spin(p, a) for p in grid}
    nodes.append(''.join(f'M{x:.0f} {y:.0f}h0' for x, y in P2.values())); d = ''
    for p in grid:
        for ax in range(3):
            if p[ax] < n - 1:
                j = tuple(v + (i == ax) for i, v in enumerate(p)); d += 'M%.0f %.0fL%.0f %.0f' % (*P2[p], *P2[j])
    lines.append(d)
art = glow(330, 220, 92) + f'<g fill="none" stroke="#fff" stroke-linecap="round"><path stroke-opacity=".42" d="{lines[0]}">{loop("d", lines, 16)}</path><path stroke-width="8" d="{nodes[0]}">{loop("d", nodes, 16)}</path></g>'
panel('massgap', 'The Mass Gap Experiment', ['Five AI agents attack one of the', 'Millennium Prize Problems. It isn’t a', 'solution. It’s a record of how far they', 'got and what stopped them.'],
      [('Result', 'Lattice only, 0 &lt; β ≤ 0.90'), ('Reviewed', 'Not by a human expert')], art, 440, 'translate(580 0)', 'translate(-10 278)', 800)

# goat horn, with the sound leaving it
hx, hy, ha = [v for v in mouth]
f = film(horn()[0], .02); k = 700 / 1200
art = f'<image width="700" height="350" y="60" href="{uri(f.resize((1050, 525), Image.LANCZOS), 88)}"/>' + glow(hx * k, hy * k + 60, 62, 3)
for i in range(4):
    c1, s1, c2, s2 = [fn(np.radians(ha + v)) for v in (-42, 42) for fn in (np.cos, np.sin)]
    arc = lambda r: f'M{hx * k + r * c1:.1f} {hy * k + 60 + r * s1:.1f}A{r} {r} 0 0 1 {hx * k + r * c2:.1f} {hy * k + 60 + r * s2:.1f}'
    a0, a1 = 70 + i * 60, 130 + i * 60
    art += f'<path fill="none" stroke="#fff" stroke-width="2" stroke-opacity="{.85 - i * .22:.2f}" {"" if i == 0 else """stroke-dasharray="4 6" """}d="{arc(a0)}">{loop("d", [arc(a0), arc(a1)], 2.4)}{loop("stroke-opacity", [round(.85 - i * .22, 2), round(max(0, .63 - i * .22), 2)], 2.4)}</path>'
panel('horns', 'Global Horns', ['A Minecraft server mod. Blow a goat', 'horn and everyone hears it, at any', 'distance and in any dimension.'],
      [('Minecraft', '1.21.11'), ('Loader', 'Fabric, server side only')], art, 440, 'translate(560 0)', 'translate(-20 240)', 740)
for q in ('horn.jpg', 'lattice.jpg'): Path(q).unlink(missing_ok=True)
