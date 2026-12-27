"""Diseña el sonido de un efecto a partir de su propio guion: python3 sonido.py efecto.json --salida DIR [--video V.mp4] [--lufs -14]
Todo es síntesis (numpy): ni grabaciones ni bancos de terceros. Cada capa visual tiene su sonido, colocado en el tiempo real
(contando las pausas) y en su lado del estéreo. Como quien lo hace no puede oírlo, se mide: volumen, pico y sincronía."""
import argparse, json, math, os, re, subprocess, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recetas

F = 48000
g = np.random.default_rng(5)
T = lambda d: np.arange(int(d * F)) / F
suave = lambda x: (lambda c: c * c * (3 - 2 * c))(np.clip(x, 0, 1))
def env(n, ataque, caida): t = np.arange(n) / F; return np.clip(t / max(ataque, 1e-4), 0, 1) * np.exp(-np.clip(t - ataque, 0, None) / caida)
def fft_filtro(x, f): X = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / F); return np.fft.irfft(X * f(np.maximum(fr, 1)), len(x))
def banda(x, c, oct=1.0): return fft_filtro(x, lambda f: np.exp(-(np.log2(f / c) / oct) ** 2 * 1.4))
def grave(x, c): return fft_filtro(x, lambda f: 1 / np.sqrt(1 + (f / c) ** 6))
def agudo(x, c): return fft_filtro(x, lambda f: 1 / np.sqrt(1 + (c / f) ** 6))
def rosa(n): return fft_filtro(g.normal(size=n), lambda f: 1 / np.sqrt(f)) * 22
def barrido(n, f0, f1, curva=1.0): u = np.linspace(0, 1, n) ** curva; f = f0 * (f1 / f0) ** u; return np.sin(2 * np.pi * np.cumsum(f) / F)
def soplo(d, f0, f1, oct=.8, *, muestras=None):
    """Ruido cuyo color se desplaza: tres bandas que se van relevando."""
    n = int(d * F) if muestras is None else muestras
    r = rosa(n); u = np.linspace(0, 1, n); o = 0
    for k in range(6): c = k / 5; o = o + banda(r, f0 * (f1 / f0) ** c, oct) * np.clip(1 - np.abs(u - c) * 5, 0, 1)
    return o
def sat(x, k): return np.tanh(x * k) / np.tanh(k)


def impacto(p=1.0, tono=1.0):
    n = int((1.1 + .7 * p) * F); t = np.arange(n) / F; sub = barrido(n, 135 * tono, 34 * tono, .32) * env(n, .002, .30 + .22 * p); cuerpo = banda(rosa(n), 190 * tono, 1.2) * env(n, .001, .13); crujido = sat(banda(g.normal(size=n), 1500, 1.4) * env(n, .0004, .045), 3); chasq = agudo(g.normal(size=n), 3800) * env(n, .0002, .010)
    return sat(sub * 1.15 + cuerpo * .55 + crujido * .42 * p + chasq * .30, 1.6) * (.55 + .45 * p)
def golpe(p=.6): n = int(.42 * F); return sat(barrido(n, 210, 58, .4) * env(n, .001, .09) + banda(g.normal(size=n), 900, 1.2) * env(n, .0004, .035) * .7 + agudo(g.normal(size=n), 3000) * env(n, .0002, .008) * .4, 2) * p
def onda(d): n = int((d + .5) * F); return soplo(d + .5, 1400, 160) * env(n, .03, d * .45) * .8
def estela(d=.32, f0=500, f1=2600): n = int(d * F); return soplo(d, f0, f1, .7) * np.sin(np.linspace(0, np.pi, n)) ** 1.6
def subida(d): n = int(d * F); u = np.linspace(0, 1, n); return (soplo(d, 240, 5200, .7) * .7 + sum(barrido(n, f, f * 3.0, 1.6) for f in (110, 165, 221)) * .10) * u ** 2.2 * np.clip((1 - u) * 30, 0, 1)
def rugido(d, f=62): n = int(d * F); t = np.arange(n) / F; s = sum(np.sin(2 * np.pi * f * k * t * (1 + .002 * k) + k) / k for k in range(1, 9)); return (sat(grave(s, 900) * .5 + banda(rosa(n), 420, 1.5) * .8 * (1 + .35 * np.sin(2 * np.pi * 13 * t)), 1.5) + agudo(rosa(n), 3500) * .22) * np.clip(t / .05, 0, 1) * np.clip((d - t) / .35, 0, 1) * .62
def zumbido(d, f0=70, f1=210): n = int(d * F); t = np.arange(n) / F; return (barrido(n, f0, f1) + .5 * barrido(n, f0 * 1.503, f1 * 1.503) + banda(g.normal(size=n), 2400, .8) * .25) * (.7 + .3 * np.sin(2 * np.pi * (6 + 14 * t / d) * t)) * (t / d) ** 1.4 * np.clip((d - t) / .03, 0, 1) * .5
def chispas(d, n_=60): n = int(d * F); o = np.zeros(n); return _granos(o, n_, lambda: (lambda m: banda(g.normal(size=m), g.uniform(2500, 8500), .5) * env(m, .0003, g.uniform(.004, .02)))(int(.05 * F)), lambda: g.uniform(0, 1) ** 2.2) * .55
def _granos(o, k, hace, cuando):
    for _ in range(int(k)): s = hace(); i = int(cuando() * max(1, len(o) - len(s))); o[i:i + len(s)] += s[:len(o) - i] * g.uniform(.3, 1)
    return o
ESCALA = [1, 9 / 8, 5 / 4, 3 / 2, 5 / 3]
def cristales(d, k=90, base=1320): n = int(d * F); return _granos(np.zeros(n), k, lambda: (lambda m, f: np.sin(2 * np.pi * f * np.arange(m) / F) * env(m, .001, g.uniform(.05, .22)) * .5 + np.sin(2 * np.pi * f * 2.76 * np.arange(m) / F) * env(m, .001, .03) * .2)(int(.5 * F), base * ESCALA[g.integers(5)] * 2 ** g.integers(0, 2)), lambda: g.uniform(0, 1)) * .22
def arena(d): n = int(d * F); t = np.arange(n) / F; return (agudo(rosa(n), 2600) * .5 + banda(rosa(n), 900, .9) * .25) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** .7 * (.7 + .3 * np.sin(2 * np.pi * .8 * t)) * .5
def rayo(): n = int(.30 * F); t = np.arange(n) / F; p = np.sign(np.sin(2 * np.pi * (60 + 900 * g.uniform() * np.exp(-t * 20)) * t)); return sat(banda(g.normal(size=n) * (g.uniform(size=n) > .6) + p * .3, g.uniform(1800, 4200), 1.3) * env(n, .0005, .07), 3) * .42
def filo(): n = int(.55 * F); t = np.arange(n) / F; return soplo(.55, 5200, 1300, .6) * env(n, .015, .10) * .9 + sum(np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, d in ((2310, .16), (3720, .11), (5580, .07))) * .07
def campana(f=294, d=3.0): n = int(d * F); t = np.arange(n) / F; return sum(a * np.sin(2 * np.pi * f * r * t + 1.4 * np.exp(-t * 3) * np.sin(2 * np.pi * f * 1.41 * t)) * np.exp(-t / q) for r, a, q in ((1, .5, 1.1), (1.5, .3, .9), (2.0, .25, .7), (2.99, .15, .4), (4.2, .10, .25))) * .5
def coro(d, f=147): n = int(d * F); t = np.arange(n) / F; o = 0; return sum(np.sin(2 * np.pi * f * r * (1 + c) * t + p + .8 * np.sin(2 * np.pi * (4.6 + p) * t) * .3) for r in (1, 1.5, 2, 3) for c, p in ((-.003, 0), (.0025, 1.3))) * .055 * suave(t / .7) * suave((d - t) / .5) * (.85 + .15 * np.sin(2 * np.pi * .7 * t))
def paso(): n = int(.16 * F); return (barrido(n, 120, 55, .5) * env(n, .001, .035) + banda(g.normal(size=n), 700, 1.2) * env(n, .001, .018) * .35) * .33
def derrumbe(d=1.6, k=50): n = int(d * F); return _granos(np.zeros(n), k, lambda: (lambda m: banda(g.normal(size=m), g.uniform(180, 1400), .7) * env(m, .001, g.uniform(.02, .07)))(int(.2 * F)), lambda: g.uniform(0, 1) ** 1.6) * .8 + grave(rosa(n), 120) * env(n, .02, .5) * .6
def fuego(d): n = int(d * F); t = np.arange(n) / F; return (banda(rosa(n), 330, 1.3) * .5 * (1 + .4 * np.sin(2 * np.pi * 7 * t + 2 * np.sin(2 * np.pi * 1.7 * t))) + chispas(d, 26 * d) * .5) * suave(t / .5) * suave((d - t) / .5) * .5


def brote(alto, tono):
    """La roca cede primero y las agujas suben de tono al abrirse en abanico."""
    n = int(.55 * F)
    f = 810 * tono * (5 / max(1, alto)) ** .4
    piedra = banda(rosa(n), 260 * tono, 1.3) * env(n, .003, .075)
    cristal = sum(barrido(n, f * r, 2.4 * f * r, .6) for r in (1, 1.71, 2.63))
    return piedra + cristal * .13 * env(n, .046, .105) + chispas(.55, 14) * .55


def esquirlas(n, tono):
    """Fractura seca y cola de fragmentos cada vez más separados."""
    t = T(1.35)
    grieta = banda(g.normal(size=len(t)), 3100 * tono, 1.2) * env(len(t), .0004, .037)
    def fragmento():
        u = T(.31)
        f = g.uniform(1450, 4900) * tono
        return np.sin(2 * np.pi * f * u) * env(len(u), .0005, g.uniform(.012, .065))
    cola = _granos(np.zeros_like(t), min(64, n * 2), fragmento, lambda: g.random() ** 2.5)
    return grieta + .22 * cola


# Frecuencia inicial y final del cuerpo, caída, centro del chasquido, roce y duración de la reacción.
PERFILES = {
    "puño": (235, 74, .068, 1850, 1100, .18),
    "patada": (175, 51, .115, 860, 630, .26),
    "bloqueo": (365, 148, .042, 3200, 1950, .13),
    "remate": (205, 39, .190, 1320, 710, .32),
    "maza": (124, 32, .195, 660, 440, .33),
    "espadon": (345, 104, .085, 2600, 1550, .21),
    "guadana": (280, 90, .10, 2900, 1850, .22),
    "metal": (410, 145, .046, 3800, 2150, .16),
}
GOLPES = {"impacto", "golpe", *PERFILES}


def contacto(tipo, fuerza, tono):
    """Cuerpo y ataque comunes con resonancias específicas del material golpeado."""
    ini, fin, cola, centro, _, _ = PERFILES[tipo]
    n = int(F * cola * 7)
    t = np.arange(n) / F
    cuerpo = barrido(n, ini * tono, fin * tono, .23) * env(n, .001, cola)
    piel = banda(rosa(n), centro * tono, 1.15) * env(n, .0003, .021)
    seco = agudo(g.normal(size=n), 3400 * tono) * env(n, .0002, .007)
    golpe_ = cuerpo + .85 * piel + .36 * seco
    if tipo == "maza":
        golpe_ += .65 * banda(rosa(n), 130 * tono, .9) * env(n, .006, .14)
    elif tipo in ("metal", "espadon", "guadana"):
        # Modos inarmónicos del acero. En el cruce resuenan las dos armas.
        cruce = tipo == "metal"
        t = T(.96)
        golpe_ = np.pad(golpe_, (0, len(t) - n))
        for f, amp, caida in ((710, .36, .16), (1730, .31, .19), (3190, .24, .12), (5340, .15, .076)):
            for r in ((1, 1.39) if cruce else (1,)):
                fase = 2 * np.pi * f * tono * r * t
                golpe_ += amp * np.sin(fase) * env(len(t), .0006, caida * (1 if cruce else .56))
    elif tipo == "bloqueo":
        golpe_ += .60 * banda(rosa(n), 2300, 1.3) * env(n, .009, .014)
    elif tipo == "remate":
        golpe_ += .52 * np.sin(2 * np.pi * 49 * tono * t) * env(n, .006, .22)
    elif tipo == "patada":
        golpe_ += .5 * banda(rosa(n), 320 * tono, .9) * env(n, .002, .055)
    return sat(golpe_, 1.85) * (.58 + .53 * fuerza)


def reaccion(tipo, tono, en_suelo):
    _, _, _, _, roce, dur = PERFILES[tipo]
    n = int(dur * F)
    u = np.linspace(0, 1, n)
    ropa = soplo(dur, 2.5 * roce * tono, roce * .52 * tono, 1.15)
    x = ropa * env(n, .012, dur * .28)
    if en_suelo:
        arrastre = banda(rosa(n), 470 * tono, 1.3) * g.uniform(.35, 1, n)
        x += .65 * arrastre * np.sin(np.pi * u) ** 2
    return x * suave((1 - u) * 9)


def acciones(e):
    """Agrupa los rastros que chocan a la vez. El destello fija el contacto dentro del arco."""
    destellos = [c for c in e["capas"] if c["tipo"] == "destello" and not c.get("sin_contacto")]
    grupos = {}
    for c in e["capas"]:
        if c["tipo"] != "rastro":
            continue
        a, b = c["t"]
        previsto = a + (b - a) * 10 / 17
        luz = min((d for d in destellos if a <= d["t"] <= b),
                  key=lambda d: abs(d["t"] - previsto), default=None)
        t = luz["t"] if luz else previsto
        grupos.setdefault(t, (luz, []))[1].append(c)
    return grupos


ARMAS = {"maza", "espadon", "guadana"}


def arma_manual(e, c):
    """Destellos sin rastro. Dos claves armadas simultáneas indican un cruce en altura."""
    if not c.get("sin_contacto") or not c.get("pos"):
        return None
    claves = [(a["arma"], p) for a in e["actores"] if a.get("arma") in ARMAS
              for t, p in a["poses"] if abs(t - c["t"]) < .001]
    if c["pos"][2] > 1.2:
        return "metal" if len(claves) >= 2 else None
    for arma, pose in claves:
        if "cod" in pose and recetas.punto(pose, "arma")[2] < 1:
            return arma
    return None


def clase_golpe(e, t, rastros, fuerza, luz=None):
    atacan = {r["de"][0] for r in rastros}
    diestra = {r["de"][0] for r in rastros if r["de"][1] in ("abd", "bd", "arma")}
    armas = []
    for actor in e["actores"]:
        if actor["id"] not in diestra or actor.get("arma") not in ARMAS:
            continue
        # Un directo y un barrido comparten «abd». Distinguirlos por el punto de contacto.
        if luz and luz.get("pos") and actor["poses"]:
            _, p = min(actor["poses"], key=lambda k: abs(k[0] - t))
            if "cod" in p and math.dist(recetas.punto(p, "abd"), luz["pos"]) < math.dist(recetas.punto(p, "arma"), luz["pos"]):
                continue
        armas.append(actor["arma"])
    if armas:
        return "metal" if len(armas) > 1 else armas[0]
    bloqueo = recetas.ART["bloqueo"]
    for actor in e["actores"]:
        if actor["id"] in atacan:
            continue
        _, pose = min(actor["poses"], key=lambda k: abs(k[0] - t))
        if all(pose.get(k) == bloqueo[k] for k in ("cod", "bi", "bd")):
            return "bloqueo"
    if fuerza >= 1:
        return "remate"
    return "patada" if any(r["de"][1].startswith("p") for r in rastros) else "puño"


def lista(e):
    """La hoja de golpes: (segundo real, nombre, señal, ganancia dB, lado -1..1, envío a sala)."""
    pausas = sorted(e["pausas"], reverse=True)

    def real(t):
        # Deshacer cada tramo de reloj en orden inverso, también dentro de la pausa.
        for p, d in pausas:
            if t > p:
                t += min(d, (t - p) / .06) * .94
        return t
    L = []; cam = e["camara"]; lado = lambda c: max(-.8, min(.8, ((c.get("pos") or [0])[0] - min(cam, key=lambda k: abs(k[0] - (c["t"][0] if isinstance(c.get("t"), (list, tuple)) else c.get("t", 0))))[2][0]) / 12))
    pon = lambda t, n, s, db, p=0, sala=.25: L.append((max(0, real(t)), n, s, db, p, sala))
    choques = acciones(e)
    for t, (luz, rastros) in sorted(choques.items()):
        c = luz or rastros[0]
        fuerza = c.get("fuerza", .65)
        tipo = clase_golpe(e, t, rastros, fuerza, luz)
        tono = c.get("tono", 1) * g.uniform(.91, 1.09)
        v = 20 * math.log10(max(.00001, c.get("vol", 1)))
        p = lado(c)
        i = round(real(t) * F)
        for r in rastros:
            # La última muestra del aire queda inmediatamente antes del contacto, sin cola de sala.
            inicio = max(0, round(real(r["t"][0]) * F))
            n = i - inicio
            if n < 2:
                continue
            pie = r["de"][1].startswith("p")
            centro = 205 if pie else 420
            if tipo in ARMAS:
                centro = 155 if tipo == "maza" else 790
            f = centro * tono * (r.get("tono", 1) if luz else 1)
            aire = soplo(n / F, f, f * (5 if pie else 6.5), 1.05, muestras=n)
            u = np.linspace(0, 1, n)
            aire *= u ** 1.4 * suave((1 - u) * 14)
            pan = -.16 if r["de"][1].endswith("i") else .16
            nivel = 20 * math.log10(max(.00001, r.get("vol", 1))) if luz else 0
            L.append((inicio / F, "aire", aire, -5 + v + nivel, p + pan, 0))
        L.append((i / F, tipo, contacto(tipo, fuerza, tono), v, p, .14))
        suelo = (c.get("pos") or (0, 0, 0))[2] < 5
        pon(t + .042, "reacción", reaccion(tipo, tono, suelo), -8 + v, p, .18)
    roturas = {}
    for c in e["capas"]:
        k, t = c["tipo"], c.get("t"); a, b = t[:2] if isinstance(t, (list, tuple)) else (t, t); p = lado(c); v = 20 * math.log10(max(.05, c.get("vol", 1.0)))
        if k == "destello" and a in choques and choques[a][0] is c: continue
        if k == "cristales":
            n, tono, volumen = c.get("n", 26), c.get("tono", 1), c.get("vol", 1)
            if n <= 0 or volumen <= 0: continue
            pon(a, "brote", brote(c.get("alto", 5), tono), -7 + 20 * math.log10(volumen), p, .2)
            if c.get("rompe") is not None:
                roturas.setdefault(c["rompe"], []).append((n, tono, volumen, p))
            continue
        if k == "destello" and (arma := arma_manual(e, c)):
            pon(a, arma, contacto(arma, c["fuerza"], c.get("tono", 1) * g.uniform(.95, 1.05)), v, p, .32)
            continue
        if k == "destello": pon(a, "impacto" if c["fuerza"] >= .8 else "golpe", impacto(min(1.3, c["fuerza"]), c.get("tono", 1)) if c["fuerza"] >= .8 else golpe(.5 + c["fuerza"]), (-1 if c["fuerza"] >= .8 else -5) + v, p, .35)
        elif k == "onda": pon(a, "onda", onda(c["dura"]), -13 + v, p, .4)
        elif k in ("columna", "haz"): pon(a, "rugido", rugido(b - a + .3, 55 if k == "columna" else 74), -7 + v, p, .3)
        elif k == "absorber": pon(a, "subida", subida(b - a), -9 + v, p, .3)
        elif k == "chispas": pon(a, "chispas", chispas(c["vida"] + .3, min(90, c["n"] / 3)), -13 + v, p, .3)
        elif k == "rayos": [pon(q, "rayo", rayo(), -15 + v, g.uniform(-.6, .6), .3) for q in np.arange(a, b, .16) if g.uniform() < .7]
        elif k == "tajo": pon(a, "filo", filo(), -5 + v, p, .35)
        elif k == "esfera": pon(a, "zumbido", zumbido(b - a), -9 + v, p, .2)
        elif k == "aura": pon(a, "aura", fuego(b - a), -15 + v, p, .2)
        elif k == "sello" and not c.get("suelo"): pon(a, "campana", campana(294, 3.2), -8 + v, p, .5); pon(a, "coro", coro(b - a), -7 + v, p, .5); [pon(a + q, "campana corta", campana(f, 1.6), -15 + v, w, .5) for q, f, w in ((.22, 441, -.4), (.42, 588, .4))]
        elif k == "escudo": pon(a, "escudo", zumbido(.6, 90, 260), -10 + v, p, .3); [pon(q[0], "golpe", golpe(.7), -8 + v, p, .4) for q in c.get("golpes", [])]
        elif k == "cintas": [pon(q, "cinta", estela(.7, 700, 2400), -17 + v, .7 * math.sin(q * 2.3), .4) for q in np.arange(a, b - .4, .55)]
        elif k == "glifos": pon(a, "cristales", cristales(b - a, 16 * (b - a), 880), -13 + v, 0, .5)
        elif k == "copos" and c["n"] > 500: pon(a, "arena", arena(min(3.5, b - a + 1)), -17 + v, p, .3)
        elif k == "escombros": pon(a, "derrumbe", derrumbe(1.7, c["n"] * .7), -10 + v, p, .25)
        elif k == "humo": pon(a, "humo", onda(.8), -16 + v, p, .3)
        elif k == "estela": pon(a, "estela", estela(max(.22, b - a + .1), 400, 2200), -9 + v, p, .2)
        elif k == "fondo" and c["clase"] != "ninguno": pon(a, "astro", coro(max(2.5, b - a + 2.5), 55) * 2, -9 + v, 0, .5)
    # Las vetas que se rompen juntas comparten el ataque. Ponderar por número de agujas.
    for t, vetas in roturas.items():
        n = sum(q[0] for q in vetas)
        tono, vol, pan = (sum(q[0] * q[i] for q in vetas) / n for i in (1, 2, 3))
        pon(t, "esquirlas", esquirlas(n, tono), -2 + 20 * math.log10(vol), pan, .36)
    for A in e["actores"]:
        for (t0, q0), (t1, q1) in zip(A["poses"], A["poses"][1:]):
            if any(r["de"][0] == A["id"] and r["t"][0] < t1 and t0 < t
                   for t, (_, rastros) in choques.items() for r in rastros):
                continue
            if q1 != q0 and abs(q1["pi"][0] - q0["pi"][0]) > 40 and q1["pos"][2] < 3.1 and q0["pos"][2] < 3.1 and .3 < t1 - t0 < .7: pon(t1 - .06, "paso", paso(), -4, 0, .2)
            elif t1 - t0 < .3 and q1 != q0 and math.dist(q0["pos"], q1["pos"]) > 1.2: pon(t0, "estela", estela(t1 - t0 + .12), -9, 0, .2)
        if "celdas" in A:
            c = A["celdas"]; a, b = c["fin"]; pon(c["contacto"], "grietas", chispas(1.8, 85) * 1.0 + cristales(1.8, 30, 660), -8, 0, .4)
            if c["modo"] == "desintegrar": pon(a, "arena", arena(b - a + 1.2), -9, .25, .35); pon(a, "cristales", cristales(b - a + .8, 20 * (b - a), 1040), -10, .2, .5)
            else: pon(a, "rotura", derrumbe(1.0, 40) + cristales(1.0, 34, 1500), -7, 0, .35)
    return L


def mezclar(e, lufs):
    n = int((recetas.duracion_real(e) + .1) * F); seco, sala = np.zeros((n, 2)), np.zeros((n, 2)); L = lista(e)
    for t, nom, s, db, p, en in L:
        i = round(t * F); s = np.asarray(s)[:max(0, n - i)] * 10 ** (db / 20); q = (p + 1) * np.pi / 4; st = np.stack([s * np.cos(q), s * np.sin(q)], 1) * 1.414; seco[i:i + len(s)] += st; sala[i:i + len(s)] += st * en
    m = int(1.9 * F); t = np.arange(m) / F; N = 1 << int(np.ceil(np.log2(n + m))); hu = []
    for c in (0, 1): ir = grave(g.normal(size=m), 5200) * np.exp(-t / .42) * np.clip(t / .012, 0, 1); ir /= np.sqrt((ir ** 2).sum()); hu.append(np.fft.irfft(np.fft.rfft(sala[:, c], N) * np.fft.rfft(ir, N), N)[:n])
    x = seco + np.stack(hu, 1) * 1.1; amb = grave(rosa(n), 160) * .012; x += amb[:, None]; x *= np.minimum(1, np.minimum(np.arange(n) / (.02 * F), (n - np.arange(n)) / (.35 * F)))[:, None]
    # Atenúa los 20 ms previos para dar contraste al contacto.
    for t, nom, *_ in L:
        if nom in GOLPES:
            i = round(t * F)
            k = min(i, int(.02 * F))
            if i <= len(x):
                x[i - k:i] *= np.linspace(1, .25, k)[:, None]
    return x, L


def medir(r):
    o = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", r, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; r_ = o[o.rindex("Summary"):]; return float(re.search(r"I:\s+(-?[\d.]+)", r_).group(1)), float(re.search(r"Peak:\s+(-?[\d.]+)", r_).group(1))


def guardar(x, r):
    with wave.open(r, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(F); w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def limitar(x, techo=.84):
    """Limitador con anticipación: sujeta los picos sin recortar la onda."""
    p = np.abs(x).max(1); k = int(.004 * F); q = np.array([p[i:i + 64].max() for i in range(0, len(p), 64)]); q = np.maximum.reduce([np.roll(q, j) for j in range(-4, 3)]); ga = np.minimum(1, techo / np.maximum(q, 1e-6)); s = np.empty_like(ga); v = 1.0
    for i, a in enumerate(ga): v = min(a, v + (1 - v) * .035); s[i] = v
    return x * np.interp(np.arange(len(p)), np.arange(len(s)) * 64, s)[:, None]


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("spec"); a.add_argument("--salida", required=True); a.add_argument("--video"); a.add_argument("--lufs", type=float, default=-14); o = a.parse_args(); e = recetas.montar(json.load(open(o.spec))); os.makedirs(o.salida, exist_ok=True); r = os.path.join(o.salida, e["nombre"] + ".wav"); x, L = mezclar(e, o.lufs); x /= np.abs(x).max(); ga = 1.0
    techo = .82
    for _ in range(12):
        y = limitar(x * ga, techo); guardar(y, r); I, tp = medir(r)
        if tp >= -1:
            techo *= 10 ** ((-1.3 - tp) / 20)
        elif abs(I - o.lufs) < .05:
            break
        ga *= 10 ** ((o.lufs - I) / 20)
    # sincronía: en cada golpe la energía tiene que saltar dentro de un fotograma (1/30 s)
    m = np.abs(y).max(1)
    h = 240
    E = np.sqrt((m[:len(m) // h * h].reshape(-1, h) ** 2).mean(axis=1))
    mal, errores = [], []
    for t, nombre, *_ in L:
        if nombre not in GOLPES:
            continue
        i = int(t * F / h)
        a = max(0, i - 12)
        d = np.diff(E[a:i + 13])
        if not len(d) or d.max() <= 0:
            mal.append((nombre, round(t, 3), "sin ataque medible"))
            continue
        j = (a + int(np.argmax(d)) + 1) * h / F - t
        errores.append(abs(j))
        if abs(j) > 1 / 30:
            mal.append((nombre, round(t, 3), round(j, 3)))
    cu = {}
    for q in L: cu[q[1]] = cu.get(q[1], 0) + 1
    json.dump([dict(t=round(q[0], 3), sonido=q[1], db=q[3], lado=round(q[4], 2)) for q in sorted(L, key=lambda q: q[0])], open(os.path.join(o.salida, "golpes.json"), "w"), indent=0, ensure_ascii=False)
    print(f"SONIDO {len(L)} capas {cu}\nMEDIDO {I:.1f} LUFS, pico {tp:.1f} dBTP, golpes fuera de fotograma: {mal or 'ninguno'}")
    print(f"Golpes medidos {len(errores)}, desfase máximo {1000 * max(errores, default=0):.1f} ms")
    if tp >= -1 or abs(I - o.lufs) >= .1 or mal:
        raise SystemExit("La mezcla no cumple los límites de pico, sonoridad o sincronía")
    if o.video: s = o.video[:-4] + "_sonido.mp4"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", o.video, "-i", r, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", s], check=True); os.replace(s, o.video); print("VÍDEO CON SONIDO", o.video)
