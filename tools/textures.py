"""Kachelbare Materialtexturen für Kaysersberg (prozedural, numpy/OpenCV).
Ausgabe: assets/tex/alb.jpg (Farbe, sRGB) und nr.jpg (R,G = Normale xy, B = Rauheit), Ebenen untereinander,
dazu *_512.jpg für schwächere Geräte. Reihenfolge = LAYERS (im Spiel gleich)."""
import numpy as np, cv2, os, sys
from scipy.spatial import cKDTree
N = 1024
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'tex')
LAYERS = ['plaster', 'timber', 'stone', 'roof', 'snow', 'glass', 'wood', 'masonry', 'ashlar', 'street', 'cobble', 'ground', 'slate']
rng = np.random.default_rng(7)
yy, xx = np.mgrid[0:N, 0:N] / N  # v (Zeile), u (Spalte) in [0,1)

def fnoise(beta=2.0, seed=0, lo=1, hi=None, aniso=(1, 1)):
    r = np.random.default_rng(seed); w = r.standard_normal((N, N))
    f = np.fft.fft2(w); fy = np.fft.fftfreq(N)[:, None] * N * aniso[0]; fx = np.fft.fftfreq(N)[None, :] * N * aniso[1]
    k = np.sqrt(fx ** 2 + fy ** 2); k[0, 0] = 1
    a = 1 / k ** (beta / 2 * 2) ** .5 if False else k ** (-beta / 2)
    a[k < lo] = 0
    if hi: a[k > hi] = 0
    a[0, 0] = 0
    n = np.real(np.fft.ifft2(f * a)); n -= n.mean(); n /= (n.std() + 1e-9); return n
def norm01(a): a = a - a.min(); return a / (a.max() + 1e-9)
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def voronoi(npts, seed, jitter=1.0, grid=None):
    r = np.random.default_rng(seed)
    if grid:
        gy, gx = grid; P = []
        for i in range(gy):
            for j in range(gx): P.append(((j + .5 + (r.random() - .5) * jitter) / gx, (i + .5 + (r.random() - .5) * jitter) / gy))
        P = np.array(P) % 1
    else: P = r.random((npts, 2))
    t = cKDTree(P, boxsize=1.0); q = np.stack([xx.ravel(), yy.ravel()], 1)
    d, i = t.query(q, k=2); F1 = d[:, 0].reshape(N, N); F2 = d[:, 1].reshape(N, N); ID = i[:, 0].reshape(N, N)
    return F1, F2, ID, len(P)
def normals(h, strength, rough):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    nz = 1 / np.sqrt(dx * dx + dy * dy + 1); nx = -dx * nz; ny = -dy * nz
    rough = np.broadcast_to(np.asarray(rough, float), h.shape)
    return np.stack([nx * .5 + .5, ny * .5 + .5, np.clip(rough, 0, 1)], -1)
def cols(base, var, field):
    base = np.array(base)[None, None, :]; return base * (1 + var * field[..., None])

def plaster():
    lo = fnoise(2.6, 1, lo=2); mid = fnoise(1.8, 2, lo=6); fine = fnoise(.6, 3, lo=60)
    trow = fnoise(2.0, 4, lo=4, aniso=(3, .6))
    h = .5 * lo + .25 * trow + .35 * mid + .12 * fine
    # Risse
    crack = np.zeros((N, N), np.float32); r = np.random.default_rng(11)
    for _ in range(4):
        p = r.random(2) * N; a = r.random() * 6.3
        for s in range(int(r.integers(60, 220))):
            a += r.normal(0, .35); p = p + 2 * np.array([np.cos(a), np.sin(a)])
            cv2.circle(crack, (int(p[0]) % N, int(p[1]) % N), 1, 1.0, -1)
    crack = cv2.GaussianBlur(crack, (0, 0), .8)
    dirt = sstep(.4, 2.2, fnoise(2.2, 5, lo=2)) * .5 + sstep(1.2, 2.6, fnoise(1.4, 6, lo=8)) * .3
    alb = np.ones((N, N, 3)) * np.array([.86, .84, .8]); alb *= (1 + .035 * mid[..., None] + .02 * fine[..., None])
    alb *= (1 - .22 * dirt[..., None] * np.array([1, 1.05, 1.15])); alb *= (1 - .16 * crack[..., None])
    h = h - 1.2 * crack
    return alb, normals(h, 2.2, .92 - .05 * dirt)

def timber():
    g = fnoise(1.2, 21, lo=2, aniso=(.08, 1.0)); g2 = fnoise(.8, 22, lo=30, aniso=(.05, 1.0))
    rings = np.sin(g * 6 + g2 * 1.5) * .5 + .5
    cr = sstep(2.4, 3.2, np.abs(fnoise(1.0, 23, lo=8, aniso=(.03, 1.0))))
    blot = fnoise(2.2, 24, lo=2)
    alb = np.ones((N, N, 3)) * np.array([.25, .165, .105]); alb *= (1 + .18 * (rings[..., None] - .5) + .1 * blot[..., None])
    alb = alb * (1 - .6 * cr[..., None]); grey = sstep(.8, 2.0, fnoise(2, 25, lo=3))[..., None]
    alb = alb * (1 - .25 * grey) + .25 * grey * np.array([.3, .28, .26])
    h = .4 * rings + .25 * g2 - 1.6 * cr
    return alb, normals(h, 3.0, .78 + .1 * grey[..., 0])

def stone():
    g = fnoise(.9, 31, lo=40); lay = fnoise(2.0, 32, lo=2, aniso=(1, .4)); lo = fnoise(2.4, 33, lo=2)
    alb = np.ones((N, N, 3)) * np.array([.56, .42, .37]); alb *= (1 + .1 * g[..., None] + .04 * lay[..., None] + .1 * lo[..., None])
    wz = sstep(.6, 2.0, fnoise(1.8, 34, lo=4))[..., None]; alb = alb * (1 - .35 * wz) + .35 * wz * np.array([.36, .33, .32])
    pits = sstep(2.3, 3.2, fnoise(.4, 35, lo=80))
    alb *= (1 - .35 * pits[..., None])
    h = .5 * g + .4 * lay + .6 * lo - 1.2 * pits
    return alb, normals(h, 2.6, .86 - .04 * g)

def roof():
    cols_n, rows_n = 16, 20  # 3 m Kachel: 18,75 cm breit, 15 cm sichtbar
    u = xx * cols_n; v = yy * rows_n; row = np.floor(v).astype(int); fv = 1 - (v - row)
    uu = u + (row % 2) * .5; col = np.floor(uu).astype(int); fu = uu - col
    tid = (row * 131 + col * 17) % 9973
    r = np.random.default_rng(41); rnd = r.random(10000); rnd2 = r.random(10000)
    # gerundete Unterkante (Biberschwanz): Ziegel reicht in die nächste Reihe hinein
    cx = fu - .5; edge = np.sqrt(np.clip(1 - (cx / .5) ** 2, 0, 1))  # 0 am Rand, 1 in der Mitte
    bottom = .72 + .28 * edge  # untere Grenze der sichtbaren Fläche (in fv)
    inside = (fv < bottom) & (np.abs(cx) < .47)
    shade = np.where(inside, 1.0 - .45 * sstep(.62, 1.0, fv) * (fv < bottom), .3)
    # Rinne zwischen den Ziegeln
    wedge = fv * .6  # Ziegel wird nach unten dicker
    h = np.where(inside, wedge + .15 * (1 - np.abs(cx) * 2) , 0.0)
    base = np.array([.5, .26, .19])
    tv = rnd[tid] - .5; tv2 = rnd2[tid]
    c = base[None, None, :] * (1 + .28 * tv[..., None])
    c = np.where((tv2 > .86)[..., None], c * np.array([.7, .68, .68]), c)  # dunklere Altziegel
    c = np.where((tv2 < .1)[..., None], c * np.array([1.12, 1.0, .9]), c)
    g = fnoise(.7, 42, lo=60); lo = fnoise(2.2, 43, lo=2)
    moss = sstep(.9, 2.4, lo + .5 * fnoise(1.2, 44, lo=10)) * (fv > .35)
    c = c * (1 + .07 * g[..., None]); c = c * (1 - moss[..., None] * .5) + moss[..., None] * .5 * np.array([.34, .36, .2])
    c = c * shade[..., None]
    soot = sstep(.5, 2.4, fnoise(2.4, 45, lo=1))[..., None] * .25; c *= (1 - soot)
    h = h + .03 * g
    return c, normals(h * 1.0, 5.0, .82 - .1 * moss)

def snow():
    g = fnoise(.3, 51, lo=100); lo = fnoise(2.4, 52, lo=2); m = fnoise(1.5, 53, lo=8)
    alb = np.ones((N, N, 3)) * np.array([.9, .92, .96]); alb *= (1 + .025 * g[..., None] + .03 * m[..., None])
    hol = sstep(.5, 2.0, -lo)[..., None]; alb = alb * (1 - .08 * hol) + .08 * hol * np.array([.7, .78, .92])
    spark = (fnoise(0.1, 54, lo=200) > 2.9).astype(float)
    h = .6 * lo + .3 * m + .1 * g
    return alb, normals(h, 1.2, .75 - .55 * spark)

def glass():
    # Butzenscheiben: 8x8 Rundscheiben pro Meter, Bleiruten dazwischen
    n = 8; u = xx * n; v = yy * n; fu = u - np.floor(u) - .5; fv = v - np.floor(v) - .5
    # versetzte Diagonalraster: Rundscheiben + Zwickel
    d = np.sqrt(fu * fu + fv * fv)
    lead = (np.abs(d - .47) < .03) | ((np.abs(np.abs(fu) - .5) < .03) & (np.abs(np.abs(fv) - .5) < .03))
    ring = np.cos(d * 26) * .5 + .5
    centre = sstep(.12, 0, d)
    m = np.where(lead, 0.05, .62 + .12 * ring * (d < .44) + .25 * centre)
    tint = np.array([.86, .93, .82]); alb = m[..., None] * tint
    h = np.where(lead, .6, -.2 * d + .1 * ring)
    return alb, normals(h, 4.0, np.where(lead, .6, .08))

def wood():
    r = np.random.default_rng(61); edges = np.cumsum(r.uniform(.07, .13, 30)); edges = edges[edges < 1]; edges = edges / edges[-1]
    u = xx[0]; pid = np.searchsorted(edges, u); left = np.concatenate([[0], edges])[pid]; right = edges[np.minimum(pid, len(edges) - 1)]
    fu = (u - left) / np.maximum(right - left, 1e-6); gap = (fu < .025) | (fu > .975)
    gap = np.broadcast_to(gap, (N, N)); pid = np.broadcast_to(pid, (N, N))
    g = fnoise(1.0, 62, lo=2, aniso=(1.0, .06)); g2 = fnoise(.7, 63, lo=20, aniso=(1.0, .04))
    pv = r.random(64)[pid % 64] - .5
    alb = np.ones((N, N, 3)) * np.array([.34, .24, .16]); alb *= (1 + .14 * g[..., None] + .07 * g2[..., None] + .25 * pv[..., None])
    grey = sstep(.2, 1.8, fnoise(2.2, 64, lo=2))[..., None]; alb = alb * (1 - .35 * grey) + .35 * grey * np.array([.35, .33, .3])
    alb = np.where(gap[..., None], alb * .25, alb)
    h = .3 * g + .2 * g2 - np.where(gap, 1.5, 0)
    return alb, normals(h, 3.0, .8)

def masonry():
    F1, F2, ID, n = voronoi(0, 71, .85, grid=(13, 11))
    e = F2 - F1; mortar = sstep(.012, .004, e)
    r = np.random.default_rng(72); sv = r.random(n)[ID]; tone = r.random(n)[ID]
    base = np.where((tone < .5)[..., None], np.array([.5, .46, .42]), np.where((tone < .82)[..., None], np.array([.44, .43, .42]), np.array([.52, .36, .31])))
    g = fnoise(.8, 73, lo=40); lo = fnoise(2.2, 74, lo=2)
    alb = base * (1 + .25 * (sv[..., None] - .5) + .1 * g[..., None])
    alb = alb * (1 - mortar[..., None]) + mortar[..., None] * np.array([.62, .6, .56]) * (1 + .1 * g[..., None])
    dirt = sstep(.3, 2.0, lo)[..., None]; alb *= (1 - .25 * dirt)
    dome = np.sqrt(np.clip(e / .05, 0, 1))
    h = dome * (1 - mortar) + .15 * g - .3 * mortar
    return alb, normals(h, 3.5, .9)

def ashlar():
    rows = 8; v = yy * rows; row = np.floor(v).astype(int); fv = v - row
    r = np.random.default_rng(81); joints = []
    for i in range(rows):
        e = np.cumsum(r.uniform(.15, .3, 12)); e = e[e < 1]; joints.append(np.concatenate([[0], e, [1]]))
    u = xx; ju = np.zeros((N, N)); bid = np.zeros((N, N), int)
    for i in range(rows):
        m = row == i; J = joints[i]; uu = (u[m] + i * .37) % 1; k = np.searchsorted(J, uu) - 1
        d = np.minimum(uu - J[k], J[k + 1] - uu); ju[m] = d; bid[m] = i * 50 + k
    jv = np.minimum(fv, 1 - fv) / rows
    joint = sstep(.0045, .0018, np.minimum(ju, jv))
    bv = r.random(rows * 50)[bid]
    g = fnoise(.8, 82, lo=40); lo = fnoise(2.3, 83, lo=2); tool = fnoise(1.0, 84, lo=60, aniso=(.2, 1))
    alb = np.ones((N, N, 3)) * np.array([.62, .42, .35]) * (1 + .16 * (bv[..., None] - .5) + .08 * g[..., None] + .05 * tool[..., None])
    wz = sstep(.4, 2.0, lo)[..., None]; alb = alb * (1 - .3 * wz) + .3 * wz * np.array([.38, .35, .34])
    alb = alb * (1 - joint[..., None] * .6) + joint[..., None] * .3 * np.array([.7, .66, .6])
    bevel = sstep(0, .012, np.minimum(ju, jv))
    h = bevel + .08 * g + .05 * tool
    return alb, normals(h, 3.0, .88)

def cobbles(snowcover, seed, cells):
    F1, F2, ID, n = voronoi(0, seed, .7, grid=cells)
    e = F2 - F1; r = np.random.default_rng(seed + 1); sv = r.random(n)[ID]
    dome = np.sqrt(np.clip(e / .03, 0, 1)); joint = sstep(.006, .0015, e)
    g = fnoise(.8, seed + 2, lo=40)
    c = np.where((sv < .5)[..., None], np.array([.46, .44, .43]), np.array([.52, .4, .36])) * (1 + .3 * (sv[..., None] - .5) + .08 * g[..., None])
    c = c * (1 - joint[..., None] * .7)
    cov = sstep(-.2, .9, fnoise(2.0, seed + 3, lo=2) + snowcover)  # Schneedecke
    jsn = joint * .9 + (1 - dome) * .4
    s = np.clip(np.maximum(cov, jsn), 0, 1)[..., None]
    sn = np.array([.86, .88, .93]) * (1 + .03 * g[..., None])
    alb = c * (1 - s) + sn * s
    h = dome * (1 - cov) * .9 + cov * .5 + .05 * g
    rough = .55 + .4 * s[..., 0]
    return alb, normals(h, 3.0, rough)

def street():
    # festgetretener Schnee mit Matsch, stellenweise Pflaster
    a_c, n_c = cobbles(-1.2, 91, (36, 30))
    lo = fnoise(2.2, 95, lo=2); mid = fnoise(1.4, 96, lo=6); fine = fnoise(.4, 97, lo=80)
    tread = fnoise(1.6, 98, lo=10, aniso=(.35, 1.0))
    slush = sstep(.2, 1.6, lo + .4 * tread)[..., None]
    snowc = np.array([.82, .84, .88]) * (1 + .04 * fine[..., None] + .04 * mid[..., None])
    mud = np.array([.36, .33, .3]) * (1 + .1 * fine[..., None])
    alb = snowc * (1 - slush * .75) + mud * slush * .75
    expo = sstep(1.0, 2.0, lo + .6 * mid)[..., None]
    alb = alb * (1 - expo) + a_c * expo
    hn = .25 * mid + .2 * tread + .08 * fine
    nr = normals(hn, 2.0, .7 - .4 * slush[..., 0])
    nr = nr * (1 - expo) + n_c * expo
    return alb, nr

def ground():
    lo = fnoise(2.8, 111, lo=1); mid = fnoise(1.6, 112, lo=6); fine = fnoise(.3, 113, lo=120)
    alb = np.ones((N, N, 3)) * np.array([.9, .92, .96]) * (1 + .02 * fine[..., None] + .02 * mid[..., None])
    hol = sstep(.3, 1.8, -lo)[..., None]; alb = alb * (1 - .1 * hol) + .1 * hol * np.array([.68, .76, .9])
    tuft = (fnoise(.2, 114, lo=150) > 2.6) & (fnoise(2.0, 115, lo=3) > .6)
    alb = np.where(tuft[..., None], np.array([.42, .4, .3]), alb)
    spark = (fnoise(.1, 116, lo=220) > 2.95)
    h = .7 * lo + .3 * mid + .05 * fine
    return alb, normals(h, 1.0, .78 - .55 * spark)

def slate():
    cols_n, rows_n = 14, 16; u = xx * cols_n; v = yy * rows_n; row = np.floor(v).astype(int); fv = v - row
    uu = u + (row % 2) * .5; col = np.floor(uu).astype(int); fu = uu - col; cx = fu - .5
    edge = np.sqrt(np.clip(1 - (cx / .5) ** 2, 0, 1)); inside = fv < .6 + .4 * edge
    r = np.random.default_rng(121); tv = r.random(10000)[(row * 131 + col * 17) % 9973] - .5
    g = fnoise(.8, 122, lo=40)
    c = np.array([.3, .33, .38])[None, None, :] * (1 + .3 * tv[..., None] + .08 * g[..., None]); c = np.where(inside[..., None], c, c * .4)
    h = np.where(inside, fv * .5, 0) + .03 * g
    return c, normals(h, 4.0, .55)

FUN = dict(plaster=plaster, timber=timber, stone=stone, roof=roof, snow=snow, glass=glass, wood=wood, masonry=masonry, ashlar=ashlar, street=street, cobble=lambda: cobbles(-.2, 101, (26, 22)), ground=ground, slate=slate)
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); A, R = [], []
    only = sys.argv[1:]
    for nm in LAYERS:
        a, nr = FUN[nm](); a = np.clip(a, 0, 1)
        srgb = a  # Werte sind bereits sRGB
        A.append((srgb[..., ::-1] * 255 + .5).astype(np.uint8)); R.append((np.clip(nr, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8))
        cv2.imwrite(f'/tmp/tex_{nm}.jpg', A[-1], [cv2.IMWRITE_JPEG_QUALITY, 88]); print(nm, flush=True)
    a = np.concatenate(A, 0); r = np.concatenate(R, 0)
    cv2.imwrite(f'{OUT}/alb.jpg', a, [cv2.IMWRITE_JPEG_QUALITY, 84]); cv2.imwrite(f'{OUT}/nr.jpg', r, [cv2.IMWRITE_JPEG_QUALITY, 76])
    small = lambda im: cv2.resize(im, (512, im.shape[0] // 2), interpolation=cv2.INTER_AREA)
    cv2.imwrite(f'{OUT}/alb_512.jpg', small(a), [cv2.IMWRITE_JPEG_QUALITY, 86]); cv2.imwrite(f'{OUT}/nr_512.jpg', small(r), [cv2.IMWRITE_JPEG_QUALITY, 90])
    print('ok', a.shape)
