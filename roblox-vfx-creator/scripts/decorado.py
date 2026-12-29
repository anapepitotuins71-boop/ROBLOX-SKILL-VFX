"""Decorado que actúa: sólidos que se rompen, se inclinan o se parten; agua que cae; cúpulas de energía y rayos de sol.
Las cuatro capas existen también en roblox/Efecto.luau, con las mismas fórmulas.

Pieza de «solidos»: [forma, (x,y,z), (ancho, fondo, alto), (rx,ry,rz), color]  y, si se mueve sola, + [t0, vel, eje, giro/s, nace].
Formas: caja cil columna tambor bola aguja fronton roca. nace=1: no existe hasta t0 (cascotes). nace=-1: desaparece en t0."""
import math, random
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector, Quaternion, Euler
import detalle
import motor

rad = math.radians
G = 30.0  # gravedad de los trozos, en studs/s²


def _torno(perfil, n=24, estrias=0.0):
    """Sólido de revolución. perfil = [(radio, z, lleva estrías)] de abajo arriba, en tamaño unidad."""
    bm = bmesh.new(); F = []
    for r, z, e in perfil: F.append([bm.verts.new((math.cos(i / n * math.tau) * r * (1 - estrias * e * (i % 2)), math.sin(i / n * math.tau) * r * (1 - estrias * e * (i % 2)), z)) for i in range(n)])
    for A, B in zip(F, F[1:]):
        for i in range(n): bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    bm.faces.new(F[0][::-1]); bm.faces.new(F[-1]); return bm


def forma_bm(f, t, sem=0):
    """Malla de una pieza ya a su tamaño, centrada en el origen."""
    x, y, z = t; m = min(t)
    if f == "caja": bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((x, y, z, 1))); m > .15 and bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(.10, m * .12), segments=1, affect="EDGES"); return bm
    if f == "columna":
        b = min(.10, 1.1 * x / z); bm = _torno([(.62, -.5, 0), (.62, -.5 + b * .5, 0), (.55, -.5 + b * .55, 0), (.55, -.5 + b, 0), (.47, -.5 + b * 1.05, 1), (.45, 0, 1), (.40, .5 - b * 1.3, 1), (.47, .5 - b * 1.25, 0), (.47, .5 - b * .95, 0), (.62, .5 - b * .55, 0), (.62, .5, 0)], 32, .10); bmesh.ops.scale(bm, vec=(x, x, z), verts=bm.verts); return bm
    if f in ("cil", "tambor"): k = min(.12, .08 * x / z); bm = _torno([(.47, -.5, 0), (.5, -.5 + k, 1), (.5, .5 - k, 1), (.47, .5, 0)], 32 if f == "tambor" else 28, .07 if f == "tambor" else 0); bmesh.ops.scale(bm, vec=(x, y, z), verts=bm.verts); return bm
    if f == "bola": bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=.5); bmesh.ops.scale(bm, vec=(x, y, z), verts=bm.verts); return bm
    if f == "aguja": bm = _torno([(.5, -.5, 0), (.30, -.28, 0), (.14, .10, 0), (.012, .5, 0)], 10); bmesh.ops.scale(bm, vec=(x, y, z), verts=bm.verts); return bm
    if f == "fronton":
        bm = bmesh.new(); V = [[bm.verts.new((a, b, c)) for a, c in ((-x / 2, -z / 2), (x / 2, -z / 2), (0, z / 2))] for b in (-y / 2, y / 2)]; bm.faces.new(V[0]); bm.faces.new(V[1][::-1]); [bm.faces.new((V[0][i], V[1][i], V[1][(i + 1) % 3], V[0][(i + 1) % 3])) for i in range(3)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
    if f == "roca": bm = detalle.piedra(.40, sem, 2); bmesh.ops.scale(bm, vec=(x, y, z), verts=bm.verts); return bm
    if f[:6] == "monte_":  # media montaña en su tamaño real, con la pared de la grieta
        from monte_partido import cota, corte
        s = 1 if f[-1] == "d" else -1; bm = bmesh.new(); nx, ny = 26, 46; F = []; hueco = lambda q: max(0, cota(*q))
        for j in range(ny + 1): v = -y / 2 + y * j / ny; a = corte(v); F.append([bm.verts.new((q, v, hueco((q, v)))) for q in (a + s * x * (i / nx) ** 1.25 for i in range(nx + 1))])
        for A, B in zip(F, F[1:]):
            for i in range(nx): bm.faces.new((A[i], A[i + 1], B[i + 1], B[i]) if s > 0 else (A[i], B[i], B[i + 1], A[i + 1]))
        P = [bm.verts.new((r[0].co.x, r[0].co.y, -14)) for r in F]
        for j in range(ny): bm.faces.new((F[j][0], F[j + 1][0], P[j + 1], P[j]) if s > 0 else (F[j][0], P[j], P[j + 1], F[j + 1][0]))
        return bm
    raise SystemExit(f"Forma desconocida: {f}")


def giro(g): return Euler([rad(a) for a in g], "XYZ").to_quaternion()


def vuela(p, v, u, alto):
    """Trozo suelto: parábola, y al tocar el suelo resbala y se queda."""
    T = (v[2] + math.sqrt(max(0, v[2] ** 2 + 2 * G * max(0, p[2] - alto)))) / G; q = min(u, T); d = 1 - math.exp(-5 * max(0, u - T)); return Vector((p[0] + v[0] * (q + .16 * d), p[1] + v[1] * (q + .16 * d), max(alto, p[2] + v[2] * q - G / 2 * q * q) if u < T else alto)), q + .10 * d


def clave(K, t):
    """Posición y giro del grupo: entre dos claves arranca y frena suave."""
    if t <= K[0][0]: return Vector(K[0][1]), giro(K[0][2])
    for a, b in zip(K, K[1:]):
        if t < b[0]: k = motor.tramo(t, a[0], b[0]); return Vector(a[1]).lerp(Vector(b[1]), k), giro(a[2]).slerp(giro(b[2]), k)
    return Vector(K[-1][1]), giro(K[-1][2])


class Solidos:
    def __init__(s, X, t, piezas, colores, claves=None, **_):
        s.X, s.t, s.K, s.fijos, s.sueltos = X, t, claves, [], []
        if "piedra" not in X._tex: X._tex["piedra"] = motor.material_anime("piedra", (1, 1, 1)) if X.anime else motor.material_objeto("piedra", (1, 1, 1), rug=.8, k=0, relieve=.3)
        mat = X._tex["piedra"]; por = {}
        for p in piezas: (s.sueltos if len(p) > 5 else por.setdefault(p[4], [])).append(p)
        cache = {}
        def malla(f, tam, sem):  # cada forma se modela una vez y se coloca muchas
            k = (f, tuple(round(q, 3) for q in tam), sem if f == "roca" else 0)
            if k not in cache: bm = forma_bm(f, tam, sem); me = bpy.data.meshes.new(f); bm.to_mesh(me); bm.free(); cache[k] = me
            return cache[k]
        for c, L in por.items():
            bm = bmesh.new()
            for i, p in enumerate(L): me = malla(p[0], p[2], i % 7); n = len(bm.verts); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.transform(bm, matrix=Matrix.Translation(p[1]) @ giro(p[3]).to_matrix().to_4x4(), verts=bm.verts[n:])
            o = motor.de_bmesh("decorado", bm, mat); o.color = (*colores[c][:3], colores[c][3] if len(colores[c]) > 3 else 0); o.pass_index = 30; X.anime and motor.contorno(o, X, .05); s.fijos.append(o)
        q = []
        for i, p in enumerate(s.sueltos): o = motor.de_bmesh("trozo", forma_bm(p[0], p[2], i % 9), mat); o.color = (*colores[p[4]][:3], colores[p[4]][3] if len(colores[p[4]]) > 3 else 0); o.pass_index = 30; X.anime and motor.contorno(o, X, .04); q.append((o, p, giro(p[3]).to_matrix().to_4x4(), min(p[2]) * .32))
        s.sueltos = q
    def poner(s, t):
        v = s.t[0] <= t < s.t[1]; B = Matrix()
        if v and s.K: p, q = clave(s.K, t); B = Matrix.Translation(p) @ q.to_matrix().to_4x4()
        for o in s.fijos: o.hide_render = not v; o.matrix_world = B
        for o, p, R, al in s.sueltos:
            u = t - p[5]; o.hide_render = not v or (p[9] == 1 and u <= 0) or (p[9] == -1 and u > 0)
            if o.hide_render: continue
            x, q = vuela(p[1], p[6], u, al) if u > 0 else (Vector(p[1]), 0); o.matrix_world = B @ Matrix.Translation(x) @ Matrix.Rotation(p[8] * q, 4, Vector(p[7])) @ R


class Agua:
    """Lámina de agua que avanza por una rejilla de puntos [fila según la corriente][columna], con vetas de espuma que corren."""
    def __init__(s, X, t, rejilla, llega=.8, flujo=1.0, **_):
        s.t, s.ll, s.fl = t, llega, flujo; s.P = P = np.array(rejilla, float); s.nu, s.nv = nu, nv = P.shape[:2]
        q = [(i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j) for i in range(nu - 1) for j in range(nv - 1)]; me = bpy.data.meshes.new("agua"); me.from_pydata(P.reshape(-1, 3).tolist(), [], q); me.shade_smooth()
        uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", [c for f in q for k in f for c in ((k // nv) / (nu - 1), (k % nv) / (nv - 1))]); me.color_attributes.new("col", "FLOAT_COLOR", "POINT"); s.me = me
        m = bpy.data.materials.new("agua"); N, L, e, sal = motor._nodos(m, "ShaderNodeEmission"); u = N.new("ShaderNodeUVMap"); s.desp = []
        def veta(ex, ey, vel, det):
            mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (ex, ey, 1); L.new(u.outputs[0], mp.inputs[0]); s.desp.append((mp.inputs["Location"], vel * ex)); n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1; n.inputs["Detail"].default_value = det; n.inputs["Distortion"].default_value = .9; L.new(mp.outputs[0], n.inputs["Vector"]); return n.outputs[0]
        a = N.new("ShaderNodeVertexColor"); a.layer_name = "col"; se = N.new("ShaderNodeSeparateColor"); L.new(a.outputs[0], se.inputs[0]); M = lambda o, x, y: motor._mate(N, L, o, x, y)
        v = M("ADD", M("ADD", M("MULTIPLY", veta(3.2, 13, 1.0, 4), .62), M("MULTIPLY", veta(7.5, 46, 1.5, 6), .38)), M("MULTIPLY", se.outputs[0], .34))
        r = N.new("ShaderNodeValToRGB"); r.color_ramp.interpolation = "CONSTANT"; el = r.color_ramp.elements
        while len(el) < 6: el.new(.5)
        for k, (p, c) in zip(el, ((0, (.035, .17, .25)), (.40, (.07, .28, .37)), (.475, (.15, .43, .50)), (.545, (.34, .64, .68)), (.585, (.66, .86, .87)), (.625, (.96, 1, 1)))): k.position = p; k.color = (*c, 1)
        L.new(v, r.inputs[0]); L.new(r.outputs[0], e.inputs[0])
        hu = motor._escala(N, L, M("SUBTRACT", veta(5, 19, .6, 7), M("MULTIPLY", se.outputs[1], .95)), -.004, .004, 0, 1); tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); L.new(hu, mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], sal.inputs[0]); m.surface_render_method = "DITHERED"; s.o = motor.objeto("agua", me, m)  # el borde se deshace en jirones de espuma
    def poner(s, t):
        a, b = s.t; v = a <= t < b; s.o.hide_render = not v
        if not v: return
        f = motor.salida((t - a) / s.ll) * (s.nu - 1); i = np.minimum(np.arange(s.nu), f); i0 = np.floor(i).astype(int); i1 = np.minimum(i0 + 1, s.nu - 1); P = s.P[i0] + (s.P[i1] - s.P[i0]) * (i - i0)[:, None, None]
        c = np.arange(s.nu)[:, None]; j = np.arange(s.nv)[None]; P = P + np.stack([0 * c * j, 0 * c * j, .28 * np.sin(c * 1.1 + j * .9 - t * 9)], -1); s.me.vertices.foreach_set("co", P.astype(np.float32).reshape(-1))
        w = np.clip(1 - (f - c) / 3.0, 0, 1) + np.clip(1 - np.minimum(j, s.nv - 1 - j) / 1.6, 0, 1) * .75 + np.clip(1 - c / 2.0, 0, 1) * .5; q = np.ones((s.nu * s.nv, 4), np.float32); q[:, :3] = np.broadcast_to(np.clip(w, 0, 1), (s.nu, s.nv)).reshape(-1, 1); fr = np.clip(1 - (f - c) / 2.2, 0, 1) if f < s.nu - 1.01 else 0 * c; q[:, 1] = np.broadcast_to(np.maximum(fr, np.clip(1 - np.minimum(j, s.nv - 1 - j) / 1.3, 0, 1)), (s.nu, s.nv)).reshape(-1); s.me.color_attributes["col"].data.foreach_set("color", q.reshape(-1)); s.me.update()
        for d, vel in s.desp: d.default_value = (-vel * s.fl * t, 0, 0)


class Burbuja:
    """Cúpula de energía translúcida que crece: orilla brillante, vetas largas y lo de detrás teñido."""
    def __init__(s, X, t, pos, radio, **_):
        s.t, s.p, s.r = t, Vector(pos), radio; bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=1); m = bpy.data.materials.new("burbuja"); N, L, e, sal = motor._nodos(m, "ShaderNodeEmission"); M = lambda o, x, y: motor._mate(N, L, o, x, y); P = X.P["brillo"]
        lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .5; bo = motor._escala(N, L, lw.outputs["Facing"], .80, .97, 0, 1); co = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (5, 5, 1.1); mp.inputs["Rotation"].default_value = (.3, .5, 0); L.new(co.outputs["Object"], mp.inputs[0]); s.d = mp.inputs["Location"]
        ve = motor._ruido3(N, L, mp.outputs[0], 1.4, 5, .5, .8); g = motor._escala(N, L, ve, .52, .60, 0, .42); L.new(motor._mix(N, L, M("MINIMUM", M("ADD", bo, g), 1.0), (*[q * .62 for q in P], 1), (*motor.mezcla(P, (1, 1, 1), .72), 1)), e.inputs[0]); e.inputs[1].default_value = 1.0
        tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (*motor.mezcla(P, (1, 1, 1), .35), 1); mx = N.new("ShaderNodeMixShader"); L.new(M("MINIMUM", M("ADD", M("ADD", .40, M("MULTIPLY", bo, .5)), M("MULTIPLY", g, .8)), .95), mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], sal.inputs[0]); m.surface_render_method = "BLENDED"; m.use_backface_culling = True; s.o = motor.de_bmesh("burbuja", bm, m, liso=True, sombra=False)
    def poner(s, t):
        s.o.hide_render = not s.t[0] < t < s.t[1]; K = s.r; r = K[0][1] if t <= K[0][0] else K[-1][1]
        for a, b in zip(K, K[1:]):
            if a[0] < t <= b[0]: r = a[1] + (b[1] - a[1]) * motor.tramo(t, a[0], b[0])
        s.o.matrix_world = Matrix.Translation(s.p) @ Matrix.Scale(max(.01, r), 4); s.d.default_value = (0, 0, t * .35)


CAPAS = dict(solidos=Solidos, agua=Agua, burbuja=Burbuja, sol=lambda X, t, fuerza=1.0, **_: motor.EnPantalla(X, t[0], t[1] - t[0], fuerza, clase="sol"))
