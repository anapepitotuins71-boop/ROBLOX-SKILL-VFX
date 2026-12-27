"""Acabados de imagen propios. aplicar(nombre, imagen 0-1, paleta, t) -> imagen. Solo numpy: valen para cualquier efecto.
manga · comic · tinta · acuarela · neon · retro. La energía conserva su color: es lo que guía la vista."""
import numpy as np

NOMBRES = ("anime", "manga", "comic", "tinta", "acuarela", "neon", "retro")
CON_CONTORNO = ("anime", "manga", "comic", "tinta", "neon")  # estos parten del material de tres tonos con línea


def _caja(x, r):
    r = max(1, int(r))
    for e in (0, 1):
        p = [(0, 0)] * x.ndim; p[e] = (r + 1, r); c = np.cumsum(np.pad(x, p, mode="edge"), e, dtype=np.float64); n = x.shape[e]; x = (np.take(c, range(2 * r + 1, 2 * r + 1 + n), e) - np.take(c, range(n), e)) / (2 * r + 1)
    return x.astype(np.float32)
luz = lambda x: x @ np.array([.2126, .7152, .0722], np.float32)
esc = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1)
def bordes(y): return np.hypot(*np.gradient(_caja(y, 1)))
def energia(x, k=1.0): v = x.max(2); s = (v - x.min(2)) / np.maximum(v, 1e-4); return esc(_caja((s * v).astype(np.float32), 1), .42 / k, .72 / k)
def trama(h, w, paso, ang):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); c, s = np.cos(ang), np.sin(ang); u, v = (x * c + y * s) / paso, (-x * s + y * c) / paso; return np.hypot(u % 1 - .5, v % 1 - .5)
def grano(h, w, sem, r):
    g = np.random.default_rng(sem).normal(size=(h, w)).astype(np.float32); b = _caja(_caja(g, r), r); return b / (b.std() + 1e-6)


def _manga(x, P, t):
    """Blanco, negro y trama de puntos; solo la energía lleva color."""
    h, w = x.shape[:2]; k = w / 640; y = luz(x); e = energia(x); d = trama(h, w, 4.2 * k, .785); ys = _caja(_caja(y, 1.5 * k), 1.5 * k); g = esc(d - .50 * np.sqrt(np.clip(1 - esc(ys, .13, .36), 0, 1)), -.06, .06); g = np.where(ys < .085, 0.0, np.where(ys > .36, 1.0, g)); g = g * (1 - esc(_caja(bordes(y), 1), .035, .085)); c = np.array(P["brillo"], np.float32); c = c / max(float(c.max()), .05); tono = np.clip(c * (.35 + .9 * y[..., None]) + esc(y, .72, 1)[..., None], 0, 1); return np.repeat((.03 + .94 * g)[..., None], 3, 2) * (1 - e[..., None]) + tono * e[..., None]


def _comic(x, P, t):
    """Colores planos por escalones, puntos de imprenta en las sombras y línea gruesa."""
    h, w = x.shape[:2]; k = w / 640; b = _caja(x, 2 * k); v = b.max(2, keepdims=True) + 1e-4; q = np.ceil(np.clip(v, 0, 1) * 5) / 5; p = np.clip(b / v * q, 0, 1); y = luz(p)[..., None]; p = np.clip(y + (p - y) * 1.35, 0, 1); d = trama(h, w, 5.0 * k, .5); m = (d < .52 * np.sqrt(np.clip(1 - esc(luz(x), .08, .50), 0, 1))).astype(np.float32)[..., None]; p = p * (1 - .38 * m); return p * (1 - esc(_caja(bordes(luz(b)), 1), .045, .10))[..., None]


def _tinta(x, P, t):
    """Tinta sobre papel: aguadas, trazo que varía de grosor y un solo color."""
    h, w = x.shape[:2]; k = w / 640; pa = np.array([.95, .925, .865], np.float32) * (1 + .018 * grano(h, w, 3, 1) + .02 * grano(h, w, 4, 14 * k))[..., None]; y = luz(_caja(x, 2 * k)); y = np.clip(y + .020 * grano(h, w, 5, 9 * k), 0, 1); a = sum(esc(y, u + .035, u - .035) * f for u, f in ((.46, .10), (.28, .20), (.15, .34), (.065, .30))); l = esc(_caja(bordes(luz(x)), 1) * (1 + .5 * grano(h, w, 6, 9 * k)), .05, .13); a = np.clip(a + l * .85, 0, .97)[..., None]; r = pa * (1 - a) + np.array([.055, .05, .07], np.float32) * a; e = (_caja(energia(x), 2 * k) * .92)[..., None]; c = np.array(P["brillo"], np.float32); c = c / max(float(c.max()), .05) * .82; return np.clip(r * (1 - e) + pa * (.25 + .75 * c) * e, 0, 1)


def _acuarela(x, P, t):
    """Manchas que respetan las formas (filtro de Kuwahara), borde cargado de pigmento y grano de papel."""
    h, w = x.shape[:2]; k = w / 640; r = max(2, int(3 * k)); M = _caja(x, r / 2); V = _caja((luz(x) ** 2), r / 2) - _caja(luz(x), r / 2) ** 2; Mp, Vp = np.pad(M, ((r, r), (r, r), (0, 0)), mode="edge"), np.pad(V, r, mode="edge"); R = [Mp[a:a + h, c:c + w] for a in (0, 2 * r) for c in (0, 2 * r)]; W = np.stack([Vp[a:a + h, c:c + w] for a in (0, 2 * r) for c in (0, 2 * r)]); i = W.argmin(0); p = np.take_along_axis(np.stack(R), i[None, ..., None], 0)[0]; p = np.clip(.10 + p * .95, 0, 1) ** .86; y = luz(p); p = np.clip(y[..., None] + (p - y[..., None]) * 1.18, 0, 1); p *= (1 - .42 * esc(_caja(bordes(y), 1), .02, .10))[..., None]; return np.clip(p * (1 + .035 * grano(h, w, 3, 1) + .05 * grano(h, w, 7, 16 * k))[..., None], 0, 1)


def _neon(x, P, t):
    """Todo oscuro salvo los contornos, encendidos en los dos colores del efecto."""
    h, w = x.shape[:2]; k = w / 640; y = luz(x); l = esc(bordes(y), .035, .12); u = np.linspace(0, 1, w)[None, :, None] * .6 + np.linspace(0, 1, h)[:, None, None] * .4; a, b = (np.array(P[q] if q in P else P["halo"], np.float32) for q in ("brillo", "brillo2")); c = a / max(float(a.max()), .05) * (1 - u) + b / max(float(b.max()), .05) * u; r = np.clip(x * .20, 0, 1) ** 1.15; li = l[..., None] * c; br = sum(_caja(_caja(li.astype(np.float32), q * k), q * k) * f for q, f in ((2, 1.1), (7, .9), (20, .7))); return np.clip(r + li * .95 + l[..., None] ** 3 * .35 + br + x * energia(x)[..., None] * .75, 0, 1)


def _retro(x, P, t):
    """Consola antigua: píxel grande, pocos tonos con tramado ordenado y líneas de barrido."""
    h, w = x.shape[:2]; n = max(2, round(w / 214)); H, W = h // n, w // n; q = x[:H * n, :W * n].reshape(H, n, W, n, 3).mean((1, 3)); B = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - .47; q = np.clip(q ** .9 * 1.08, 0, 1); q = np.floor(q * 6 + B[np.arange(H)[:, None] % 4, np.arange(W)[None] % 4][..., None] + .5) / 6; r = np.repeat(np.repeat(np.clip(q, 0, 1), n, 0), n, 1); r = np.pad(r, ((0, h - H * n), (0, w - W * n), (0, 0)), mode="edge"); return r * (1 - .16 * (np.arange(h) % n == n - 1))[:, None, None]


def aplicar(nombre, x, P, t=0):
    f = dict(manga=_manga, comic=_comic, tinta=_tinta, acuarela=_acuarela, neon=_neon, retro=_retro).get(nombre); return x if f is None else np.clip(np.nan_to_num(f(np.clip(x, 0, 1).astype(np.float32), P, t)), 0, 1).astype(np.float32)
