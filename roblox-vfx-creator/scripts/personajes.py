"""Personajes en R6: fichas para replicar a cualquiera, conversión de poses a seis piezas y lectura de colores de una imagen.

  python3 personajes.py color IMAGEN x,y [x,y ...]     color medido en esos puntos (#RRGGBB)

La ficha es un JSON (ver references/personajes.md). Todo se modela aquí con piezas propias; no carga mallas ni texturas ajenas."""
import json, math, os, sys

MIEMBRO = {"torso": "torso", "cabeza": "cabeza", "brazo_i": "bi", "brazo_d": "bd", "pierna_i": "pi", "pierna_d": "pd", "brazos": ("bi", "bd"), "piernas": ("pi", "pd")}
CORTO = ("torso", "cabeza", "bi", "bd", "pi", "pd")


def lineal(c):
    """'#RRGGBB' -> lineal. Una lista ya se toma como lineal."""
    if not isinstance(c, str): return tuple(c)
    h = c.lstrip("#"); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v)


def _miembros(m):
    m = MIEMBRO.get(m, m); m = (m,) if isinstance(m, str) else m
    for q in m:
        if q not in CORTO: raise SystemExit(f"Miembro desconocido: {q}. Hay: {', '.join(MIEMBRO)}")
    return m


def _cara(c):
    """Cara plana pegada al frente de la cabeza: ojos, pupilas, cejas y boca."""
    sep, y0, w, h = c.get("separacion", .27), c.get("altura", .04), *c.get("ojo", (.24, .20)); L = []; p = lambda y, z, an, al, col, gi=0, x=.585, g=.07: L.append(("cabeza", "caja", (x, y, z), (g, an, al), (gi, 0, 0), lineal(col), 0))
    for s in (1, -1):
        if c.get("ojos", "#FFFFFF"): p(s * sep, y0, w, h, c.get("ojos", "#FFFFFF"))
        if c.get("iris"): p(s * (sep - .03), y0 - .01, w * .46, h * .92, c["iris"], x=.60)
        if c.get("pupila", "#101014"): p(s * (sep - .03), y0 - .01, w * .22, h * .55, c.get("pupila", "#101014"), x=.615)
        if c.get("cejas"): p(s * sep, y0 + h * .5 + .09, w * 1.35, c.get("grosor_ceja", .075), c["cejas"], s * c.get("enfado", 14), x=.60, g=.09)
    if c.get("boca"): p(0, c.get("altura_boca", -.30), c.get("ancho_boca", .26), .045, c["boca"], c.get("mueca", 0), x=.59)
    return L


def aspecto(f):
    """Ficha -> aspecto que entienden el motor y el exportador."""
    if isinstance(f, str): f = json.load(open(os.path.expanduser(f)))
    cu = f.get("cuerpo", {}); col = {m: (.5, .5, .5) for m in CORTO}
    for k, v in cu.items():
        for m in _miembros(k): col[m] = lineal(v)
    pie = []
    for q in f.get("piezas", []):
        if isinstance(q, dict): q = [q["en"], q["forma"], q.get("pos", [0, 0, 0]), q["tam"], q.get("giro", [0, 0, 0]), q["color"], q.get("luz", 0)]
        en, fo, pos, tam, gi, c, *luz = q
        if fo not in FORMAS and fo not in ("caja", "bulto", "cono", "aro", "luna", "tela"): raise SystemExit(f"Forma desconocida: {fo}. Hay: caja bulto cono aro luna tela {' '.join(FORMAS)}")
        for m in _miembros(en):
            s = -1 if m in ("bd", "pd") and en in ("brazos", "piernas") else 1  # la pareja va en espejo
            pie.append((m, fo, (pos[0], pos[1] * s, pos[2]), tuple(tam), 0 if fo == "tela" else (gi[0] * s, gi[1], gi[2] * s), lineal(c), luz[0] if luz else 0))
    if f.get("cara"): pie += _cara(f["cara"])
    return dict(cuerpo=col, piezas=pie, guante=lineal(f.get("guante", cu.get("brazos", "#808080"))), bota=lineal(f.get("bota", "#333338")))


# ---------------------------------------------------------------- formas propias (se suman a caja, bulto, cono, aro, luna y tela)
def _bm():
    import bmesh
    return bmesh, bmesh.new()


def pua(t):
    """Mechón: pirámide que se curva. t = (ancho, fondo, largo[, curva]). Nace en el origen y crece hacia +Z; la punta cae hacia +X."""
    bmesh, bm = _bm(); a, b, l, cu = (*t, 0.0)[:4]; F = []; n = 6
    for j in range(n):
        u = j / n; k = (1 - u) ** .8; x = cu * u * u * l; F.append([bm.verts.new((x + p * a / 2 * k, q * b / 2 * k, u * l)) for p, q in ((-1, -.6), (-.6, -1), (.6, -1), (1, -.6), (1, .6), (.6, 1), (-.6, 1), (-1, .6))])
    pu = bm.verts.new((cu * l, 0, l))
    for A, B in zip(F, F[1:]):
        for i in range(8): bm.faces.new((A[i], A[(i + 1) % 8], B[(i + 1) % 8], B[i]))
    for i in range(8): bm.faces.new((F[-1][i], F[-1][(i + 1) % 8], pu))
    bm.faces.new(F[0][::-1]); return bm


def bola(t): bmesh, bm = _bm(); bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=10, radius=.5); bmesh.ops.scale(bm, vec=tuple(t), verts=bm.verts); return bm
def cilindro(t): bmesh, bm = _bm(); bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=.5, radius2=.5, depth=1); bmesh.ops.scale(bm, vec=tuple(t), verts=bm.verts); return bm


def cuna(t):
    """Cuña: el canto bajo mira a +X."""
    bmesh, bm = _bm(); x, y, z = (q / 2 for q in t); V = [[bm.verts.new(p) for p in ((-x, s * y, -z), (x, s * y, -z), (-x, s * y, z))] for s in (-1, 1)]
    bm.faces.new(V[0]); bm.faces.new(V[1][::-1]); [bm.faces.new((V[0][i], V[1][i], V[1][(i + 1) % 3], V[0][(i + 1) % 3])) for i in range(3)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm


FORMAS = dict(pua=pua, bola=bola, cilindro=cilindro, cuna=cuna)


# ---------------------------------------------------------------- poses: de cuerpo articulado a R6
GIRA = .62  # parte del giro de hombros que hace el cuerpo entero, porque en R6 no hay cintura


def _mas(a, b, k=1): return [x + y * k for x, y in zip(a, b)]


class _R6:
    """Una pose de seis piezas rígidas, con sus manos y pies en el mundo."""
    def __init__(s, q):
        import recetas as r; s.r, s.q = r, q; s.B = r._mm(r._rot("z", q["giro"]), r._rot("y", q["incl"]))
    def pivote(s, m): sg = 1 if m[1] == "i" else -1; return _mas(s.q["pos"], s.r._mv(s.B, (0, sg * 1.5, .5) if m[0] == "b" else (0, sg * .5, -1)))
    def eje(s, m): sg = 1 if m[1] == "i" else -1; f, a = s.q[m]; return s.r._mv(s.r._mm(s.r._mm(s.B, s.r._rot("y", -f)), s.r._rot("x", a * sg)), (0, 0, -1))
    def punta(s, m): return _mas(s.pivote(m), s.eje(m), 1.5 if m[0] == "b" else 2.0)
    def apunta(s, m, blanco):
        """Gira el miembro para que señale a ese punto del mundo. Conserva el ángulo de antes si queda indefinido o da la vuelta."""
        d = _mas(blanco, s.pivote(m), -1); l = math.sqrt(sum(x * x for x in d))
        if l < .25: return
        d = [x / l for x in d]; v = [sum(s.B[i][k] * d[i] for i in range(3)) for k in range(3)]; sg = 1 if m[1] == "i" else -1; f0 = s.q[m][0]
        a = math.degrees(math.asin(max(-1, min(1, v[1] * sg)))); f = math.degrees(math.atan2(v[0], -v[2])) if abs(a) < 80 else f0
        while f - f0 > 180: f -= 360
        while f0 - f > 180: f += 360
        s.q[m] = [f, max(-60, min(88, a))]
    def fondo(s):
        z = []
        for m in ("pi", "pd"):
            sg = 1 if m[1] == "i" else -1; M = s.r._mm(s.r._mm(s.B, s.r._rot("y", -s.q[m][0])), s.r._rot("x", s.q[m][1] * sg)); p = s.pivote(m); z.append(min(_mas(p, s.r._mv(M, (x, y, -2)))[2] for x in (-.5, .5) for y in (-.5, .5)))
        return min(z)


def rigida(p, contacto=None):
    """Pose con codos, rodillas y cintura -> pose de R6 en la que manos y pies van al mismo sitio.
    contacto = (miembro, punto del mundo): en el instante del golpe el cuerpo se acerca hasta tocar."""
    if "cod" not in p: return p
    import recetas as r
    q = {k: (list(v) if isinstance(v, (list, tuple)) else v) for k, v in p.items() if k not in ("tor", "cod", "rod")}
    q["giro"] = p["giro"] + p["tor"] * GIRA; q["cab"] = [p["cab"][0], p["cab"][1] + p["tor"] * (1 - GIRA)]; s = _R6(q); pies = min(r.punto(p, "ppi")[2], r.punto(p, "ppd")[2])
    def coloca():
        for m, art in (("bi", "abi"), ("bd", "abd"), ("pi", "ppi"), ("pd", "ppd")): s.apunta(m, r.punto(p, art))
    coloca()
    if pies < .35 and abs(p["incl"]) < 60 and not contacto: q["pos"][2] -= max(-1.2, min(1.2, s.fondo())); coloca(); q["pos"][2] -= max(-.6, min(.6, s.fondo()))
    if contacto:
        m, b = contacto
        for _ in range(8): s.apunta(m, b); e = _mas(b, s.punta(m), -1); q["pos"] = [q["pos"][0] + e[0], q["pos"][1] + e[1], q["pos"][2] + e[2] * (.35 if pies < .35 else 1)]
        if pies < .35: q["pos"][2] += max(0, -s.fondo()); s.apunta(m, b)
    return q


A_R6 = {"abi": "bi", "abd": "bd", "ppi": "pi", "ppd": "pd", "cadera": "torso"}


def a_r6(e):
    """Todo el guion a R6: poses, contactos de cada golpe y capas que cuelgan de un puño o un pie."""
    import recetas as r
    golpes = {}  # (actor, instante) -> miembro que golpea y dónde
    for c in e["capas"]:
        if c["tipo"] != "rastro" or c["de"][1] not in A_R6: continue
        a = next((q for q in e["actores"] if q["id"] == c["de"][0]), None)
        if not a or "cod" not in a["poses"][0][1] or isinstance(a.get("arma"), str) and c.get("punto"): continue
        for t, p in a["poses"]:
            if c["t"][0] < t < c["t"][1] and any(d["tipo"] == "destello" and abs(d["t"] - t) < .012 for d in e["capas"]): golpes[(a["id"], round(t, 4))] = (A_R6[c["de"][1]], r.punto(p, c["de"][1]))
    for a in e["actores"]:
        if "cod" not in a["poses"][0][1]: continue
        nuevas = []; dx = [0, 0, 0]
        for t, p in a["poses"]:
            g = golpes.get((a["id"], round(t, 4))); q = rigida(p, g); nuevas.append([t, q])
        # tras el golpe el cuerpo sigue el mismo avance: sin esto daría un tirón hacia atrás
        for i, (t, q) in enumerate(nuevas):
            if (a["id"], round(t, 4)) in golpes and i + 1 < len(nuevas) and nuevas[i + 1][0] - t < .12:
                p0, p1 = a["poses"][i][1]["pos"], a["poses"][i + 1][1]["pos"]; n = nuevas[i + 1][1]; n["pos"] = [q["pos"][0] + p1[0] - p0[0], q["pos"][1] + p1[1] - p0[1], n["pos"][2]]
        a["poses"] = nuevas
        if isinstance(a.get("arma"), str):  # el arma prolonga el brazo entero: que no se clave en el suelo
            for _, q in nuevas:
                for _ in range(40):
                    s = _R6(q); M = r._mm(r._mm(s.B, r._rot("y", -q["bd"][0])), r._rot("x", -q["bd"][1])); z = _mas(_mas(s.pivote("bd"), s.eje("bd"), 1.5), r._mv(M, r._mv(r._rot("y", 145), (0, 0, 5.4))))[2]
                    if z > .03: break
                    q["bd"] = [q["bd"][0] + (-3 if q["bd"][0] < 10 else 3), q["bd"][1]]
    for c in e["capas"]:
        for k in ("de", "en"):
            if k in c and c[k][1] in A_R6:
                m = A_R6[c[k][1]]; c[k] = [c[k][0], m]
                if k == "de" and "punto" not in c: c["punto"] = [0, 0, -1.0]
        if c["tipo"] == "rastro" and c.get("punto") == [2.057, 0, -3.867]: c["punto"] = [2.057, 0, -3.867]  # hoja del arma: mismo sitio respecto a la mano
    e["cuerpo"] = "r6"; return e


def vestir(e, spec):
    """Pone las fichas de «personajes» a los actores y deja el cuerpo pedido: r6 (de serie) o articulado."""
    P = spec.get("personajes", {}); ids = [a["id"] for a in e["actores"]]
    for q, f in P.items():
        if q not in ids: raise SystemExit(f"No hay ningún actor «{q}». En esta receta están: {', '.join(ids)}")
        next(a for a in e["actores"] if a["id"] == q)["aspecto"] = aspecto(f)
    cu = spec.get("cuerpo", "r6")
    if cu not in ("r6", "articulado"): raise SystemExit("cuerpo: r6 o articulado")
    if cu == "r6": a_r6(e)
    return e


def ficha(P, fin):
    """Receta para revisar un personaje: el mismo modelo de frente, tres cuartos, perfil y espalda."""
    import recetas as r
    q = lambda g, **k: r._pose("quieto", giro=g, pos=(0, 0, 3.0), bi=[3, 7], bd=[3, 7], **k)
    return dict(duracion=4.0, actores=[dict(id="modelo", poses=[[0, q(-90)], [.99, q(-90)], [1.0, {**q(-52), "corte": True}], [1.99, q(-52)], [2.0, {**q(0), "corte": True}], [2.99, q(0)], [3.0, {**q(90), "corte": True}], [4.0, q(90)]])],
                lugar=dict(horizonte=(.55, .58, .62), cenit=(.30, .34, .42), suelo=(.30, .31, .34), roca=(.3, .3, .3), rocas=0, cordillera=False, cantos=0, matas=0, sol=[(-.45, -.75, .55), 3.0, (1, .97, .92)], focos=.4, humo=(.6, .6, .6), nubes=.2),
                estilo="anime", capas=[], camara=[[0, (0, -9.6, 3.6), (0, 0, 2.75), 40, "corte"], [4, (0, -9.6, 3.6), (0, 0, 2.75), 40, ""]], sacudidas=[], pausas=[])


if __name__ == "__main__":
    if len(sys.argv) < 4 or sys.argv[1] != "color": raise SystemExit(__doc__)
    from PIL import Image
    import numpy as np
    im = np.asarray(Image.open(sys.argv[2]).convert("RGB"))
    for a in sys.argv[3:]: x, y = (int(v) for v in a.split(",")); z = im[max(0, y - 4):y + 5, max(0, x - 4):x + 5].reshape(-1, 3); print(a, "#%02X%02X%02X" % tuple(int(v) for v in np.median(z, 0)))
