"""Modelado con detalle: cuerpos con volumen, manos con dedos, botas, placas de armadura y rocas erosionadas.
Todo son funciones que devuelven un bmesh en studs. Mantienen el tamaño de las cajas de ARTICULADO: el movimiento no cambia."""
import math, random
import bmesh
import numpy as np
from mathutils import Matrix, Vector, noise


def bloque(tam, n=10, exp=7.0, perfil=None, pliegue=None, sem=0):
    """Caja de cantos redondos con malla fina. perfil(u) -> (escala x, escala y, desplaza x), u de -1 (abajo) a 1 (arriba)."""
    V, F = {}, []; idx = lambda k: V.setdefault(k, len(V)); P = []
    for e in range(3):
        a, b = [k for k in range(3) if k != e]
        for sg in (-n, n):
            for i in range(n):
                for j in range(n):
                    q = []
                    for u, v in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)): c = [0, 0, 0]; c[e], c[a], c[b] = sg, u * 2 - n, v * 2 - n; q.append(idx(tuple(c)))
                    F.append(q if (sg > 0) == (e != 1) else q[::-1])
    C = np.array(list(V), float) / n; r = (np.abs(C) ** exp).sum(1) ** (1 / exp); C = C / r[:, None]; X = C * np.array(tam) / 2
    if perfil: p = np.array([perfil(u) for u in C[:, 2]]); X[:, 0] = X[:, 0] * p[:, 0] + p[:, 2]; X[:, 1] *= p[:, 1]
    if pliegue:  # arrugas de tela que se cierran cerca de la articulación
        z0, an, am = pliegue; w = np.exp(-((C[:, 2] - z0) / an) ** 2); on = np.array([noise.noise(Vector((x * 2.2, y * 2.2, z * 1.5 + sem))) for x, y, z in X]); d = np.sin(C[:, 2] * 17 + on * 5 + np.arctan2(X[:, 1], X[:, 0] + 1e-6) * 1.3) * am * w + on * am * .7; rr = np.hypot(X[:, 0], X[:, 1]) + 1e-6; X[:, 0] += X[:, 0] / rr * d; X[:, 1] += X[:, 1] / rr * d
    bm = bmesh.new(); vs = [bm.verts.new(x) for x in X]; [bm.faces.new([vs[i] for i in f]) for f in F]; return bm


def mueve(bm, M): bmesh.ops.transform(bm, matrix=M, verts=bm.verts); return bm


def junta(L):
    """Une varios bmesh en uno."""
    import bpy
    r = bmesh.new()
    for b in L: me = bpy.data.meshes.new("t"); b.to_mesh(me); b.free(); r.from_mesh(me); bpy.data.meshes.remove(me)
    return r


g = lambda u, c, a: math.exp(-((u - c) / a) ** 2)
PERFIL = {  # músculo y ropa: dónde ensancha y dónde se estrecha cada parte
    "torso":  (lambda u: (.90 + .12 * g(u, .30, .55) - .05 * g(u, -1, .5), .88 + .13 * g(u, .75, .7), .035 * g(u, .25, .5)), (-.75, .45, .022)),
    "cadera": (lambda u: (.96 + .04 * g(u, .1, .6), .94 + .06 * g(u, -.2, .7), 0), (.2, .8, .020)),
    "b":  (lambda u: (.90 + .16 * g(u, .52, .42) - .06 * g(u, -1, .5), .90 + .18 * g(u, .55, .42), .02 * g(u, -.1, .4)), (-.80, .40, .030)),
    "ab": (lambda u: (.84 + .20 * g(u, .48, .55) - .10 * g(u, -1, .5), .84 + .18 * g(u, .48, .55), 0), (.80, .38, .030)),
    "p":  (lambda u: (.90 + .15 * g(u, .55, .60), .92 + .10 * g(u, .6, .7), .04 * g(u, .15, .5)), (-.85, .40, .030)),
    "pp": (lambda u: (.84 + .18 * g(u, .42, .45) - .06 * g(u, -1, .5), .86 + .12 * g(u, .42, .5), -.05 * g(u, .42, .40)), (.85, .36, .028)),
}


def miembro(m, tam, cen, sem=0):
    k = m if m in PERFIL else m[:-1]; f, pl = PERFIL[k]; return mueve(bloque(tam, 12 if m == "torso" else 10, 5.5 if m in ("torso", "cadera") else 4.2, f, pl, sem), Matrix.Translation(cen))


def cabeza(r=.61, h=.60):
    """Cabeza redondeada con mandíbula, cuencas y nariz apenas insinuada: deja sitio a máscaras y cascos."""
    bm = bloque((2 * r, 2 * r * .97, 2 * h), 16, 4.6, lambda u: (1 - .07 * g(u, -1, .55), 1 - .10 * g(u, -1, .6), .015 * g(u, -.35, .3)))
    for v in bm.verts:
        x, y, z = v.co
        if x > .30: v.co.x -= .085 * sum(math.exp(-((y - s * .22) / .13) ** 2 - ((z - .05) / .09) ** 2) for s in (-1, 1)); v.co.x += .060 * math.exp(-(y / .07) ** 2 - ((z + .10) / .13) ** 2) - .028 * math.exp(-(y / .20) ** 2 - ((z + .31) / .028) ** 2) + .030 * math.exp(-(y / .42) ** 2 - ((z - .20) / .06) ** 2)
    return bm


def puno(lado, k=1.0):
    """Puño cerrado: palma, cuatro dedos en dos falanges y pulgar cruzado. Los nudillos miran a −Z."""
    s = -1 if lado == "i" else 1; L = [mueve(bloque((.90, .74, .60), 7, 4.5), Matrix.Translation((.02, 0, -.92)))]
    for i in range(4): x = -.30 + .205 * i; h = (.02, 0, .01, .05)[i]; L.append(mueve(bloque((.205, .60, .34), 5, 4), Matrix.Translation((x + .02, -.02 * s, -1.20 + h)))); L.append(mueve(bloque((.195, .26, .44), 5, 4), Matrix.Translation((x + .02, .34 * s, -1.02 + h)) @ Matrix.Rotation(-.12 * s, 4, "X")))
    L.append(mueve(bloque((.56, .23, .23), 5, 3.6), Matrix.Translation((.14, .46 * s, -.90)) @ Matrix.Rotation(.35, 4, "Y"))); L.append(mueve(bloque((.96, .84, .20), 7, 5), Matrix.Translation((.0, 0, -.62)))); return mueve(junta(L), Matrix.Translation((0, 0, -.92)) @ Matrix.Scale(k, 4) @ Matrix.Translation((0, 0, .92)))


def bota():
    L = [mueve(bloque((1.40, .94, .15), 9, 5), Matrix.Translation((.19, 0, -.945))), mueve(bloque((1.26, .84, .44), 9, 3.8, lambda u: (1 - .10 * g(u, 1, .6), 1 - .06 * g(u, 1, .6), -.05 * g(u, 1, .7))), Matrix.Translation((.17, 0, -.72))), mueve(bloque((.44, .88, .32), 7, 3.6), Matrix.Translation((.62, 0, -.76))), mueve(bloque((.98, .92, .17), 8, 4.5), Matrix.Translation((0, 0, -.44)))]
    L += [mueve(bloque((.15, .90, .30), 5, 5), Matrix.Translation((x, 0, z)) @ Matrix.Rotation(-.5, 4, "Y")) for x, z in ((.16, -.60), (.36, -.66))]; return junta(L)


def placa(t):
    """Pieza de armadura: canto curvo, ranura que la recorre y remaches en las caras grandes."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*t, 1))); m = min(t); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(.14, m * .30), segments=4, profile=.55, affect="EDGES"); bm.normal_update()
    gr = [f for f in bm.faces if f.calc_area() > .16 and max(abs(c) for c in f.normal) > .99]; cla = []
    for f in gr:
        n, c = f.normal.copy(), f.calc_center_median(); w = min(.075, m * .16); r = bmesh.ops.inset_individual(bm, faces=[f], thickness=w, depth=0)["faces"]; bmesh.ops.inset_individual(bm, faces=[f], thickness=.020, depth=-.030); bmesh.ops.inset_individual(bm, faces=[f], thickness=.020, depth=.030); d = sorted(range(3), key=lambda k: abs(n[k]))[:2]
        if f.calc_area() > .34:
            for a in (-1, 1):
                for b in (-1, 1): q = c.copy(); q[d[0]] += a * (t[d[0]] / 2 - w - m * .30 - .10); q[d[1]] += b * (t[d[1]] / 2 - w - m * .30 - .10); cla.append(q)
    for q in cla: bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.040, matrix=Matrix.Translation(q))
    return bm


def correa(t): return bloque(t, 8, 6)


def roca(rad, alto, sem, seg=34, an=30, repisas=5):
    """Aguja de roca con estratos, repisas, grietas verticales y cima rota."""
    d = Vector((sem * 7.3, sem * 3.1, 0)); bm = bmesh.new(); F = []; esb = random.Random(sem).uniform(.55, .95)
    for j in range(an + 1):
        u = j / an; es = math.floor(u * repisas + .5 * noise.noise(Vector((u * 5, sem, 0)))) / repisas; base = 1.22 - .55 * es * esb - .16 * u + .28 * math.exp(-u * 9); f = []
        for i in range(seg):
            a = i / seg * math.tau; c, s = math.cos(a), math.sin(a); p = Vector((c * 1.5, s * 1.5, u * alto / rad * .8)) + d; k = base * (1 + .22 * noise.noise(p) + .13 * noise.fractal(p * 2.3, .8, 2.1, 4) - .17 * max(0, abs(noise.noise(Vector((c * 3.1, s * 3.1, u * .6)) + d)) * -1 + .13) * 5) + .055 * math.sin(u * alto * 2.6 + 3 * noise.noise(p * .8)); f.append(bm.verts.new((c * rad * k, s * rad * k, u * alto + noise.noise(p * 1.7) * (rad * .30 if j == an else rad * .05))))
        F.append(f)
    for A, B in zip(F, F[1:]):
        for i in range(seg): bm.faces.new((A[i], A[(i + 1) % seg], B[(i + 1) % seg], B[i]))
    c = bm.verts.new((0, 0, alto * 1.01)); [bm.faces.new((F[-1][i], F[-1][(i + 1) % seg], c)) for i in range(seg)]; return bm


def piedra(r, sem, sub=3):
    """Canto o escombro: bola tallada a planos y mordida por ruido."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); R = random.Random(sem); P = [(Vector((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1))).normalized(), R.uniform(.52, .86)) for _ in range(9)]; e = (R.uniform(.8, 1.2), R.uniform(.7, 1.1), R.uniform(.6, .95))
    for v in bm.verts:
        q = v.co.copy()
        for n, d in P: x = q.dot(n); q -= n * max(0, x - d)
        q *= 1 + .07 * noise.fractal(q * 2.6 + Vector((sem, 0, 0)), .8, 2.1, 4); v.co = Vector((q.x * e[0], q.y * e[1], q.z * e[2])) * r * 1.25
    return bm


def cordillera(R, alto, sem, seg=260, an=12):
    """Montañas lejanas en semicírculo, con crestas."""
    bm = bmesh.new(); F = []
    for j in range(an + 1):
        u = j / an; f = []
        for i in range(seg + 1): a = -.35 + i / seg * (math.pi + .7); p = Vector((math.cos(a) * 5, math.sin(a) * 5, sem)); h = alto * max(.12, .55 + .55 * noise.noise(p * .9) + .35 * (1 - abs(noise.noise(p * 2.2)) * 2) * .6 + .12 * noise.fractal(p * 5, .9, 2, 5)); x = u ** .8; w = noise.noise(Vector((a * 22, u * 4, sem))) * 4 * (1 - u); f.append(bm.verts.new((math.cos(a) * (R + 40 * (x - 1) + w), math.sin(a) * (R + 40 * (x - 1) + w), h * x - 1)))
        F.append(f)
    for A, B in zip(F, F[1:]):
        for i in range(seg): bm.faces.new((A[i + 1], A[i], B[i], B[i + 1]))
    return bm


def suelo(R=46, n=150, sem=2):
    """Suelo cercano con ondulación leve (menos de 5 cm bajo los pies) para que la luz lo dibuje."""
    bm = bmesh.new(); V = [[bm.verts.new(((i / n * 2 - 1) * R, (j / n * 2 - 1) * R, .010 + .030 * noise.fractal(Vector((i * .16, j * .16, sem)), .9, 2, 5) + max(0, math.hypot(i / n * 2 - 1, j / n * 2 - 1) - .55) * noise.noise(Vector((i * .05, j * .05, sem + 4))) * 1.1)) for j in range(n + 1)] for i in range(n + 1)]
    for i in range(n):
        for j in range(n): bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
    return bm


def mata(sem, h=.9, n=16):
    """Hierba seca o cristalitos: hojas finas que se abren."""
    R = random.Random(sem); bm = bmesh.new()
    for _ in range(n):
        a = R.uniform(0, math.tau); d = Vector((math.cos(a), math.sin(a), 0)); l = Vector((-d.y, d.x, 0)) * R.uniform(.018, .035); q = h * R.uniform(.5, 1); b = d * R.uniform(0, .10); ab = R.uniform(.15, .55); P = [b - l, b + l, b + d * q * ab * .4 + l * .7 + Vector((0, 0, q * .6)), b + d * q * ab + Vector((0, 0, q)), b + d * q * ab * .4 - l * .7 + Vector((0, 0, q * .6))]; bm.faces.new([bm.verts.new(p) for p in P])
    return bm
