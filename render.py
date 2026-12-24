# Draws banner.svg, horn.jpg and lattice.jpg. Needs numpy and pillow.
import base64, io
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
rng = np.random.default_rng(3)

def film(p, k=1.0, grain=.012):
    """Absorption to a bright-on-black x-ray print."""
    a = 1 - np.exp(-k * p)
    im = Image.fromarray((a * 255).clip(0, 255).astype('uint8'))
    b = np.asarray(im.filter(ImageFilter.GaussianBlur(5)), float) / 255
    a = a * .82 + .9 * (a - b)
    a = a + rng.normal(0, grain, a.shape) * (.3 + a)
    a = .02 + .93 * a.clip(0, 1) ** 1.12
    return Image.fromarray((a * 255).clip(0, 255).astype('uint8'))

def jpg(im, q=86):
    f = io.BytesIO(); im.save(f, 'JPEG', quality=q); return f.getvalue()

# A double Gauss lens in mm: radius, distance to next surface, index after, half height
LENS = [(56.20238, 8.75, 1.622, 29.2), (152.2858, .5, 1, 28.1), (37.68262, 12.5, 1.607, 24.3),
        (1e9, 3.8, 1.603, 21.3), (24.2313, 16.369, 1, 14.9), (1e9, 13.748, 1, 10.2),
        (-28.37731, 3.8, 1.603, 13.2), (1e9, 11, 1.62, 16.5), (-37.92546, .5, 1, 18.9),
        (177.41176, 7, 1.62, 21.3), (-79.45951, 61.4875, 1, 21.6)]
Z = np.cumsum([0] + [s[1] for s in LENS])
FILMZ = Z[-1]

def trace(y, u):
    """Snell's law through every surface. Returns the points of one ray."""
    z, n, pts = 0., 1., []
    dz, dy = np.cos(u), np.sin(u)
    for (R, t, n2, h), v in zip(LENS, Z):
        if abs(R) > 1e8:
            s = (v - z) / dz; nz, ny = -1., 0.
        else:
            oz, oy = z - v - R, y
            b = oz * dz + oy * dy; c = oz * oz + oy * oy - R * R
            q = np.sqrt(max(b * b - c, 0)); s = -b - q if R > 0 else -b + q
            nz, ny = (oz + s * dz) / R, (oy + s * dy) / R
            nz, ny = (nz, ny) if nz * dz + ny * dy < 0 else (-nz, -ny)
        z += s * dz; y += s * dy; pts.append((z, y))
        e = n / n2; c1 = -(nz * dz + ny * dy); c2 = np.sqrt(max(1 - e * e * (1 - c1 * c1), 0))
        dz, dy = e * dz + (e * c1 - c2) * nz, e * dy + (e * c1 - c2) * ny; n = n2
    pts.append((FILMZ, y + (FILMZ - z) * dy / dz)); return pts

W, H, AX, X0, MM = 1280, 560, 285, 600, 4.3
SS = 1.5
nx, ny = int(W * SS), int(H * SS)
zz = (np.arange(nx) / SS - X0) / MM
yy = np.abs(np.arange(ny) / SS - AX) / MM
r = np.arange(0, 62, .1)
mu = np.zeros((nx, r.size))
P = np.zeros((ny, nx))

def ring(a, b, r0, r1, d, thread=0):
    lo = r0 + (thread * np.abs((zz / 1.5) % 1 - .5) * 2 if thread else 0 * zz)
    mu[(zz[:, None] >= a) & (zz[:, None] <= b) & (r >= lo[:, None]) & (r <= r1)] += d

def box(a, b, y0, y1, d, rad=.5):
    m = Image.new('L', (nx, ny)); s = MM * SS
    ImageDraw.Draw(m).rounded_rectangle([(a * s + X0 * SS), AX * SS + y0 * s, b * s + X0 * SS, AX * SS + y1 * s], rad * s, fill=255)
    P[:] += np.asarray(m.filter(ImageFilter.GaussianBlur(.8)), float) / 255 * d

def gear(a, b, r0, r1, n, d):
    t = 2 * (np.sqrt((r1 ** 2 - yy ** 2).clip(0)) - np.sqrt((r0 ** 2 - yy ** 2).clip(0)))
    w = .35 + .65 * (np.cos(n * np.arcsin((yy / r1).clip(0, 1))) > 0)
    P[:, (zz >= a) & (zz <= b)] += (t * w * d)[:, None]

# glass
for i in range(len(LENS) - 1):
    if LENS[i][2] == 1: continue
    h = max(LENS[i][3], LENS[i + 1][3]) + .8
    sag = lambda R: np.sign(R) * (abs(R) - np.sqrt((R * R - np.minimum(r, min(abs(R), h)) ** 2).clip(0))) if abs(R) < 1e8 else 0 * r
    mu[(zz[:, None] >= Z[i] + sag(LENS[i][0])) & (zz[:, None] <= Z[i + 1] + sag(LENS[i + 1][0])) & (r <= h)] += .015
# lens body
ring(-9, 72, 41, 43, .035); ring(-9, -6, 33, 43, .04); ring(-6, 2, 38, 41, .02, 1.6)
ring(4, 11, 30, 34, .03); ring(9.6, 24, 25.3, 28, .035); ring(24, 27, 22.5, 34, .03)
ring(12, 40, 34, 38, .02, 2.2); ring(38, 66, 35.5, 37.5, .03)
ring(Z[5] - .5, Z[5] + .5, 10.4, 30, .035); ring(Z[5] - 3, Z[5] + 3, 29, 33, .035)
ring(53, 58, 17.5, 30, .03); ring(58, 70, 22.6, 25, .035); ring(66, 80, 25, 33, .025); ring(70, 73, 33, 43, .035)
ring(78, 90, 27, 29.5, .035); ring(82, 86, 29, 47, .045); ring(88, 91, 29, 50, .035)
gear(13, 23, 43, 47.5, 104, .03); gear(44, 52, 43, 47.5, 104, .03); gear(59, 64, 43, 44.6, 220, .03)
A = 2 * (np.sqrt(((r + .1) ** 2 - yy[:, None] ** 2).clip(0)) - np.sqrt((r ** 2 - yy[:, None] ** 2).clip(0)))
P += A @ mu.T
# camera body
box(90, 175, -56, 53, .10, 4); box(92, 175, -53.5, 50.5, .05, 3); box(92.5, 95, -50, 48, .22)
box(FILMZ, FILMZ + 1.2, -19, 19, 1.3, .1); box(FILMZ + 1.2, FILMZ + 3.4, -23, 23, .5); box(FILMZ - 4, FILMZ - 2.6, -21, 21, .16)
box(148, 149.5, -46, 44, .5, .1)
for i in range(17): box(150, 175, -44 + i * 5.2, -42.4 + i * 5.2, .28, .1)
for y, h, w in [(-42, 9, 3), (-30, 5, 2), (28, 11, 3.4), (40, 3, 2)]: box(148 - w, 148, y, y + h, .6, .2)
for y in (-49, -36, 33, 45):
    box(96, 101, y - 2, y + 2, .5); box(101, 113, y - .9, y + .9, .55, .1)
    for k in range(9): box(101.6 + k * 1.25, 102.1 + k * 1.25, y - 1.4, y + 1.4, .3, .1)
for k in range(12): box(112 + k * 1.9, 113 + k * 1.9, -50, -40, .35, .1)
box(110, 137, 27, 47, .12, 2); box(113, 134, 30, 44, .22, 1.5)
print('focus', trace(1., 0)[-1])

# rays: the field swings from side to side, the iris decides which light gets in
N = 32
want = np.linspace(-9.4, 9.4, 7)
X = lambda z: X0 + z * MM
Y = lambda y: AX - y * MM
frames = []
for k in range(N + 1):
    u = np.radians(9 * np.sin(2 * np.pi * k / N + .7))
    ys = np.linspace(-26, 26, 105)
    st = [trace(y, u)[5][1] for y in ys]
    rays = []
    for w in want:
        y = np.interp(w, st, ys); back = 45 if w == want[3] else 38
        rays.append([(-back, y - back * np.tan(u))] + trace(y, u))
    frames.append(rays)
def anim(name, vals): return f'<animate attributeName="{name}" dur="18s" repeatCount="indefinite" values="{";".join(vals)}"/>'
rays = ''
for j in range(7):
    d = ['M' + 'L'.join(f'{X(z):.1f} {Y(y):.1f}' for z, y in f[j]) for f in frames]
    rays += f'<path d="{d[0]}" stroke-opacity="{.95 if j == 3 else .5}">{anim("d", d)}</path>'
ends = [f'{Y(f[3][-1][1]):.1f}' for f in frames]
src = [f'{Y(f[3][0][1]):.1f}' for f in frames]
efl = 1 / -np.tan(np.arctan2(trace(1., 0)[-1][1] - trace(1., 0)[-2][1], trace(1., 0)[-1][0] - trace(1., 0)[-2][0]))

GLYPH = dict(l='1 1 1 1 1 1 1 1 1', u='00000 00000 00000 10001 10001 10001 10001 10011 01101', c='00000 00000 00000 01110 10001 10000 10000 10001 01110',
             a='00000 00000 00000 01110 00001 01111 10001 10011 01101', b='10000 10000 10000 10110 11001 10001 10001 10001 11110',
             r='0000 0000 0000 1011 1100 1000 1000 1000 1000', i='1 0 0 1 1 1 1 1 1')
dots, cx = '', 0
for ch in 'lucabrbi':
    g = GLYPH[ch].split()
    dots += ''.join(f'M{66 + (cx + i) * 9.2:.1f} {84 + j * 9.2:.1f}h0' for j, row in enumerate(g) for i, v in enumerate(row) if v == '1')
    cx += len(g[0]) + 1.6
plus = ''.join(f'M{x - 5} {y}h10M{x} {y - 5}v10' for x in range(36, W, 86) for y in range(27, H, 86))
MONO = 'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="18"'
SANS = 'font-family="Helvetica Neue,Segoe UI,Arial,sans-serif"'
rows = ''.join(f'<text x="64" y="{y}" fill="#8f8f8f">{a}</text><text x="160" y="{y}" fill="#e4e4e4">{b}</text>'
               for y, a, b in [(330, 'Studies', 'London Film Academy'), (360, 'Builds', 'Robots, maths, mods'), (390, 'Web', 'lucabrbi.com')])
img = base64.b64encode(jpg(film(P))).decode()
sx, ix = X(FILMZ), X(Z[5])
open('banner.svg', 'w').write(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="lucabrbi, filmmaker in London. An x-ray of a cinema lens with light passing through it."><defs><radialGradient id="g"><stop stop-color="#fff1e2"/><stop offset=".12" stop-color="#ffc89a" stop-opacity=".95"/><stop offset=".45" stop-color="#f08a4b" stop-opacity=".4"/><stop offset="1" stop-color="#e0672a" stop-opacity="0"/></radialGradient><clipPath id="c"><rect width="{W}" height="{H}" rx="10"/></clipPath><clipPath id="n"><rect x="0" y="60" width="480" height="120"><animate attributeName="width" dur="1.6s" values="60;480"/></rect></clipPath></defs>
<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="#050505"/><image width="{W}" height="{H}" href="data:image/jpeg;base64,{img}"/>
<path d="{plus}" stroke="#fff" stroke-opacity=".2" fill="none"/><path d="M0 {AX}H{W}M{ix:.0f} 0V{H}" stroke="#fff" stroke-opacity=".32" stroke-dasharray="3 5"/>
<g fill="none" stroke="#fff"><circle cx="{ix:.0f}" cy="{AX}" r="236" stroke-opacity=".5" stroke-dasharray="4 6"/><path d="M{ix + 236 * np.cos(2.3):.1f} {AX + 236 * np.sin(2.3):.1f}A236 236 0 0 1 {ix + 236 * np.cos(2.75):.1f} {AX + 236 * np.sin(2.75):.1f}" stroke-width="2"/></g>
<circle cx="{sx:.0f}" cy="{ends[0]}" r="95" fill="url(#g)">{anim('cy', ends)}</circle>
<g fill="none" stroke="#fff" stroke-width="1.3">{rays}</g>
<circle cx="{X(-45):.0f}" cy="{src[0]}" r="6" fill="#fff">{anim('cy', src)}</circle>
<path d="{dots}" clip-path="url(#n)" stroke="#fff" stroke-width="6.4" stroke-linecap="round"/>
<text x="64" y="232" {SANS} font-size="32" fill="#fff">Filmmaker in London.</text><text x="64" y="270" {SANS} font-size="32" fill="#fff">Also builds software.</text>
<g {MONO}>{rows}<text x="64" y="516" fill="#8f8f8f">Double Gauss lens, {efl:.0f} mm, ray traced</text></g></g></svg>''')

# goat horn: a curved, hollow, tapering tube
def horn():
    w, h = 1200, 600
    t = np.linspace(0, 1, 420); a = 3.0 - 2.75 * t
    R = 300 + 60 * t
    cx, cy = 560 + R * np.cos(a) * 1.15, 130 + R * np.sin(a)
    out = 10 + 105 * t ** 1.7
    gx, gy = np.meshgrid(np.arange(w), np.arange(h)); best = np.zeros((h, w)); inn = best.copy()
    for i in range(420):
        d2 = (gx - cx[i]) ** 2 + (gy - cy[i]) ** 2
        rib = 1 + .035 * np.sin(i * .62)
        best = np.maximum(best, ((out[i] * rib) ** 2 - d2).clip(0))
        inn = np.maximum(inn, ((out[i] * .86 - 3) ** 2 - d2).clip(0))
    tx, ty = cx[-1] - cx[-9], cy[-1] - cy[-9]; L = np.hypot(tx, ty)
    s = ((gx - cx[-1]) * tx + (gy - cy[-1]) * ty) / L; near = (gx - cx[-1]) ** 2 + (gy - cy[-1]) ** 2 < 150 ** 2
    p = best ** .5 - inn ** .5 * .93
    p[near & (s > 0)] = 0
    p[near & (s <= 0) & (s > -11) & (best > 0)] += 24
    return p, (cx[-1], cy[-1], np.degrees(np.arctan2(ty, tx)))
def sheet(im, name, glow=None, waves=None):
    im = im.convert('RGB'); d = ImageDraw.Draw(im, 'RGBA'); w, h = im.size
    if waves:
        x, y, a = waves
        for k in range(5):
            q = 150 + k * 62
            for j in range(-46, 46, 2 if k else 1): d.arc([x - q, y - q, x + q, y + q], a + j, a + j + 1.1, (255, 255, 255, 235 - k * 42), 2)
    for x in range(50, w, 100):
        for y in range(50, h, 100): d.line([x - 6, y, x + 6, y], (255, 255, 255, 55)); d.line([x, y - 6, x, y + 6], (255, 255, 255, 55))
    if glow:
        gx, gy = np.meshgrid(np.arange(w), np.arange(h)); q = np.exp(-((gx - glow[0]) ** 2 + (gy - glow[1]) ** 2) / glow[2] ** 2)[..., None]
        im = Image.fromarray((np.asarray(im, float) + q * [255, 150, 80]).clip(0, 255).astype('uint8'))
    open(name, 'wb').write(jpg(im, 88))
p, mouth = horn()
sheet(film(p, .02), 'horn.jpg', (*mouth[:2], 60), mouth)

# lattice: a block of space cut into a grid, one square lit
w, h, n = 1200, 600, 5
im = Image.new('L', (w * 2, h * 2)); acc = np.zeros((h, w))
def pj(p):
    x, y, z = (np.array(p, float) - (n - 1) / 2); c, s = np.cos(.62), np.sin(.62)
    x, z = x * c - z * s, x * s + z * c; y, z = y * .93 - z * .36, y * .36 + z * .93
    f = 1780 / (z + 11); return 1200 + x * f, 600 + y * f, f
for ax in range(3):
    m = Image.new('L', (w * 2, h * 2)); d = ImageDraw.Draw(m)
    for i in np.ndindex(n, n, n):
        x, y, f = pj(i)
        if i[ax] < n - 1:
            j = list(i); j[ax] += 1; q = pj(j); d.line([x, y, q[0], q[1]], int(min(255, f * .7 - 25)), 3)
        k = f * .055; d.ellipse([x - k, y - k, x + k, y + k], fill=int(min(255, f * 1.1)))
    acc += np.asarray(m.resize((w, h), Image.LANCZOS), float) / 255
c = [np.array(pj(p)[:2]) / 2 for p in [(1, 1, 0), (2, 1, 0), (2, 2, 0), (1, 2, 0)]]
m = Image.new('L', (w, h)); ImageDraw.Draw(m).polygon([tuple(p) for p in c], fill=255)
sheet(film(acc + np.asarray(m, float) / 255 * .35, .8), 'lattice.jpg', (*np.mean(c, 0), 52))
