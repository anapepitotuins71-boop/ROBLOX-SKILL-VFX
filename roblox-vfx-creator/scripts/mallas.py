"""Pasa a Roblox la geometría que se ve en Blender: cuerpos, ropa, armas, decorado, terreno y cielo.
Cada malla lleva su línea de tinta, su sombra de contacto y su color por vértice, así que no hay que subir nada.
La usa exportar.py; el servidor la monta con Efecto.preparar()."""
import base64, math, os
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import motor

K = np.array(((0, -1, 0), (0, 0, 1), (-1, 0, 0)), float)   # ejes de un miembro -> ejes de una pieza de Roblox
C = np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0)), float)    # mundo de Blender -> mundo de Roblox
TINTA = (.004, .003, .006)
srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.clip(x, 1e-6, None) ** (1 / 2.4) - .055)
# Blender revela con AgX, que levanta los tonos oscuros; Roblox no. Medido comparando las mismas zonas en los dos.
revela = lambda x: np.clip(srgb(np.clip(x, 0, 1)), 0, 1) ** .72
MAX_T = 9000  # triángulos por malla (Roblox admite 20.000)


def leer(me, M=Matrix(), color=(1, 1, 1), max_t=None):
    """Vértices, triángulos y color de una malla. Los cantos vivos separan vértices para que Roblox sombree igual."""
    if max_t and len(me.polygons):
        me.calc_loop_triangles(); n = len(me.loop_triangles)
        if n > max_t:
            o = bpy.data.objects.new("_dec", me); bpy.context.scene.collection.objects.link(o); d = o.modifiers.new("d", "DECIMATE"); d.ratio = max_t / n
            dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); bpy.data.objects.remove(o)
    me.calc_loop_triangles(); nt = len(me.loop_triangles)
    if not nt: return None
    lp = np.empty(nt * 3, int); me.loop_triangles.foreach_get("loops", lp); vi = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", vi)
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); no = np.empty(len(me.loops) * 3); me.corner_normals.foreach_get("vector", no); no = no.reshape(-1, 3)
    mi = np.empty(nt, int); me.loop_triangles.foreach_get("material_index", mi); tinta = np.repeat(mi == 1, 3)
    clave = np.column_stack([vi[lp], np.round(no[lp] * 6).astype(int), tinta]); u, pri, inv = np.unique(clave, axis=0, return_index=True, return_inverse=True)
    R = np.array(M); P = co[vi[lp[pri]]] @ R[:3, :3].T + R[:3, 3]; T = inv.reshape(-1, 3)
    if np.linalg.det(R[:3, :3]) < 0: T = T[:, ::-1]
    N = no[lp[pri]] @ np.linalg.inv(R[:3, :3]); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    col = np.tile(np.array(color, float)[:3], (len(P), 1)); ti = tinta[pri]; col[ti] = TINTA
    q = P[T]; T = T[np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) > 1e-7]
    return dict(P=P, T=T, c=col, N=N, tinta=ti)


def junta(L):
    L = [q for q in L if q and len(q["T"])]
    if not L: return None
    b = np.cumsum([0] + [len(q["P"]) for q in L[:-1]]); return dict(P=np.concatenate([q["P"] for q in L]), T=np.concatenate([q["T"] + k for q, k in zip(L, b)]), c=np.concatenate([q["c"] for q in L]), N=np.concatenate([q["N"] for q in L]), tinta=np.concatenate([q["tinta"] for q in L]))


def sombra(m, dist=.55, fuerza=.5, n=14):
    """Oclusión: oscurece las juntas y lo que queda bajo la ropa, como el sombreado de Blender."""
    so = ~m["tinta"][m["T"][:, 0]]
    if not so.any(): return m
    b = BVHTree.FromPolygons(m["P"].tolist(), m["T"][so].tolist()); g = np.random.default_rng(5); D = g.normal(size=(n, 3)); D /= np.linalg.norm(D, axis=1, keepdims=True)
    for i in np.flatnonzero(~m["tinta"]):
        nv = m["N"][i]; o = Vector(m["P"][i] + nv * .015); q = 0
        for d in D:
            d = d + nv * 1.05; h = b.ray_cast(o, Vector(d).normalized(), dist)
            if h[0] is not None: q += 1 - h[3] / dist
        m["c"][i] *= 1 - fuerza * min(1, q / n * 1.5)
    return m


def trozos(clave, m, ejes, max_t=MAX_T, linea=None):
    """Malla -> texto. Si es grande la parte en varias, cada una por debajo del límite. La línea de tinta va aparte:
    envuelve la pieza, y en la misma malla le haría sombra a ella misma."""
    if not m or not len(m["T"]): return []
    if linea is None: ti = m["tinta"][m["T"][:, 0]]; return trozos(clave, {**m, "T": m["T"][~ti]}, ejes, max_t, False) + trozos(clave, {**m, "T": m["T"][ti]}, ejes, max_t, True)
    out = []; T = m["T"]
    if len(T) > max_t: ce = m["P"][T].mean(1); T = T[np.argsort(np.round(ce[:, 0] / 12) * 1e4 + ce[:, 1])]
    for i in range(0, len(T), max_t):
        t = T[i:i + max_t]; us, inv = np.unique(t, return_inverse=True); P = m["P"][us] @ ejes.T; t = inv.reshape(-1, 3); lo, hi = P.min(0), P.max(0); tam = np.maximum(hi - lo, .001)
        q = np.round((P - lo) / tam * 65535).astype("<u2"); col = np.round((np.clip(srgb(np.clip(m["c"][us], 0, 1)), 0, 1) if clave == "cielo" else np.where(m["tinta"][us][:, None], 0.02, revela(m["c"][us]))) * 255).astype(np.uint8)
        b = np.empty((len(P), 9), np.uint8); b[:, :6] = q.view(np.uint8).reshape(-1, 6); b[:, 6:] = col
        out.append(dict(k=clave, l=linea, i=i // max_t, lo=lo, tam=tam, nv=len(P), nt=len(t), v=base64.b64encode(b.tobytes()).decode(), t=base64.b64encode(t.astype("<u2").tobytes()).decode()))
    return out


def de_actor(A, articulado):
    """Una malla opaca y otra luminosa por miembro: cuerpo, ropa y arma juntos, en los ejes del miembro."""
    out = []; A.poner(0); por = {}
    pon = lambda m, o, luz: por.setdefault((m, luz), []).append(leer(o.data, A.f[m].inverted() @ o.matrix_world, tuple(o.color)[:3], 420))
    for m, o in A.obj.items(): pon(m, o, False)
    for (o, m, _), a in zip(A.piezas, A.lista): pon(m, o, a[6] > 0)
    for o in A.armas: pon("abd" if A.art else "bd", o, o.color[3] > .2)
    for (m, luz), L in por.items():
        q = junta(L)
        if q: out += trozos(f"{'luz' if luz else 'cuerpo'}_{A.id}_{m}", q if luz else sombra(q), K)
    return out


def de_solidos(S, i):
    """El decorado que se rompe: lo fijo va unido por color y cada trozo suelto aparte, en su propio centro."""
    out = []
    for j, o in enumerate(S.fijos): out += trozos(f"fijo_{i}_{j}", leer(o.data, Matrix(), tuple(o.color)[:3]), C)
    for j, (o, *_) in enumerate(S.sueltos): out += trozos(f"suelto_{i}_{j + 1}", leer(o.data, Matrix(), tuple(o.color)[:3], 260), C)
    return out


def _motas(P, esc=.22, sem=3):
    from mathutils import noise
    return np.array([noise.fractal(Vector((x * esc, y * esc, z * esc + sem)), .9, 2.1, 5) for x, y, z in P])


def de_lugar(E):
    """Terreno, rocas, cantos y matas que hay en la escena, aligerados según lo que se repiten."""
    sc = E.sc; L = {}; out = []; n = {}
    for o in sc.objects:
        r = o.name.split(".")[0]
        if o.type == "MESH" and (r[:5] in ("aguja", "canto") or r[:4] == "mata" or r == "cordillera"): n[o.data.name] = n.get(o.data.name, 0) + 1; L.setdefault("aguja" if r[:5] == "aguja" else "canto" if r[:5] == "canto" else "mata" if r[:4] == "mata" else r, []).append(o)
    for r, obs in L.items():
        tope = dict(aguja=11000, canto=7000, mata=5000, cordillera=5000)[r]
        if r == "mata": obs = obs[::2]
        por = max(12, tope // len(obs)); cache = {}; q = []
        for o in obs:
            if o.data.name not in cache: cache[o.data.name] = leer(o.data, Matrix(), (1, 1, 1), por)
            b = cache[o.data.name]; R = np.array(o.matrix_world); P = b["P"] @ R[:3, :3].T + R[:3, 3]; N = b["N"] @ np.linalg.inv(R[:3, :3]); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
            c = b["c"] * np.array(tuple(o.color)[:3]) if not b["tinta"].any() else np.where(b["tinta"][:, None], TINTA, np.array(tuple(o.color)[:3])); q.append(dict(P=P, T=b["T"], c=c, N=N, tinta=b["tinta"]))
        m = junta(q)
        if r in ("aguja", "cordillera"): m["c"] = m["c"] * np.clip(1 + .5 * _motas(m["P"], .12), .6, 1.4)[:, None]
        out += trozos("lugar_" + r, m, C)
    s = sc.objects.get("suelo_cerca")
    if s:  # el terreno de cerca, con las mismas ondulaciones y manchas
        me = s.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); g = int(round(len(co) ** .5)); k = max(1, (g - 1) // 75); G = co.reshape(g, g, 3)[::k, ::k]; h = G.shape[0]; P = G.reshape(-1, 3); i = np.arange(h * h).reshape(h, h); a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
        T = np.concatenate([np.column_stack([a, b, c]), np.column_stack([a, c, d])]); q = P[T[0]]
        if np.cross(q[1] - q[0], q[2] - q[0])[2] < 0: T = T[:, ::-1]
        col = np.array(E.lugar["suelo"]) * np.clip(1 + .9 * _motas(P, .16) + .4 * _motas(P, .9, 9), .45, 1.6)[:, None]; borde = np.clip((np.abs(P[:, :2]).max(1) - 34) / 11, 0, 1)[:, None]; col = col * (1 - borde) + np.array(E.lugar["suelo"]) * borde
        out += trozos("lugar_suelo", dict(P=P, T=T, c=col, N=np.tile((0, 0, 1.), (len(P), 1)), tinta=np.zeros(len(P), bool)), C, 12000)
    return out


def cielo(E, dirt, nu=144, nv=54, R=1000):
    """Fotografía el cielo de Blender en seis caras y lo pinta sobre una cúpula."""
    sc = E.sc; ocultos = [o for o in sc.objects if o.type != "CAMERA" and not o.hide_render]; antes = (sc.render.resolution_x, sc.render.resolution_y, sc.camera.data.angle, sc.camera.matrix_world.copy(), sc.camera.data.dof.use_dof, sc.eevee.taa_render_samples)
    for o in ocultos: o.hide_render = True
    S = 512; sc.render.resolution_x = sc.render.resolution_y = S; sc.camera.data.dof.use_dof = False; sc.camera.data.angle = math.radians(92); sc.eevee.taa_render_samples = 4; caras = []
    for i, d in enumerate(((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1))):
        M = Vector(d).to_track_quat("-Z", "Y").to_matrix(); sc.camera.matrix_world = M.to_4x4(); r = os.path.join(dirt, f"_cielo{i}.png"); sc.render.filepath = r; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(r, check_existing=False); b = np.empty(S * S * 4, np.float32); im.pixels.foreach_get(b); bpy.data.images.remove(im); os.remove(r); caras.append((np.array(M), b.reshape(S, S, 4)[..., :3]))
    P, T = [], []
    for j in range(nv + 1):
        el = math.radians(-7 + 97 * (j / nv) ** 1.35)
        for i in range(nu): a = i / nu * math.tau; P.append((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
    for j in range(nv):
        for i in range(nu): a, b, c, d = j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i; T += [(a, c, b), (a, d, c)]
    P = np.array(P); col = np.zeros_like(P); mejor = np.full(len(P), -9.); f = 1 / math.tan(math.radians(46)); Q = P.copy(); Q[:, 2] = np.maximum(Q[:, 2], .012)
    for M, im in caras:
        l = Q @ M; z = -l[:, 2]; ok = z > mejor; z_ = np.maximum(z, 1e-3); x = np.clip(((l[:, 0] / z_ * f + 1) / 2 * S).astype(int), 0, S - 1); y = np.clip(((l[:, 1] / z_ * f + 1) / 2 * S).astype(int), 0, S - 1); col[ok] = im[y[ok], x[ok]]; mejor[ok] = z[ok]
    g = col.mean(1, keepdims=True); col = np.clip((g + (col - g) * .97) * (.99, .96, .95), 0, 1)  # el retoque final del vídeo apaga y templa el cielo
    lin = np.where(col <= .04045, col / 12.92, ((col + .055) / 1.055) ** 2.4)
    for o in ocultos: o.hide_render = False
    sc.render.resolution_x, sc.render.resolution_y, sc.camera.data.angle, sc.camera.matrix_world, sc.camera.data.dof.use_dof, sc.eevee.taa_render_samples = antes
    return trozos("cielo", dict(P=P * R, T=np.array(T), c=lin, N=-P, tinta=np.zeros(len(P), bool)), C, 8000)


def todo(E, e, dirt):
    out = []
    for A in E.act.values(): out += de_actor(A, A.art)
    for i, c in enumerate(e["capas"]):
        if c["tipo"] == "solidos": out += de_solidos(E.capas[i], i + 1)
    if any(c["tipo"] in ("escombros", "levitar") for c in e["capas"]):  # piedras de tamaño unidad: el juego las escala y las tiñe
        import detalle
        for k in range(5): me = bpy.data.meshes.new("p"); b = detalle.piedra(.5, 60 + k, 2); b.to_mesh(me); b.free(); me.shade_smooth(); me.set_sharp_from_angle(angle=.5); out += trozos(f"piedra_{k + 1}", leer(me), C)
    if E.lugar: out += de_lugar(E); E.poner(0); out += cielo(E, dirt)
    return out


def escribir(L, dirt):
    """Mallas/M1.luau, M2.luau…: cada módulo por debajo del límite de 200.000 caracteres de Roblox."""
    d = os.path.join(dirt, "Mallas"); os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        if f[0] == "M" and f.endswith(".luau"): os.remove(os.path.join(d, f))
    n = lambda v: "{" + ",".join(f"{x:.5g}" for x in v) + "}"; mod = [[]]; tam = 0
    for q in L:
        s = f'\t{{ k = "{q["k"]}",{" l = true," if q["l"] else ""} lo = {n(q["lo"])}, tam = {n(q["tam"])}, nv = {q["nv"]}, nt = {q["nt"]}, v = "{q["v"]}", t = "{q["t"]}" }},'
        if len(s) > 195000: raise SystemExit(f"Malla demasiado grande: {q['k']} ({len(s)})")
        if tam + len(s) > 190000: mod.append([]); tam = 0
        mod[-1].append(s); tam += len(s) + 1
    for i, m in enumerate(mod): open(os.path.join(d, f"M{i + 1}.luau"), "w").write("-- Geometría de Blender. Generado por exportar.py: no editar.\nreturn {\n" + "\n".join(m) + "\n}\n")
    return len(mod)
