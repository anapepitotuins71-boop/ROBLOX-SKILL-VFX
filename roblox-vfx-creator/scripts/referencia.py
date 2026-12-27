"""Réplica a partir de un vídeo o imagen. Python normal con numpy, Pillow y ffmpeg (no hace falta Blender).

  referencia.py analizar ENTRADA --salida DIR [--n 12]
      -> hojas de fotogramas con su tiempo, zonas ampliadas, datos.json (cortes, destellos, movimiento, paletas) y detalles.md
  referencia.py comparar ORIGINAL RENDER --salida DIR [--nombre x]
      -> lámina original | render | diferencias, con las peores zonas ampliadas, y notas de parecido
  referencia.py fotograma VIDEO SEGUNDO SALIDA.png
"""
import argparse, json, math, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

VID = (".mp4", ".mov", ".webm", ".mkv", ".avi", ".gif", ".m4v")


def sh(*c): return subprocess.run(c, capture_output=True, text=True, check=True)


def saca(v, t, r):
    sh("ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, t):.3f}", "-i", v, "-frames:v", "1", r)
    if not os.path.exists(r): raise SystemExit(f"No hay fotograma en {t:.2f} s de {v}")
    return Image.open(r).convert("RGB")


def letra(n):
    try: return ImageFont.load_default(n)
    except TypeError: return ImageFont.load_default()


def rotula(im, txt):
    d = ImageDraw.Draw(im); f = letra(max(12, im.width // 32)); b = d.textbbox((6, 4), txt, font=f)
    d.rectangle((b[0] - 4, b[1] - 3, b[2] + 4, b[3] + 3), fill=(0, 0, 0)); d.text((6, 4), txt, font=f, fill=(255, 220, 0)); return im


def lamina(ims, col, r, ancho):
    a = ancho // col; ims = [i.resize((a, round(i.height * a / i.width)), Image.LANCZOS) for i in ims]; h = max(i.height for i in ims)
    L = Image.new("RGB", (a * col, h * math.ceil(len(ims) / col)))
    for k, i in enumerate(ims): L.paste(i, (k % col * a, k // col * h))
    L.save(r, quality=92)


def paleta(im, n=8):
    q = im.resize((160, max(1, 160 * im.height // im.width))).quantize(n, method=Image.Quantize.MEDIANCUT, kmeans=3); p = q.getpalette(); t = q.width * q.height
    return [dict(hex="#%02x%02x%02x" % tuple(p[i * 3:i * 3 + 3]), parte=round(c / t, 3)) for c, i in sorted(q.getcolors(), reverse=True)]


def analizar(o):
    os.makedirs(o.salida, exist_ok=True); J = lambda *x: os.path.join(o.salida, *x); os.makedirs(J("claves"), exist_ok=True)
    D = dict(entrada=os.path.abspath(o.entrada))
    if o.entrada.lower().endswith(VID):
        m = json.loads(sh("ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,avg_frame_rate:format=duration", "-of", "json", o.entrada).stdout)
        s = m["streams"][0]; a, b = map(float, s["avg_frame_rate"].split("/")); fps = a / b if b else 25.0; dur = float(m["format"]["duration"]); D.update(tipo="video", ancho=s["width"], alto=s["height"], fps=round(fps, 3), duracion=round(dur, 3))
        # curva completa a baja resolución: cortes, destellos y picos de movimiento con precisión de fotograma
        w, h = 96, 54; q = min(fps, 30); raw = subprocess.run(["ffmpeg", "-v", "error", "-i", o.entrada, "-vf", f"fps={q},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        F = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3).astype(np.float32) / 255; luz = F.mean((1, 2, 3)); mov = np.r_[0, np.abs(np.diff(F, axis=0)).mean((1, 2, 3))]
        hist = np.stack([np.histogram(f, 32, (0, 1))[0] / f.size for f in F]); dh = np.r_[0, np.abs(np.diff(hist, axis=0)).sum(1)]; med = np.array([np.median(mov[max(0, i - 8):i + 9]) for i in range(len(mov))])
        cor = [i for i in range(1, len(mov)) if mov[i] > max(.05, 4 * med[i]) and dh[i] > .25 and mov[i] >= mov[max(0, i - 3):i + 4].max()]
        IB = lambda i: hist[max(0, min(len(hist) - 1, i))]
        base = np.array([np.median(luz[max(0, i - 12):i + 13]) for i in range(len(luz))]); des = [i for i in range(1, len(luz) - 1) if luz[i] - base[i] > .06 and luz[i] >= luz[max(0, i - 5):i + 6].max()]
        cor = [i for i in cor if not any(0 <= i - j <= .2 * q and np.abs(IB(i + 1) - IB(j - 4)).sum() < .25 for j in des)]  # el final de un destello no es un corte
        D.update(cortes=[round(i / q, 2) for i in cor], destellos=[dict(t=round(i / q, 2), sube=round(float(luz[i] - base[i]), 3)) for i in des],
                 curva=[dict(t=round(i / q, 2), luz=round(float(luz[i]), 3), mov=round(float(mov[i]), 4)) for i in range(0, len(luz), max(1, int(q / 6)))])
        L = [0] + [i / q for i in cor] + [dur]; ts = {round(x, 2) for a, b in zip(L, L[1:]) for x in (a + .05, (a + b) / 2, b - .08)} | {round(i / q, 2) for i in des} | {round(dur * (i + .5) / o.n, 2) for i in range(o.n)}
        ts = sorted(t for t in ts if 0 <= t <= dur - 1.6 / fps); lim = []
        for t in ts:
            if not lim or t - lim[-1] > min(.25, dur / 60): lim.append(t)
        ims = [(t, saca(o.entrada, t, J("claves", f"t{t:07.2f}.png"))) for t in lim]
    else:
        im = Image.open(o.entrada).convert("RGB"); im.save(J("claves", "t0000.00.png")); D.update(tipo="imagen", ancho=im.width, alto=im.height); ims = [(0.0, im)]
    D["claves"] = [dict(t=t, paleta=paleta(i)) for t, i in ims]
    if len(ims) > 1:
        for k in range(0, len(ims), 12): lamina([rotula(i.copy(), f"{t:.2f} s") for t, i in ims[k:k + 12]], 3, J(f"hoja_{k // 12 + 1}.jpg"), 1500)
    # zonas ampliadas: los detalles pequeños se pierden mirando solo el fotograma entero
    elegidas = ims if len(ims) <= 4 else [ims[round(i * (len(ims) - 1) / 3)] for i in range(4)]
    for t, i in elegidas:
        c, f = 3, 2 if i.width >= i.height else 3; z = []
        for y in range(f):
            for x in range(c):
                k = i.crop((i.width * x // c, i.height * y // f, i.width * (x + 1) // c, i.height * (y + 1) // f)); z.append(rotula(k.resize((k.width * 520 // k.width, k.height * 520 // k.width), Image.LANCZOS), f"{'ABC'[y]}{x + 1}"))
        lamina(z, c, J(f"zonas_{t:07.2f}.jpg"), 1560)
    json.dump(D, open(J("datos.json"), "w"), indent=1, ensure_ascii=False)
    if not os.path.exists(J("detalles.md")):
        open(J("detalles.md"), "w").write("# Inventario de detalles\n\nUna fila por detalle visible, empezando por lo grande y acabando por lo mínimo (juntas, bordes, reflejos, partículas sueltas, texto).\nEstado: falta · parecido · igual · imposible (con el motivo).\n\n| # | Zona / tiempo | Detalle exacto (forma, tamaño relativo, color, movimiento) | Cómo se hace | Estado |\n|---|---|---|---|---|\n")
    print(json.dumps({k: v for k, v in D.items() if k not in ("curva", "claves")}, ensure_ascii=False)); print("Mira:", ", ".join(sorted(f for f in os.listdir(o.salida) if f.endswith(".jpg"))))


def _media(x, r):
    for e in (0, 1):
        p = [(0, 0)] * x.ndim; p[e] = (r + 1, r); c = np.cumsum(np.pad(x, p, mode="edge"), e, dtype=np.float64); n = x.shape[e]; x = (np.take(c, range(2 * r + 1, 2 * r + 1 + n), e) - np.take(c, range(n), e)) / (2 * r + 1)
    return x


def _ssim(a, b, r=4):
    ma, mb = _media(a, r), _media(b, r); va, vb, co = _media(a * a, r) - ma ** 2, _media(b * b, r) - mb ** 2, _media(a * b, r) - ma * mb
    return ((2 * ma * mb + 1e-4) * (2 * co + 9e-4)) / ((ma ** 2 + mb ** 2 + 1e-4) * (va + vb + 9e-4))


def medir(A, B):
    """Notas 0-100 por separado: un solo número escondería qué falla."""
    a, b = np.asarray(A, np.float32) / 255, np.asarray(B, np.float32) / 255; ga, gb = a.mean(2), b.mean(2); est = _ssim(ga, gb); d = np.abs(_media(a, 6) - _media(b, 6)).mean(2)
    bo = lambda g: np.hypot(*np.gradient(g)); ea, eb = _media(bo(ga), 5), _media(bo(gb), 5); det = 1 - np.abs(ea - eb) / (ea + eb + .012)
    mapa = (1 - np.clip(est, 0, 1)) * .4 + np.clip(d * 5, 0, 1) * .35 + (1 - det) * .25
    n = dict(estructura=np.clip(est, 0, 1).mean() * 100, color=(1 - np.clip(d * 4, 0, 1)).mean() * 100, detalle=det.mean() * 100); n["total"] = n["estructura"] * .4 + n["color"] * .3 + n["detalle"] * .3
    n["cantidad_detalle"] = float(eb.mean() / (ea.mean() + 1e-6) * 100)
    return {k: round(float(v), 1) for k, v in n.items()}, mapa


def comparar(o):
    os.makedirs(o.salida, exist_ok=True); A = Image.open(o.original).convert("RGB"); B = Image.open(o.render).convert("RGB"); W = 800; H = round(W * A.height / A.width); A2 = A.resize((W, H), Image.LANCZOS)
    e = max(W / B.width, H / B.height); B2 = B.resize((round(B.width * e), round(B.height * e)), Image.LANCZOS); x, y = (B2.width - W) // 2, (B2.height - H) // 2; B2 = B2.crop((x, y, x + W, y + H))
    n, m = medir(A2, B2); ca = np.stack([np.clip(m * 2.2, 0, 1), np.clip(m * 2.2 - .8, 0, 1), np.clip(.35 - m, 0, 1)], 2); C = Image.fromarray((ca * 255).astype(np.uint8)); C = Image.blend(A2.convert("L").convert("RGB"), C, .65)
    zx, zy = 6, 4; q = sorted(((m[H * j // zy:H * (j + 1) // zy, W * i // zx:W * (i + 1) // zx].mean(), i, j) for i in range(zx) for j in range(zy)), reverse=True)[:4]
    L = Image.new("RGB", (W * 3, H + 420)); d = ImageDraw.Draw(L)
    for k, (i, t) in enumerate(((A2, "ORIGINAL"), (B2, "RENDER"), (C, "DIFERENCIAS (amarillo = peor)"))): L.paste(rotula(i.copy(), t), (W * k, 0))
    peor = []
    for k, (v, i, j) in enumerate(q):
        caja = (W * i // zx, H * j // zy, W * (i + 1) // zx, H * (j + 1) // zy); w, h = 295, min(410, round(295 * (caja[3] - caja[1]) / (caja[2] - caja[0]))); nom = f"{'ABCD'[j]}{i + 1}"; peor.append(dict(zona=nom, error=round(float(v) * 100, 1)))
        for s, im in enumerate((A2, B2)): L.paste(rotula(im.crop(caja).resize((w, h), Image.LANCZOS), f"{nom} {'orig' if s == 0 else 'render'}"), (k * 600 + s * 298, H + 6))
    L = L.crop((0, 0, W * 3, H + 12 + h)); r = os.path.join(o.salida, o.nombre + ".jpg"); L.save(r, quality=92); n["peores_zonas"] = peor; json.dump(n, open(os.path.join(o.salida, o.nombre + ".json"), "w"), indent=1); print(json.dumps(n, ensure_ascii=False)); print("Mira:", r)


p = argparse.ArgumentParser(); s = p.add_subparsers(dest="c", required=True)
q = s.add_parser("analizar"); q.add_argument("entrada"); q.add_argument("--salida", required=True); q.add_argument("--n", type=int, default=12); q.set_defaults(f=analizar)
q = s.add_parser("comparar"); q.add_argument("original"); q.add_argument("render"); q.add_argument("--salida", required=True); q.add_argument("--nombre", default="comparacion"); q.set_defaults(f=comparar)
q = s.add_parser("fotograma"); q.add_argument("video"); q.add_argument("t", type=float); q.add_argument("destino"); q.set_defaults(f=lambda o: saca(o.video, o.t, o.destino))
if __name__ == "__main__":
    o = p.parse_args(); o.f(o)
