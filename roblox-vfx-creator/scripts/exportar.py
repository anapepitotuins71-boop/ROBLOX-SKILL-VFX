"""blender -b --python-exit-code 1 -P exportar.py -- efecto.json --salida DIR
Escribe Datos.luau (guion, pistas y piezas) y texturas/*.png. Blender (x, y, z) -> Roblox (x, z, -y), 1 unidad = 1 stud."""
import sys, os, json, math, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector, noise
import recetas, motor

a = argparse.ArgumentParser(); a.add_argument("spec"); a.add_argument("--salida", required=True); a.add_argument("--sin_texturas", action="store_true"); a.add_argument("--sin_mallas", action="store_true", help="solo poses y capas: para golpes sueltos con el avatar del jugador")
o = a.parse_args(sys.argv[sys.argv.index("--") + 1:]); e = recetas.montar(json.load(open(o.spec))); os.makedirs(os.path.join(o.salida, "texturas"), exist_ok=True)
N = lambda v, d=3: ("%.*f" % (d, v)).rstrip("0").rstrip(".").replace("-0", "0", 1 if abs(v) < 10 ** -d / 2 else 0) or "0"
V = lambda p: (p[0], p[2], -p[1])
C = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))
geo = []; _cb = motor.con_borde


def captura(bm, *k):  # la pieza limpia, antes del anillo de borde, es la que viaja a Roblox
    g = bm.copy(); bmesh.ops.triangulate(g, faces=g.faces); g.verts.index_update(); geo.append(([tuple(v.co) for v in g.verts], [[v.index for v in f.verts] for f in g.faces])); g.free(); return _cb(bm, *k)


motor.con_borde = captura; E = motor.Escena(e, 64, 36, exporta=True)
import mallas
ML = mallas.todo(E, e, o.salida) if not o.sin_mallas else []; n_mod = mallas.escribir(ML, o.salida) if ML else 0


def cf(M):  # ejes de una pieza R6: derecha = -izquierda, arriba, atrás = -frente
    R = M.to_3x3(); q = Matrix((C @ -R.col[1], C @ R.col[2], C @ -R.col[0])).transposed().to_quaternion(); p = V(M.translation); return [*(N(x) for x in p), *(N(x, 4) for x in (q.x, q.y, q.z, q.w))]


def lua(v):
    if isinstance(v, bool): return "true" if v else "false"
    if isinstance(v, (int, float)): return N(v, 4)
    if isinstance(v, str): return json.dumps(v, ensure_ascii=False)
    if isinstance(v, dict): return "{ " + ", ".join(f"{k} = {lua(x)}" for k, x in v.items()) + " }"
    return "{ " + ", ".join(lua(x) for x in v) + " }"


L = ["-- Generado por la skill roblox-vfx-creator (exportar.py). No editar a mano: cambia efecto.json y vuelve a exportar.", "return {"]
P = e["paleta"]; srgb = lambda c: [12.92 * x if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055 for x in c]
L.append(f"\tnombre = {lua(e['nombre'])}, receta = {lua(e['receta'])}, duracion = {N(e['duracion'])}, semilla = {e['semilla']},")
import estilos; L.append(f"\tcontorno = {lua(e.get('estilo') in estilos.CON_CONTORNO)},")
if e.get("lugar"): lu = e["lugar"]; L.append("\tlugar = " + lua(dict(horizonte=srgb(lu["horizonte"]), cenit=srgb(lu["cenit"]), suelo=srgb(lu["suelo"]), sol=V(lu["sol"][0]), luz=srgb(lu["sol"][2]), fuerza=lu["sol"][1])) + ",")
# La energía: Blender la revela más anaranjada o más honda que el neón de Roblox, que con el color tal cual tira a amarillo limón.
energia = lambda d: {k: ([max(q, .02) ** (1 / 1.55) if max(v) > 0 else q for q in v] if k in ("brillo", "brillo2", "halo") else srgb(v)) if isinstance(v, (tuple, list)) else v for k, v in d.items()}
L.append("\tpaleta = " + lua(energia(P)) + ",")
capas = []
for c in e["capas"]:
    c = dict(c)
    if "pos" in c: c["pos"] = V(c["pos"])
    if "paleta" in c: c["paleta"] = energia(c["paleta"])
    if "archivo" in c:  # la imagen viaja como textura; la ruta del ordenador no sale de aquí
        import shutil; c["textura"] = "imagen_" + str(len(capas)); shutil.copy(os.path.expanduser(c["archivo"]), os.path.join(o.salida, "texturas", c["textura"] + os.path.splitext(c["archivo"])[1])); del c["archivo"]
    if "color" in c and c["color"]: c["color"] = srgb(c["color"])
    if c["tipo"] == "solidos":  # medidas y giros en los ejes de Roblox
        import decorado
        def cuat(g): R = C @ decorado.giro(g).to_matrix() @ C.transposed(); q = R.to_quaternion(); return [q.x, q.y, q.z, q.w]
        c["piezas"] = [[q[0], *V(q[1]), q[2][0], q[2][2], q[2][1], *cuat(q[3]), q[4] + 1] + ([q[5], *V(q[6]), *V(q[7]), q[8], q[9], min(q[2]) * .32] if len(q) > 5 else []) for q in c["piezas"]]; c["colores"] = [srgb(q) for q in c["colores"]]
        if c.get("claves"): c["claves"] = [[k[0], *V(k[1]), *cuat(k[2])] for k in c["claves"]]
    if c.get("punto"): x, y, z = c["punto"]; c["punto"] = [-y, z, -x]
    for k in ("en", "delante", "sin_contacto", "tono", "vol"): c.pop(k, None)
    capas.append("\t\t" + lua(c) + ",")
L += ["\tcapas = {", *capas, "\t},", "\tcamara = {", *("\t\t" + lua([k[0], *V(k[1]), *V(k[2]), k[3], k[4] == "corte"]) + "," for k in e["camara"]), "\t},", "\tsacudidas = " + lua(e["sacudidas"]) + ", pausas = " + lua(sorted(e["pausas"])) + ","]
L.append("\tmuestrasCamara = " + lua([[t, *V(p), *V(q), f] for t in [e["duracion"] * (i + .41) / 12 for i in range(12)] for p, q, f in [E.camara(t)]]) + ",")
L.append("\tactores = {"); g = iter(geo)
for A in E.act.values():
    muestras = []  # para que probar.luau compare el movimiento de Roblox con el de Blender
    for i in range(9):
        t = e["duracion"] * (i + .37) / 9
        for m, M in motor.marcos(A.pose(t), t, A.fase).items(): muestras.append([round(t, 4), m, *map(float, cf(M))])
    L += [f"\t\t{A.id} = {{", f"\t\t\tarticulado = {lua(A.art)}, arma = {lua(bool(A.arma))}, tinte = {lua(A.tinte or False)}, vaiven = {lua(A.vaiven or False)},", f"\t\t\tfase = {N(A.fase, 5)},", "\t\t\tposes = {", *(f"\t\t\t\t{{ {N(t)}, {lua({**q, 'pos': V(q['pos'])})} }}," for t, q in A.poses), "\t\t\t},", f"\t\t\tmuestras = {lua(muestras)},"]
    if A.piezas or A.telas:  # aspecto propio: se usa solo si no se pasa el personaje del jugador
        K = Matrix(((0, -1, 0), (0, 0, 1), (-1, 0, 0))); L += ["\t\t\taspecto = {", "\t\t\t\tcolores = " + lua({m: srgb(q) for m, q in A.gris.items()}) + ",", "\t\t\t\tpiezas = {"]
        for (o_, m, M), a in zip(A.piezas, A.lista):
            a = list(a)  # manos y botas viajan como piezas simples: con todos sus dedos pesarían demasiado en el juego
            if a[1][:5] == "puno_": a[1:4] = ["caja", (.02, 0, -.98), (1.10, 1.02, .66)]; M = Matrix.Translation(a[2])
            if a[1] == "bota": a[1:4] = ["caja", (.20, 0, -.80), (1.34, .98, .42)]; M = Matrix.Translation(a[2])
            if a[1] in ("caja", "bulto"): R = K @ M.to_3x3() @ K.transposed(); q = R.to_quaternion(); L.append("\t\t\t\t\t" + lua([m, *(K @ M.translation), a[3][1], a[3][2], a[3][0], q.x, q.y, q.z, q.w, srgb(a[5]), a[6]]) + ",")
            else:
                g_ = motor._accesorio(a[1], a[3]); bmesh.ops.triangulate(g_, faces=g_.faces); g_.verts.index_update(); P_ = [K @ (M @ v.co) for v in g_.verts]; lo_, hi_ = [min(q[k] for q in P_) for k in range(3)], [max(q[k] for q in P_) for k in range(3)]; ce = [(x + y) / 2 for x, y in zip(lo_, hi_)]
                L.append("\t\t\t\t\t" + lua([m, *ce, *(y - x for x, y in zip(lo_, hi_)), 0, 0, 0, 1, srgb(a[5]), a[6], [round(q[k] - ce[k], 3) for q in P_ for k in range(3)], [v.index + 1 for f in g_.faces for v in f.verts]]) + ","); g_.free()
        ar = next(q for q in e["actores"] if q["id"] == A.id).get("arma")
        for g_, pa in motor.arma_bm(ar) if isinstance(ar, str) else []:  # el arma cuelga del antebrazo derecho
            bmesh.ops.triangulate(g_, faces=g_.faces); g_.verts.index_update(); Mw = Matrix.Translation((.05, 0, -1.0)) @ Matrix.Rotation(math.radians(145), 4, "Y"); P_ = [K @ (Mw @ v.co) for v in g_.verts]; lo_, hi_ = [min(q[k] for q in P_) for k in range(3)], [max(q[k] for q in P_) for k in range(3)]; ce = [(x + y) / 2 for x, y in zip(lo_, hi_)]
            L.append("\t\t\t\t\t" + lua(["abd" if A.art else "bd", *ce, *(y - x for x, y in zip(lo_, hi_)), 0, 0, 0, 1, srgb(dict(metal=(.42, .44, .50), mango=(.20, .12, .08), luz=P["brillo"])[pa]), 1 if pa == "luz" else 0, [round(q[k] - ce[k], 3) for q in P_ for k in range(3)], [v.index + 1 for f in g_.faces for v in f.verts]]) + ","); g_.free()
        L += ["\t\t\t\t},", "\t\t\t\ttelas = " + lua([[q.m, *(K @ q.p), q.w * 2, q.L, list(srgb(tuple(q.o.color)[:3])), q.c] for q in A.telas]) + ",", "\t\t\t},"]
    if A.c:
        c = A.c; L += [f"\t\t\tmodo = {lua(c['modo'])}, contacto = {N(c['contacto'])}, fin = {lua(c['fin'])},", "\t\t\t-- miembro, centro, agrieta, muda, desaparece, azar, vértices, triángulos", "\t\t\tceldas = {"]
        for k in A.celdas:
            vs, fs = next(g); lo = lambda p: (-p[1], p[2], -p[0])
            L.append("\t\t\t\t{" + f"{lua(k['m'])},{','.join(N(x) for x in lo(k['c']))},{N(k['grieta'])},{N(k['muda'])},{N(k['va'])},{N(k['r'])},{{{','.join(N(x) for v in vs for x in lo(v))}}},{{{','.join(str(i + 1) for f in fs for i in f)}}}" + "},")
        L.append("\t\t\t},")
    L.append("\t\t},")
L += ["\t},", "}"]; txt = "\n".join(L) + "\n"; r = os.path.join(o.salida, "Datos.luau"); open(r, "w").write(txt)
if len(txt) > 199000: print("AVISO: Datos.luau pasa de 199.000 caracteres")


def png(x, nombre):
    h, w = x.shape[:2]; im = bpy.data.images.new("s", w, h, alpha=True); im.colorspace_settings.name = "sRGB"; im.alpha_mode = "STRAIGHT"; im.pixels.foreach_set(np.clip(x, 0, 1)[::-1].astype(np.float32).reshape(-1)); im.filepath_raw = os.path.join(o.salida, "texturas", nombre + ".png"); im.file_format = "PNG"; im.save()


if not o.sin_texturas:  # blancas con alfa: el color lo pone cada emisor, así sirven para cualquier paleta
    S = 256; y, x = np.mgrid[0:S, 0:S] / (S - 1) * 2 - 1; r2 = np.hypot(x, y); an = np.arctan2(y, x); b = lambda al: np.dstack([np.ones((S, S, 3)), np.clip(al, 0, 1) * (np.abs(x) < .985) * (np.abs(y) < .985)])
    rg = np.random.default_rng(e["semilla"])
    def fbm(fx, fy, oc=5):
        s = 0; am = 1
        for k in range(oc):
            m = 2 ** k; G = rg.uniform(0, 1, (fy * m, fx * m)); u, v = (x + 1) / 2 * fx * m, (y + 1) / 2 * fy * m; i, j = np.floor(u).astype(int), np.floor(v).astype(int); f, h = u - i, v - j; f, h = f * f * (3 - 2 * f), h * h * (3 - 2 * h); q = lambda jj, ii: G[jj % (fy * m), ii % (fx * m)]
            s = s + am * ((q(j, i) * (1 - f) + q(j, i + 1) * f) * (1 - h) + (q(j + 1, i) * (1 - f) + q(j + 1, i + 1) * f) * h); am *= .5
        return s / (2 - 2 ** (1 - oc))
    png(b(np.clip(1.1 - np.abs(x) * 1.35 - np.abs(y) * 1.05, 0, 1) ** .7 * (.55 + .45 * (x + y * .6 > .05))), "copo")
    png(b(np.exp(-(x / .10) ** 2) * np.clip(1 - np.abs(y), 0, 1) ** .8 + np.exp(-(x / .30) ** 2) * np.clip(1 - np.abs(y), 0, 1) ** 2 * .3), "chispa")
    png(b(np.exp(-(r2 / .16) ** 2) + .55 * np.exp(-r2 * 5) + np.exp(-(y / .012) ** 2) * np.clip(1 - np.abs(x), 0, 1) ** 2 * .9 + np.exp(-(x / .010) ** 2) * np.clip(1 - np.abs(y) * 1.7, 0, 1) ** 2 * .6), "destello")
    png(b(np.clip(1 - r2, 0, 1) ** .8 * np.clip((fbm(4, 4) - .32) * 2.3, 0, 1) * .9), "humo")
    d = r2 + (fbm(6, 6) - .5) * .10; png(b(np.exp(-((d - .84) / .035) ** 2) + np.where(d < .84, np.clip(d / .84, 0, 1) ** 5 * .45, 0)), "anillo")
    k = (y + 1) / 2; png(b(np.clip((fbm(5, 3) - .36) * 2.6, 0, 1) * np.clip(1 - np.abs(x) / (.12 + .78 * k ** .75), 0, 1) ** .7 * np.clip(k * 1.25, 0, 1) * np.clip((1 - k) * 7, 0, 1)), "llama")
    png(np.dstack([np.ones((S, S, 3)), np.clip((fbm(2, 9) - .34) * 2.5, 0, 1) * np.clip(1 - np.abs(x), 0, 1) ** .9]), "vetas")
    import texturas_vfx
    usa = {c["tipo"] for c in e["capas"]}; nom = (["sello0", "sello1", "sello2"] if "sello" in usa else []) + (["remolino"] if "remolino" in usa else []) + (["glifos"] if "glifos" in usa else []) + (["estrella"] if "destellos4" in usa else [])
    for q in nom: A_ = texturas_vfx.TODAS[q](e["semilla"]); png(np.dstack([np.ones(A_.shape + (3,)), A_]), q)
    fin = next((c["clase"] for c in e["capas"] if c["tipo"] == "fondo"), "ninguno")
    if fin in ("planeta", "luna", "sol"):
        H, W = 256, 512; im = np.ones((H, W, 4)); f = lambda p, es, oc: noise.fractal(p * es, .9, 2.1, oc, noise_basis="PERLIN_ORIGINAL")
        for j in range(H):
            la = math.pi * (j + .5) / H
            for i in range(W):
                lo_ = math.tau * i / W; p = Vector((math.sin(la) * math.cos(lo_), math.sin(la) * math.sin(lo_), math.cos(la)))
                if fin == "planeta":
                    h = f(p + Vector((3, 1, 7)), 1.7, 8); nu = f(p + Vector((9, 4, 2)), 3.1, 6)
                    c = Vector((.02, .10, .26)).lerp(Vector((.05, .25, .42)), min(1, max(0, h + .7))) if h < .06 else Vector((.16, .28, .10)).lerp(Vector((.50, .44, .33)), min(1, (h - .06) * 2.2)); c = c.lerp(Vector((.92, .94, .97)), min(1, max(0, (nu - .12) * 2.4)))
                elif fin == "luna": h = f(p, 2.4, 8); dd = noise.voronoi(p * 5)[0][0]; v = .46 + .22 * h - .16 * max(0, 1 - dd * 4.5) + .10 * max(0, 1 - abs(dd - .26) * 14); c = Vector((v, v * .985, v * .96))
                else: h = f(p, 5, 7); c = Vector(srgb(P["halo"])).lerp(Vector((1, 1, .9)), min(1, max(0, .5 + h)))
                im[j, i, :3] = c
        png(im, "astro")
print("MALLAS", len(ML), "piezas de Blender,", sum(q["nt"] for q in ML), "triángulos en", n_mod, "módulos")
print("EXPORTADO", len(txt), "caracteres,", sum(len(A.celdas) for A in E.act.values()), "piezas,", sorted(os.listdir(os.path.join(o.salida, "texturas"))))
