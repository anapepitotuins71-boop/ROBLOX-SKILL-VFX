"""Empezar pegando una imagen o un vídeo:   python3 pegar.py --salida DIR [ARCHIVO] [--para efecto|mapa]
Sin ARCHIVO usa lo que haya en el portapapeles (una imagen copiada o un archivo copiado en el explorador).
Analiza la referencia y deja un borrador (borrador.json) con lo medible: paleta, duración, golpes y cortes.
El borrador es un punto de partida: el diseño se hace nuevo encima."""
import argparse, colorsys, json, os, shutil, subprocess, sys, urllib.parse
import numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
MEDIOS = (".mp4", ".mov", ".webm", ".mkv", ".avi", ".gif", ".m4v", ".png", ".jpg", ".jpeg", ".webp", ".bmp")


def del_portapapeles(d):
    lee = {"wl-paste": (["wl-paste", "-l"], lambda t: ["wl-paste", "-n", "-t", t]), "xclip": (["xclip", "-selection", "clipboard", "-t", "TARGETS", "-o"], lambda t: ["xclip", "-selection", "clipboard", "-t", t, "-o"])}
    h = next((k for k in lee if shutil.which(k)), None)
    if not h: raise SystemExit("No encuentro wl-paste ni xclip: pasa la ruta del archivo.")
    tipos = subprocess.run(lee[h][0], capture_output=True, text=True).stdout.split(); saca = lambda t: subprocess.run(lee[h][1](t), capture_output=True).stdout
    for t in ("text/uri-list", "x-special/gnome-copied-files"):
        if t in tipos:
            for l in saca(t).decode(errors="ignore").splitlines():
                r = urllib.parse.unquote(l.strip().removeprefix("file://"))
                if l.strip().startswith("file://") and r.lower().endswith(MEDIOS) and os.path.isfile(r): return r
    for t, e in (("image/png", "png"), ("image/jpeg", "jpg"), ("image/webp", "webp")):
        if t in tipos: r = os.path.join(d, "pegado." + e); open(r, "wb").write(saca(t)); return r
    if any(t.startswith("text/plain") or t in ("UTF8_STRING", "STRING") for t in tipos):
        x = saca(next(t for t in tipos if t.startswith("text/plain") or t in ("UTF8_STRING", "STRING"))).decode(errors="ignore").strip().strip("'\"")
        if os.path.isfile(os.path.expanduser(x)) and x.lower().endswith(MEDIOS): return os.path.expanduser(x)
        if x.startswith("http"): raise SystemExit("En el portapapeles hay un enlace, no un archivo. Pide el vídeo o la imagen, o ábrelo en el navegador y captura los fotogramas.")
    raise SystemExit("El portapapeles no tiene una imagen ni un vídeo. Copia el archivo en el explorador, copia una imagen o pasa la ruta.")


lin = lambda c: [round(float(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4), 4) for x in c]
HEX = lambda c: "#%02x%02x%02x" % tuple(int(round(max(0, min(1, x)) * 255)) for x in c)


def paleta(px):
    """Colores por su papel: energía = lo más saturado y vivo; segundo = otro tono; entorno = lo oscuro."""
    v = px.max(1); s = (v - px.min(1)) / np.maximum(v, 1e-6); h = np.array([colorsys.rgb_to_hsv(*c)[0] for c in px]); w = (s ** 1.5) * v ** 1.2; H, _ = np.histogram(h, 36, (0, 1), weights=w); H = H + np.roll(H, 1) * .5 + np.roll(H, -1) * .5; a = int(H.argmax()); lej = np.minimum(np.abs(np.arange(36) - a), 36 - np.abs(np.arange(36) - a)); b = int(np.where(lej >= 5, H, 0).argmax())
    def tono(k, q=.85): d = np.abs(h * 36 - k - .5); m = (np.minimum(d, 36 - d) < 1.6) & (s > .25); return np.median(px[m][w[m] >= np.quantile(w[m], q)], 0) if m.sum() > 20 else px[w.argmax()]
    viva = lambda c: np.array(colorsys.hsv_to_rgb(*(lambda q: (q[0], max(q[1], .70), 1.0))(colorsys.rgb_to_hsv(*c)))); osc = np.median(px[v <= np.quantile(v, .25)], 0); e, e2 = viva(tono(a)), viva(tono(b)); return dict(energia=e, segundo=e2 if H[b] > .06 * H[a] else e, oscuro=osc, claro=np.median(px[v >= np.quantile(v, .9)], 0), gris=bool(np.median(s) < .08 and np.quantile(s, .98) < .25))


def franja(im, y0, y1): h = im.shape[0]; return np.median(im[int(h * y0):max(int(h * y0) + 1, int(h * y1))].reshape(-1, 3), 0)


if __name__ == "__main__":
    q = argparse.ArgumentParser(); q.add_argument("archivo", nargs="?"); q.add_argument("--salida", required=True); q.add_argument("--para", choices=("efecto", "mapa"), default="mapa" if "map-builder" in AQUI else "efecto"); o = q.parse_args(); os.makedirs(o.salida, exist_ok=True)
    r = os.path.expanduser(o.archivo) if o.archivo else del_portapapeles(o.salida)
    if not os.path.isfile(r): raise SystemExit(f"No existe {r}")
    d = os.path.join(o.salida, "ref"); x = subprocess.run([sys.executable, os.path.join(AQUI, "referencia.py"), "analizar", r, "--salida", d], capture_output=True, text=True)
    if x.returncode: raise SystemExit("No he podido analizar la referencia: " + x.stderr[-400:])
    D = json.load(open(os.path.join(d, "datos.json"))); C = sorted(os.listdir(os.path.join(d, "claves"))); ims = [np.asarray(Image.open(os.path.join(d, "claves", c)).convert("RGB").resize((160, 90)), np.float32) / 255 for c in C]; P = paleta(np.concatenate([i.reshape(-1, 3) for i in ims]))
    if o.para == "efecto":
        du = D.get("duracion", 6.0); go = [round(k["t"], 2) for k in D.get("destellos", [])]; mov = sorted(D.get("curva", []), key=lambda k: -k["mov"])[:3]
        b = dict(nombre="borrador", receta="CAMBIAR", paleta=dict(base=lin(P["energia"] * .45), brillo=lin(P["energia"]), brillo2=lin(P["segundo"]), luz=lin(P["energia"] * .6 + .4), cielo=lin(P["oscuro"] * .5), halo=lin(P["segundo"] * .8 + .1), metal=.4), final="ninguno", _medido=dict(duracion=round(du, 2), golpes=go, cortes=D.get("cortes", []), mas_movimiento=[k["t"] for k in mov], energia=HEX(P["energia"]), segundo=HEX(P["segundo"])))
    else:
        i = ims[0]; b = dict(nombre="borrador", composicion="CAMBIAR", tema="CAMBIAR", cielo=[lin(franja(i, 0, .10)), lin(franja(i, .28, .42))], niebla=[lin(franja(i, .30, .45)), .0008], _medido=dict(proporcion=round(D["ancho"] / D["alto"], 3), colores=[k["hex"] for k in D["claves"][0]["paleta"]]))
    json.dump(b, open(os.path.join(o.salida, "borrador.json"), "w"), indent=1, ensure_ascii=False); print("REFERENCIA", r); print("MEDIDO", json.dumps(b["_medido"], ensure_ascii=False))
    if P["gris"]: print("AVISO: la referencia casi no tiene color; elige tú la paleta.")
    print("Mira:", ", ".join(os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith(".jpg"))); print("Borrador en", os.path.join(o.salida, "borrador.json"), "· cambia lo que ponga CAMBIAR y diseña una pieza propia encima.")
