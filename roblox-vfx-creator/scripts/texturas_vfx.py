"""Texturas de energía dibujadas con matemáticas (numpy): sellos mágicos, alfabeto inventado, remolino, cinta y destello.
Nada viene de imágenes ajenas; la semilla cambia el diseño entero. Valores 0-1 en un canal: el color lo pone la paleta."""
import numpy as np


def plano(n): a = (np.arange(n) + .5) / n * 2 - 1; x, y = np.meshgrid(a, -a); return x, y, np.hypot(x, y), np.arctan2(y, x)
def trazo(d, w, aa): return np.clip((w - np.abs(d)) / aa + .5, 0, 1)
def seg(x, y, a, b): bx, by = b[0] - a[0], b[1] - a[1]; h = np.clip(((x - a[0]) * bx + (y - a[1]) * by) / (bx * bx + by * by + 1e-9), 0, 1); return np.hypot(x - a[0] - h * bx, y - a[1] - h * by)


def glifo(sem):
    """Letra inventada: trazos sobre una rejilla 3×4 con un eje, para que todas parezcan del mismo alfabeto."""
    g = np.random.default_rng(1000 + sem); P = [(x, y) for x in (-.55, 0, .55) for y in (-.85, -.28, .28, .85)]; e = g.choice([-.55, 0, .55]); T = [((e, -.85), (e, .85))]
    for _ in range(g.integers(2, 4)):
        a = P[g.integers(12)]; c = [p for p in P if 0 < np.hypot(p[0] - a[0], p[1] - a[1]) < 1.0]; T.append((a, c[g.integers(len(c))]))
    return T, (P[g.integers(12)] if g.uniform() < .55 else None)


def pinta_glifo(im, x, y, cx, cy, t, ang, sem, aa, gr=.085):
    c, s = np.cos(-ang), np.sin(-ang); X, Y = ((x - cx) * c - (y - cy) * s) / t, ((x - cx) * s + (y - cy) * c) / t; q = np.where((np.abs(X) < 1.3) & (np.abs(Y) < 1.3)); u, v = X[q], Y[q]; T, pu = glifo(sem); d = np.full(u.shape, 9.0)
    for a, b in T: d = np.minimum(d, seg(u, v, a, b))
    r = trazo(d, gr, aa / t)
    if pu: r = np.maximum(r, trazo(np.hypot(u - pu[0], v - pu[1]) - .17, .055, aa / t))
    im[q] = np.maximum(im[q], r)


def atlas_glifos(n=512, sem=3):
    im = np.zeros((n, n)); x, y, _, _ = plano(n)
    for k in range(16): pinta_glifo(im, x, y, -.75 + .5 * (k % 4), .75 - .5 * (k // 4), .175, 0, sem * 40 + k, 2 / n, .10)
    return im


def sello(capa, n=768, sem=3):
    """Tres discos independientes: 0 banda exterior con glifos, 1 estrella con nodos, 2 corazón con fases lunares."""
    g = np.random.default_rng(sem * 7 + capa); x, y, r, a = plano(n); aa = 2.2 / n; im = np.zeros((n, n)); aro = lambda R, w: trazo(r - R, w, aa); P = lambda R, t: (np.cos(t) * R, np.sin(t) * R)
    def marcas(N, r0, r1, w, cada=1): m = np.abs(((a / (2 * np.pi) * N) + .5) % 1 - .5) * 2 * np.pi / N * r; return trazo(m, w, aa) * (r > r0) * (r < r1) * (1 if cada == 1 else (np.round(a / (2 * np.pi) * N) % cada == 0))
    if capa == 0:
        for R, w in ((.965, .006), (.945, .002), (.80, .0035), (.785, .0015), (.70, .002)): im = np.maximum(im, aro(R, w))
        im = np.maximum(im, marcas(144, .945, .965, .0012)); im = np.maximum(im, marcas(24, .785, .815, .003)); N = 24
        for k in range(N): t = (k + .5) / N * 2 * np.pi; pinta_glifo(im, x, y, *P(.872, t), .050, t - np.pi / 2, sem * 40 + k % 16, aa, .10)
        for k in range(8):  # arcos lobulados que apoyan en el aro
            c = P(.785, k / 8 * 2 * np.pi); im = np.maximum(im, trazo(np.hypot(x - c[0], y - c[1]) - .085, .0022, aa) * (r < .785)); im = np.maximum(im, trazo(np.hypot(x - c[0], y - c[1]) - .018, .012, aa) * .9)
        im = np.maximum(im, .045 * (r > .80) * (r < .945))
    elif capa == 1:
        N, salto = 9, 4; V = [P(.70, k / N * 2 * np.pi + np.pi / 2) for k in range(N)]
        for R, w in ((.70, .003), (.42, .0025), (.405, .0012)): im = np.maximum(im, aro(R, w))
        for k in range(N): im = np.maximum(im, trazo(seg(x, y, V[k], V[(k + salto) % N]), .0026, aa) * .85)
        for k, (cx, cy) in enumerate(V):
            q = np.hypot(x - cx, y - cy); im = np.where(q < .062, 0, im); im = np.maximum(im, trazo(q - .062, .0035, aa)); im = np.maximum(im, trazo(q - .046, .0012, aa)); pinta_glifo(im, x, y, cx, cy, .030, k / N * 2 * np.pi, sem * 40 + 3 + k, aa, .13)
        im = np.maximum(im, marcas(72, .405, .435, .0014)); im = np.maximum(im, .02 * (r < .70) * (r > .42))
    else:
        for R, w in ((.395, .004), (.375, .0015), (.235, .0025), (.10, .003)): im = np.maximum(im, aro(R, w))
        for k in range(8):  # fases de la luna
            t = k / 8 * 2 * np.pi; c = P(.305, t); X, Y = (x - c[0]) / .048, (y - c[1]) / .048; q = np.hypot(X, Y); f = np.cos(k / 8 * 2 * np.pi); luz = (X * (1 if k < 4 else -1) > f * np.sqrt(np.clip(1 - Y * Y, 0, 1))); im = np.maximum(im, trazo(q - 1, .05, aa / .048)); im = np.maximum(im, np.clip((1 - q) / (aa / .048), 0, 1) * luz * .9)
        k = np.abs(((a / (2 * np.pi) * 16) + .5) % 1 - .5) * 2; pun = .10 + .128 * np.where(np.round(a / (2 * np.pi) * 16) % 2 == 0, 1, .55) * (1 - k); im = np.maximum(im, trazo(r - pun, .0028, aa)); im = np.maximum(im, (r < pun) * (r > .10) * .22); im = np.maximum(im, np.exp(-(r / .045) ** 2))
    return np.clip(im, 0, 1) * (r < .985)


def ruido(n, fx, fy, oc, g):
    u = (np.arange(n) + .5) / n; s = 0; am = 1; to = 0
    for k in range(oc):
        A, B = fx * 2 ** k, fy * 2 ** k; G = g.uniform(0, 1, (B, A)); x, y = np.meshgrid(u * A, u * B); i, j = x.astype(int), y.astype(int); a, b = x - i, y - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); q = lambda J, I: G[J % B, I % A]
        s = s + am * ((q(j, i) * (1 - a) + q(j, i + 1) * a) * (1 - b) + (q(j + 1, i) * (1 - a) + q(j + 1, i + 1) * a) * b); to += am; am *= .55
    return s / to


def remolino(n=768, sem=3, giro=2.6, brazos=5):
    """Disco de fuego frío: ruido estirado en espiral, con filamentos y centro vacío."""
    g = np.random.default_rng(sem); _, _, r, a = plano(n); N = ruido(1024, brazos, 7, 6, g); M = ruido(1024, brazos * 2, 4, 5, g); lr = np.log(np.clip(r, .02, 1)); u = (a / (2 * np.pi) + giro * lr / np.pi) % 1; v = (r * 1.0) % 1; I = lambda F, u, v: F[(v * 1023).astype(int), (u * 1023).astype(int)]
    f = I(N, u, v); h = I(M, (u * 1 + .3) % 1, (v * .9) % 1); fil = np.clip(1 - np.abs(f - .5) * 13, 0, 1) ** 1.5; x = np.clip((f - .44) * 3.2, 0, 1) * .55 + fil * .9 * np.clip((h - .3) * 2.4, 0, 1); return np.clip(x * np.clip((r - .26) / .16, 0, 1) * np.clip((1 - r) / .30, 0, 1) ** 1.2, 0, 1)


def destello4(n=128): x, y, r, a = plano(n); return np.clip((np.exp(-np.abs(x) * 34 - np.abs(y) * 3.6) + np.exp(-np.abs(y) * 34 - np.abs(x) * 3.6) + np.exp(-(r / .10) ** 2) + .35 * np.exp(-r * 6)) * np.clip((1 - r) * 4, 0, 1), 0, 1)
def bruma(n=256, sem=5): g = np.random.default_rng(sem); _, _, r, _ = plano(n); return np.clip(np.clip(1 - r, 0, 1) ** .9 * np.clip((ruido(n, 4, 4, 6, g) - .30) * 2.2, 0, 1), 0, 1)
def cinta(n=256): u = (np.arange(n) + .5) / n; v = np.abs(np.linspace(-1, 1, n)); return np.clip(np.exp(-(v / .16) ** 2)[:, None] + .35 * np.exp(-v * 4)[:, None], 0, 1) * np.clip(u * 6, 0, 1)[None]


# ---------- piel agrietada: patrón en 3D precalculado, así las grietas pasan de una cara a otra sin costura ----------
def _azar3(c, k): h = np.sin(c[..., 0] * 127.1 + c[..., 1] * 311.7 + c[..., 2] * 74.7 + k * 53.3) * 43758.5453; return h - np.floor(h)


def ruido3(P, oc=4, per=.55, k=0):
    s = 0; am = 1; to = 0
    for o in range(oc):
        q = P * 2 ** o + o * 7.3; i = np.floor(q); f = q - i; f = f * f * (3 - 2 * f); v = 0
        for x in (0, 1):
            for y in (0, 1):
                for z in (0, 1): v = v + _azar3(i + (x, y, z), k + o) * np.where(x, f[..., 0], 1 - f[..., 0]) * np.where(y, f[..., 1], 1 - f[..., 1]) * np.where(z, f[..., 2], 1 - f[..., 2])
        s = s + am * v; to += am; am *= per
    return s / to


def borde3(P, k=0):
    """Distancia a la frontera de la celda de Voronoi más cercana."""
    i = np.floor(P); f = P - i; N = [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)]; R = [np.array(n) + np.stack([_azar3(i + n, k + e * 11) for e in range(3)], -1) - f for n in N]; D = np.stack([(r * r).sum(-1) for r in R]); m = D.argmin(0); C = np.take_along_axis(np.stack(R), m[None, ..., None], 0)[0]; o = np.full(m.shape, 9.0)
    for j, r in enumerate(R):
        d = r - C; L = np.sqrt((d * d).sum(-1)); o = np.where(m == j, o, np.minimum(o, ((r + C) * .5 * d).sum(-1) / np.maximum(L, 1e-6)))
    return o


def piel(P, sem=3):
    """Canales: grieta (línea), relieve (distancia al borde), mancha y poro, para cada punto de la superficie."""
    Q = P + sem * 3.17; t = lambda e, a, k: (np.stack([ruido3(Q * e, 3, .5, k + j * 5) for j in range(3)], -1) - .5) * a; Q = Q + t(2.4, .55, 1) + t(8.5, .13, 2); d1, d2 = borde3(Q * 2.5, 3), borde3(Q * 5.6, 4); n1, n2, fi = ruido3(P * 2.1 + sem, 4, .55, 6), ruido3(P * 4.4 + sem, 4, .55, 7), ruido3(P * 15 + sem, 4, .65, 8)
    esc = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1); g1 = np.clip(1 - d1 / (.020 + .040 * esc(n2, .35, .65)), 0, 1); g2 = np.clip(1 - d2 / .036, 0, 1) * .8 * esc(n1, .47, .60); return np.stack([np.maximum(g1, g2) ** .7, np.clip(d1 * 2, 0, 1), n1 * .5 + n2 * .5, fi], -1).astype(np.float32)


def fuego(n=256, sem=5):
    """Lengua de fuego: base redonda, puntas que se separan y huecos que suben."""
    g = np.random.default_rng(sem); x, y, _, _ = plano(n); h = (y + 1) / 2; a = ruido(n, 3, 3, 6, g); c = ruido(n, 5, 4, 5, g); X = x + (a - .5) * 1.1 * h; w = .60 * np.sqrt(np.clip(1 - ((h - .26) / .27) ** 2, 0, 1)) * (h < .26) + (h >= .26) * .60 * np.clip(1 - ((h - .26) / .70), 0, 1) ** .85; m = np.clip((w - np.abs(X)) * 6, 0, 1); return np.clip(m * np.clip(1.25 - 1.9 * np.clip(c - .38 - .10 * (1 - h), 0, 1) * (.6 + 2.2 * h), 0, 1) * (.45 + .75 * np.clip(1 - np.abs(X) / np.maximum(w, .05), 0, 1)), 0, 1)
def plasma(n=256, sem=5): g = np.random.default_rng(sem); _, _, r, _ = plano(n); q = np.abs(ruido(n, 5, 5, 5, g) - .5) * 2; w = np.abs(ruido(n, 9, 9, 4, g) - .5) * 2; return np.clip(np.clip(1 - q * 7, 0, 1) ** 1.4 + .5 * np.clip(1 - w * 8, 0, 1) + .10, 0, 1) * np.clip((1 - r) * 3, 0, 1)
def rayo(n=256, sem=5):
    g = np.random.default_rng(sem); x, y, _, _ = plano(n); d = np.full((n, n), 9.0)
    def rama(p, a, L, w, k):
        nonlocal d
        for _ in range(9):
            a += g.normal(0, .42); q = (p[0] + np.cos(a) * L / 9, p[1] + np.sin(a) * L / 9); d = np.minimum(d, seg(x, y, p, q) / w)
            if k < 2 and g.uniform() < .34: rama(q, a + g.choice((-1, 1)) * g.uniform(.5, 1), L * .5, w * .6, k + 1)
            p = q
    rama((0, .95), -np.pi / 2, 1.85, 1.0, 0); return np.clip(np.exp(-(d / .013) ** 2) + .45 * np.exp(-d / .05), 0, 1)
def escudo(n=512, sem=5):
    """Hexágonos: panel de energía con celdas encendidas de forma desigual."""
    x, y, r, _ = plano(n); k = 7.0; q = np.stack([x * k, y * k], -1); a = np.array([1, 1.7320508]); u = np.mod(q, a) - a / 2; v = np.mod(q + a / 2, a) - a / 2; m = (u ** 2).sum(-1) < (v ** 2).sum(-1); h = np.where(m[..., None], u, v); i = np.round((q - h) * 2); t = _azar3(np.stack([i[..., 0], i[..., 1], i[..., 0] * 0 + sem], -1), 1); e = np.maximum(np.abs(h[..., 0]), np.abs(h[..., 0]) * .5 + np.abs(h[..., 1]) * .8660254); b = np.clip((e - .43) * 26, 0, 1); return np.clip(b + np.clip(e - .22, 0, 1) * .8 * t + .16 * (t > .78), 0, 1) * np.clip((1 - r) * 8, 0, 1)
def nebulosa(n=512, sem=5): g = np.random.default_rng(sem); _, _, r, _ = plano(n); a, c = ruido(n, 3, 3, 8, g), ruido(n, 4, 4, 7, g); f = 1 - np.abs(a - .5) * 2; e = (g.uniform(size=(n, n)) > .9985) * g.uniform(.4, 1, (n, n)); return np.clip((np.clip((f - .62) * 2.6, 0, 1) * np.clip((c - .3) * 2.2, 0, 1) + e) * np.clip((1 - r) * 1.8, 0, 1), 0, 1)
def tinta(n=256, sem=5): g = np.random.default_rng(sem); _, _, r, a = plano(n); u = (a / (2 * np.pi)) % 1; q = np.interp(u, np.linspace(0, 1, 65), (lambda k: np.r_[k, k[0]])(g.uniform(0, 1, 64) ** 2.4)); m = np.clip((.34 + .52 * q - r) * 30, 0, 1); [m := np.maximum(m, np.clip((g.uniform(.012, .05) - np.hypot(plano(n)[0] - np.cos(t) * d, plano(n)[1] - np.sin(t) * d)) * 60, 0, 1)) for t, d in zip(g.uniform(0, 6.28, 22), g.uniform(.55, .95, 22))]; return m
def escarcha(n=256, sem=5):
    g = np.random.default_rng(sem); _, _, r, a = plano(n); k = np.abs(((a / (2 * np.pi) * 6) + .5) % 1 - .5) * 2 * np.pi / 6; x, y = r * np.cos(k), r * np.sin(k); d = np.where(x < .92, np.abs(y), 9)
    for p in np.sort(g.uniform(.22, .82, 5)): L = g.uniform(.12, .30) * (1.1 - p); d = np.minimum(d, seg(x, y, (p, 0), (p + L * .5, L * .866)))
    return np.clip(np.exp(-(d / .016) ** 2) + .25 * np.exp(-d / .05), 0, 1) * (r < .97)
def petalo(n=128, sem=5): x, y, _, _ = plano(n); w = .46 * np.sqrt(np.clip(1 - y * y, 0, 1)) * (1 + .35 * y); m = np.clip((w - np.abs(x)) * 24, 0, 1) * np.clip((.93 - y - .16 * np.exp(-(x / .10) ** 2) * 1.2) * 14, 0, 1); return m * (.62 + .30 * np.clip(-y, 0, 1) + .05 * np.cos(x * 26))
def pluma(n=256, sem=5): g = np.random.default_rng(sem); x, y, _, _ = plano(n); c = .12 * np.sin(y * 1.6); X = x - c; w = .30 * np.clip(1 - ((y - .12) / .82) ** 2, 0, 1) ** .6; f = .72 + .28 * np.sin((y * 46 - np.abs(X) * 58)); cor = np.interp(y, np.linspace(-1, 1, 90), g.uniform(.80, 1, 90)); return np.maximum(np.clip((w * cor - np.abs(X)) * 20, 0, 1) * f * .85, np.clip((.014 - np.abs(X)) * 90, 0, 1) * (np.abs(y) < .95))
def ceniza(n=128, sem=5): g = np.random.default_rng(sem); _, _, r, _ = plano(n); q = ruido(n, 4, 4, 4, g); return np.clip((q * 1.25 - r * .95) * 9, 0, 1) * (.45 + .55 * ruido(n, 8, 8, 3, g))
def caustica(n=512, sem=5): g = np.random.default_rng(sem); y, x = np.mgrid[0:n, 0:n] / n; z = x * 0 + sem; P = np.stack([x * 6 + ruido(n, 3, 3, 3, g) * .8, y * 6 + ruido(n, 3, 3, 3, g) * .8, z], -1); return np.clip(np.clip(1 - borde3(P, 2) * 5.5, 0, 1) ** 2.4 + .4 * np.clip(1 - borde3(P * 1.9, 5) * 5.5, 0, 1) ** 3, 0, 1)
def anillo_choque(n=512, sem=5): g = np.random.default_rng(sem); _, _, r, a = plano(n); q = r + (ruido(n, 7, 7, 5, g) - .5) * .10; e = .6 + .4 * np.abs(np.sin(a * 34 + 5 * ruido(n, 5, 5, 3, g))); return np.clip(np.exp(-((q - .84) / .022) ** 2) + np.where(q < .84, np.clip(q / .84, 0, 1) ** 7 * .55 * e, 0), 0, 1) * (r < .985)


EXTRA = dict(fuego=fuego, plasma=plasma, rayo=rayo, escudo=escudo, nebulosa=nebulosa, tinta=tinta, escarcha=escarcha, petalo=petalo, pluma=pluma, ceniza=ceniza, caustica=caustica, anillo_choque=anillo_choque)
TODAS = dict(sello0=lambda s: sello(0, 768, s), sello1=lambda s: sello(1, 768, s), sello2=lambda s: sello(2, 768, s), glifos=lambda s: atlas_glifos(512, s), remolino=lambda s: remolino(768, s), estrella=lambda s: destello4(), bruma=lambda s: bruma(256, s), **{k: (lambda f: lambda s: f(sem=s))(f) for k, f in EXTRA.items()})
if __name__ == "__main__":
    import sys, time
    from PIL import Image
    d, s = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 3; L = Image.new("L", (300 * 7, 300 * -(-len(TODAS) // 7)))
    for k, (n, f) in enumerate(TODAS.items()): t = time.time(); L.paste(Image.fromarray((f(s) * 255).astype(np.uint8)).resize((300, 300), Image.LANCZOS), (k % 7 * 300, k // 7 * 300)); None
    L.save(d)
