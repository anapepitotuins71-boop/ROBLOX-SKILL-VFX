"""Uso:  blender -b --python-exit-code 1 -P vfx.py -- efecto.json --salida DIR [--hoja 12 | --tiempos 2.6,5 | --tramo 0 48 --fps 12] [--ancho 640]
--hoja N: N fotogramas repartidos en una lámina (lo primero que hay que mirar).
--tramo A B: fotogramas [A,B) a DIR/f_0000.png, para montar el vídeo por partes."""
import sys, os, json, math, time, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
import recetas, motor, estilos

a = argparse.ArgumentParser(); a.add_argument("spec"); a.add_argument("--salida", required=True); a.add_argument("--hoja", type=int); a.add_argument("--tiempos"); a.add_argument("--tramo", nargs=2, type=int)
a.add_argument("--fps", type=int, default=30); a.add_argument("--ancho", type=int, default=640); a.add_argument("--columnas", type=int, default=3); a.add_argument("--nombre", default="hoja"); a.add_argument("--muestras", type=int, default=24)
o = a.parse_args(sys.argv[sys.argv.index("--") + 1:])
e = recetas.montar(json.load(open(o.spec))); os.makedirs(o.salida, exist_ok=True); W = o.ancho // 2 * 2; H = round(W * 9 / 32) * 2  # pares: el códec de vídeo lo exige
E = motor.Escena(e, W, H); E.sc.eevee.taa_render_samples = o.muestras; E.sc.render.use_persistent_data = True  # mitad de tiempo por fotograma


def leer(r):
    im = bpy.data.images.load(r, check_existing=False); w, h = im.size; b = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(b); bpy.data.images.remove(im); return b.reshape(h, w, 4)[::-1, :, :3].copy()


def guardar(x, r):
    h, w = x.shape[:2]; im = bpy.data.images.new("s", w, h); b = np.ones((h, w, 4), np.float32); b[..., :3] = np.clip(x, 0, 1)[::-1]; im.pixels.foreach_set(b.reshape(-1)); im.filepath_raw = r; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im)


def _difumina(x, r, eje):
    r = max(1, int(r)); p = [(0, 0)] * 3; p[eje] = (r + 1, r); c = np.cumsum(np.pad(x, p, mode="edge"), eje, dtype=np.float64); n = x.shape[eje]
    return ((np.take(c, range(2 * r + 1, 2 * r + 1 + n), eje) - np.take(c, range(0, n), eje)) / (2 * r + 1)).astype(np.float32)


def revelar(x, t):
    """Resplandor, destello horizontal, viñeta y fundidos. Va aparte del render para no depender del compositor."""
    k = W / 640; luz = np.clip(x - .74, 0, 1) * 2.2; fin = x.copy()
    for r, f in ((3, .34), (10, .26), (34, .22)):
        b = luz
        for _ in range(2): b = _difumina(_difumina(b, r * k, 0), r * k, 1)
        fin += b * f
    d = sum(q.valor(t) for q in E.destellos)
    for q in E.destellos:  # estrella del contacto, dibujada donde cae en pantalla
        f = q.valor(t) + (.16 * motor.ventana(t, q.t, q.t + q.d + .8, .1, 1.0) if d < 3 else 0); c = world_to_camera_view(E.sc, E.cam, Vector(q.pos))
        if f > .01 and c.z > 0 and -.2 < c.x < 1.2 and -.2 < c.y < 1.2:
            Y, X = np.mgrid[0:H, 0:W].astype(np.float32); X, Y = (X / W - c.x) * W / H, Y / H - 1 + c.y; ra = np.hypot(X, Y) + 1e-4; an = np.arctan2(Y, X); s = np.exp(-(ra / .030) ** 2) * 1.5 + np.exp(-ra * 13) * .60 + np.exp(-(Y / .0035) ** 2 - np.abs(X) * 3.2) * .95 + np.exp(-ra * 8) * np.clip(np.cos(an * 7 + .6), 0, 1) ** 26 * .5; fin += (s * f)[..., None] * np.array(motor.mezcla(E.P["luz"], (1, 1, 1), .25), np.float32)
    if d > 0:
        raya = _difumina(_difumina(np.clip(x - .9, 0, 1), 90 * k, 1), 1, 0); fin += raya * 5 * min(1.3, d) * np.array(E.P["luz"], np.float32); fin += min(.30, .12 * d ** 2) * np.array(motor.mezcla(E.P["luz"], (1, 1, 1), .4), np.float32)
    marco = None
    for q in E.pantalla:
        u = (t - q.t) / q.d
        if not 0 <= u < 1: continue
        if q.clase == "marco": marco = q; continue
        if q.clase == "sol":  # haces de sol en diagonal: entran por arriba a la izquierda y respiran despacio
            Y, X = np.mgrid[0:H, 0:W].astype(np.float32); X, Y = X / W, Y / H; g = X * .80 - Y * .52; b = sum(a * np.exp(-((g - c - .012 * math.sin(t * .7 + i)) / an) ** 2) * (.75 + .25 * math.sin(t * 1.3 + i * 2)) for i, (c, an, a) in enumerate(((.02, .020, .8), (.10, .050, .5), (.21, .012, .7), (.30, .035, .55), (.47, .016, .4), (.62, .045, .3)))); fin += (b * np.clip(1.1 - Y * .95 - X * .25, 0, 1) * .34 * q.f)[..., None] * np.array((1, .93, .66), np.float32); continue
        c = world_to_camera_view(E.sc, E.cam, Vector(q.pos)); Y, X = np.mgrid[0:H, 0:W].astype(np.float32); X, Y = (X / W - c.x) * W / H, Y / H - 1 + c.y; ra = np.hypot(X, Y); an = (np.arctan2(Y, X) / (2 * np.pi) + .5) * 150; g = np.random.default_rng(int(t * 24) + 9); k = g.uniform(0, 1, 151) ** 3; ini = g.uniform(.34, .75, 151); i = np.clip(an.astype(int), 0, 150); w = np.clip(1 - np.abs(an - i - .5) * 2.6, 0, 1); fin += (w * k[i] * np.clip((ra - ini[i]) * 2.4, 0, 1) * q.f * (1 - u) * .9)[..., None] * np.array(motor.mezcla(q.P["brillo"], (1, 1, 1), .75), np.float32)
    y = etalonar(fin, t, d)
    if marco:  # un instante en dos tintas: el golpe se queda grabado
        v = y @ np.array([.3, .59, .11], np.float32); m = np.clip((v - np.quantile(v, .72)) * 14 + .5, 0, 1)[..., None]; y = (1 - m) * np.array(motor.mezcla(marco.P["brillo"], (1, 1, 1), .82), np.float32) + m * np.array([x * .06 for x in marco.P["brillo"]], np.float32)
    return estilos.aplicar(e.get("estilo"), y, E.P, t)


def etalonar(x, t, d):
    """Retoque de color: nitidez, curva, sombras frías / luces del color del efecto, aberración, viñeta y grano."""
    k = W / 640; x = x + .22 * (x - _difumina(_difumina(x, 1, 0), 1, 1))  # nitidez local
    x = x + .16 * (x - _difumina(_difumina(x, 26 * k, 0), 26 * k, 1))  # claridad: contraste de zona
    ab = .0012 + .006 * min(1, d)  # la aberración crece solo en los impactos
    for c, s in ((0, 1), (2, -1)):
        i = np.clip(np.round((np.arange(W) - W / 2) * (1 + s * ab) + W / 2).astype(int), 0, W - 1); j = np.clip(np.round((np.arange(H) - H / 2) * (1 + s * ab) + H / 2).astype(int), 0, H - 1); x[..., c] = x[j][:, i, c]
    x = np.clip(x, 0, 1.6); y = x @ np.array([.2126, .7152, .0722], np.float32); y = np.clip(y, 0, 1)[..., None]
    fria = np.array(motor.mezcla(E.P["halo"], (.35, .55, .75), .6), np.float32); cal = np.array(E.P["luz"], np.float32); fria, cal = fria / fria.mean(), cal / cal.mean()
    x = x * (1 + .16 * (fria - 1) * (1 - y) ** 2 + .13 * (cal - 1) * y * (1 - y) * 4 * .8)
    x = np.clip(y + (x - y) * 1.10, 0, 1); x = x + .30 * (x * x * (3 - 2 * x) - x)  # saturación y curva en S
    v = np.linspace(-1, 1, H)[:, None] ** 2 * .5 + np.linspace(-1, 1, W)[None] ** 2 * .5; x = x * (1 - .40 * v[..., None] ** 1.3)
    g = np.random.default_rng(int(t * 1000)).normal(0, 1, (H, W, 1)).astype(np.float32); x = x + g * .005 * (1 - y * .7)
    return np.clip(x * E.exposicion(t), 0, 1)


def _cruda(t):
    E.poner(t); r = os.path.join(o.salida, f"_{o.nombre}_{os.getpid()}.png"); E.sc.render.filepath = r; bpy.ops.render.render(write_still=True); x = leer(r); os.remove(r); return x


# tramos rápidos: ahí se promedian varios instantes, como el obturador de una cámara; el resto no lo necesita
CORTES = [c[0] for c in e["camara"] if c[4] == "corte"]
RAPIDO = [(c["t"][0], c["t"][1]) for c in e["capas"] if c["tipo"] == "rastro"] + [(a[0], b[0] + .04) for q in e["actores"] for a, b in zip(q["poses"], q["poses"][1:]) if b[0] - a[0] < .3 and (math.dist(a[1]["pos"], b[1]["pos"]) > 2.5 if len(e["actores"]) > 1 and e.get("lugar") else a[1] != b[1])] + [(t, t + min(.22, d * .4)) for t, f, d in e["sacudidas"] if f > (.5 if e.get("lugar") else .25)]


def fotograma(real, dt=0):
    t = recetas.reloj(e, real)
    if not dt or not any(a <= t <= b for a, b in RAPIDO): return revelar(_cruda(t), t)
    t2 = recetas.reloj(e, real + dt / 3)
    if any(t < c <= t2 for c in CORTES): return revelar(_cruda(t), t)
    b = _cruda(t2); a = _cruda(t); return revelar((a + b) / 2, t)


t0 = time.time()
if o.tramo:
    for i in range(*o.tramo):
        if i / o.fps <= recetas.duracion_real(e): guardar(fotograma(i / o.fps, 1 / o.fps), os.path.join(o.salida, f"f_{i:04d}.png"))
else:
    ts = [float(x) for x in o.tiempos.split(",")] if o.tiempos else [recetas.duracion_real(e) * (i + .5) / (o.hoja or 12) for i in range(o.hoja or 12)]
    fi = [fotograma(t) for t in ts]; c = min(o.columnas, len(fi)); fi += [np.zeros_like(fi[0])] * (-len(fi) % c)
    guardar(np.concatenate([np.concatenate(fi[i:i + c], 1) for i in range(0, len(fi), c)]), os.path.join(o.salida, o.nombre + ".png")); print("TIEMPOS", [round(t, 2) for t in ts])
print("HECHO", round(time.time() - t0, 1), "s")
