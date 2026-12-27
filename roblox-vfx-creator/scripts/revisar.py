"""blender -b --python-exit-code 1 -P revisar.py -- efecto.json   Busca fallos en todo el efecto sin renderizar.
Pies bajo el suelo, cuerpos atravesados, golpes que no llegan, personajes fuera de cuadro o tapados, tiempos muertos y exceso de destellos."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import recetas, motor

e = recetas.montar(json.load(open(sys.argv[sys.argv.index("--") + 1]))); F = 30; n = int(recetas.duracion_real(e) * F); A = {a["id"]: a for a in e["actores"]}; mal = {}
class S: pass
s = S(); s.e = e; cam = bpy.context.scene.camera or bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; cam.data.sensor_fit = "VERTICAL"
def nota(k, t, d): mal.setdefault(k, []).append((round(t, 2), d))
def marcos(q, t): return motor.marcos(motor.interpola_pose(A[q]["poses"], t, A[q].get("vaiven")), t, 0)
def esquinas(m, M): (x, y, z), o = motor.cajas(M)[m]; return [Vector((a * x / 2 + o[0], b * y / 2 + o[1], c * z / 2 + o[2])) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
quieto = 0; ant = None; contacto = {q: a["celdas"]["fin"][0] if "celdas" in a else 1e9 for q, a in A.items()}
for i in range(n):
    r = i / F; t = recetas.reloj(e, r); f = {q: marcos(q, t) for q in A if t < contacto[q]}; p, o, fo = motor.Escena.vista(s, t); cam.matrix_world = motor.Matrix.Translation(p) @ (o - p).to_track_quat("-Z", "Y").to_matrix().to_4x4(); cam.data.angle = math.radians(fo); cen = {}
    for q, M in f.items():
        z, m = min((min((M[m] @ c).z for c in esquinas(m, M)), m) for m in M)
        if z < -.35: nota("bajo el suelo", r, f"{q}.{m} a {z:.2f}")
        v = [world_to_camera_view(sc, cam, M[m].translation) for m in ("torso", "cabeza")]; cen[q] = v[0]
        if any(k.z < 0 or not -.02 < k.x < 1.02 or not -.02 < k.y < 1.02 for k in v): nota("fuera de cuadro", r, q)
        if (p - M["torso"].translation).length < 3.2: nota("cámara dentro del cuerpo", r, q)
    if len(f) == 2:
        a, b = f; ta, tb = f[a]["torso"].translation, f[b]["torso"].translation; d = (ta - tb).length
        if d < 1.12: nota("cuerpos atravesados", r, f"{d:.2f} studs")
        if abs(cen[a].x - cen[b].x) < .035 and abs(cen[a].y - cen[b].y) < .09 and d > 3: nota("uno tapa al otro", r, "")
    g = [M[m] @ q for M in f.values() for m, q in ((("abd", motor.PUNO), ("abi", motor.PUNO), ("ppd", motor.PIE), ("cabeza", Vector((0, 0, .5)))) if "abi" in M else (("bd", Vector((0, 0, -1))), ("pd", Vector((0, 0, -1))), ("cabeza", Vector((0, 0, .5)))))] + [o]; mov = max((x - y).length for x, y in zip(g, ant)) if ant and len(ant) == len(g) else 1; ant = g; quieto = quieto + 1 if mov < .012 else 0
    if quieto == int(.9 * F) and not any(c["tipo"] in ("sello", "cintas", "haz", "columna", "copos", "absorber", "esfera", "aura", "levitar") and c["t"][0] < t < c["t"][1] for c in e["capas"]) and r < n / F - .6: nota("tiempo muerto", r - .9, "0,9 s sin que se mueva nada")
for q, a in A.items():  # una pose que salta varios studs en un fotograma corta el movimiento
    for (t0, p0), (t1, p1) in zip(a["poses"], a["poses"][1:]):
        if t1 - t0 < 1 / 30 and math.dist(p0["pos"], p1["pos"]) > 1.2: nota("salto de pose", t0, f"{q}: {math.dist(p0['pos'], p1['pos']):.1f} studs en {1000 * (t1 - t0):.0f} ms")
for c in e["capas"]:  # el golpe tiene que tener un puño o un pie cerca
    if c["tipo"] == "destello" and len(A) == 2 and c["fuerza"] >= .35 and "sin_contacto" not in c:
        t = c["t"]; q = Vector(c["pos"]); d = min((((M[m] @ Vector((0, 0, -1.0 if m != "cabeza" else 0))) - q).length, k, m) for k in A for M in [marcos(k, t)] for m in ("bi", "bd", "pi", "pd", "cabeza", "torso"))
        if "abi" in marcos(list(A)[0], t):  # cuerpo articulado: el puño o el pie tiene que tocar al rival
            a, b = [marcos(k, t) for k in A]; pu = lambda M: ([M[m] @ (motor.PUNO if m[0] == "a" else motor.PIE) for m in ("abi", "abd", "ppi", "ppd")] if "abi" in M else [M[m] @ Vector((0, 0, -1.0)) for m in ("bi", "bd", "pi", "pd")]) + [M["pi"].translation, M["pd"].translation]
            filo = lambda k, M: [M["abd"] @ motor.Matrix.Translation((.05, 0, -1.0)) @ motor.Matrix.Rotation(math.radians(145), 4, "Y") @ Vector((0, 0, z)) for z in (1.5, 2.2, 3.0, 3.8, 4.6)] if A[k].get("arma") and "abi" in M else []; ka, kb = list(A)
            def hueco(P, M): C = motor.cajas(M); return min(max(0, max(abs((M[m].inverted() @ x)[k] - C[m][1][k]) - C[m][0][k] / 2 for k in range(3))) for x in P for m in M) if P else 9
            real = lambda P, M: min(Vector([max(0, abs((M[m].inverted() @ x)[k] - C[m][1][k]) - C[m][0][k] / 2) for k in range(3)]).length for C in [motor.cajas(M)] for x in P for m in M); ra = next((q["de"] for q in e["capas"] if q["tipo"] == "rastro" and q["t"][0] < t < q["t"][1]), None); dob = sum(q["tipo"] == "rastro" and q["t"][0] < t < q["t"][1] for q in e["capas"]) > 1
            if ra and not dob: M = {ka: a, kb: b}; yo, el = M[ra[0]], M[kb if ra[0] == ka else ka]; o_ = motor.PUNO if ra[1][0] == "a" else motor.PIE if ra[1][:2] == "pp" else Vector((0, 0, 0)); d = (max(0, real([yo[ra[1]] @ o_] + (filo(ra[0], yo) if A[ra[0]].get("arma") and ra[1] == "abd" else []), el) - .25), ra[0], ra[1])
            else: d = (max(0, min([real(pu(a) + filo(ka, a), b), real(pu(b) + filo(kb, b), a)] + [(x - y).length - .7 for x in pu(a) for y in pu(b)])), "puño o pie", "a su rival")
        if d[0] > (.30 if "abi" in marcos(list(A)[0], t) else 2.3) and q.z > 1.2: nota("golpe al aire", t, f"lo más cercano, {d[1]}.{d[2]}, está a {d[0]:.1f} studs")
D = sorted(c["t"] for c in e["capas"] if c["tipo"] == "destello" and c["fuerza"] >= .5) + []
for i in range(len(D)):
    k = sum(D[i] <= x < D[i] + 1 for x in D)
    if k > 3: nota("más de 3 destellos por segundo", D[i], f"{k} en un segundo: riesgo para personas fotosensibles")
if "fuera de cuadro" in mal:  # un primer plano corto es una decisión; más de 1,1 s seguidos es un despiste
    q = mal.pop("fuera de cuadro"); G = {k: [t for t, x in q if x == k] for k in {x for _, x in q}}; L = [(t, k) for k, ts in G.items() for t in ts if sum(abs(u - t) <= .8 for u in ts) > 34]
    if L: mal["fuera de cuadro"] = L
for k, v in mal.items(): tr = []; [tr.append([x, x, y]) if not tr or x[0] - tr[-1][1][0] > .12 or y != tr[-1][2] else tr[-1].__setitem__(1, x) for x, y in ((q, q[1].split(" ")[0] if k != "bajo el suelo" else q[1].split(" a ")[0]) for q in v)]; print(f"FALLO {k}: " + "; ".join(f"{a[0]}-{b[0]} s {a[1]}" if a != b else f"{a[0]} s {a[1]}" for a, b, _ in tr[:9]) + (f" … y {len(tr) - 9} más" if len(tr) > 9 else ""))
if not mal: print("REVISIÓN sin fallos en", n, "fotogramas")
