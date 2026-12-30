"""Motor de VFX en Blender: capas que se colocan en cualquier instante t (sin fotogramas clave)."""
import math, os, random
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector, Quaternion, noise
import detalle, personajes

rad = math.radians
suave = lambda x: (lambda c: c * c * (3 - 2 * c))(min(1.0, max(0.0, x)))
def tramo(t, a, b): return suave((t - a) / max(1e-6, b - a))
def salida(x): return 1 - (1 - min(1, max(0, x))) ** 3
def mezcla(a, b, k): return tuple(x + (y - x) * k for x, y in zip(a, b))
def ventana(t, a, b, entra=.25, sale=.5): return tramo(t, a, a + entra) * (1 - tramo(t, b - sale, b))


# ---------- materiales ----------
def _nodos(m, tipo):
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    s = N.new("ShaderNodeOutputMaterial"); b = N.new(tipo)
    L.new(b.outputs[0], s.inputs[0])
    return N, L, b, s


def material(nombre, color, rug=.55, metal=0.0, emite=None, fuerza=0.0):
    m = bpy.data.materials.new(nombre)
    N, L, b, _ = _nodos(m, "ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rug; b.inputs["Metallic"].default_value = metal
    if emite: b.inputs["Emission Color"].default_value = (*emite, 1); b.inputs["Emission Strength"].default_value = fuerza
    m.diffuse_color = (*color, 1)
    return m


def _mate(N, L, op, a, b):
    m = N.new("ShaderNodeMath"); m.operation = op
    for k, v in enumerate((a, b)):
        if isinstance(v, (int, float)): m.inputs[k].default_value = v
        else: L.new(v, m.inputs[k])
    return m.outputs[0]


def _ruido3(N, L, vec, esc, det=6, rug=.55, dist=0.0):
    n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = esc; n.inputs["Detail"].default_value = det; n.inputs["Roughness"].default_value = rug; n.inputs["Distortion"].default_value = dist
    L.new(vec, n.inputs["Vector"]); return n.outputs[0]


def _escala(N, L, v, a, b, c, d):
    m = N.new("ShaderNodeMapRange")
    for k, x in enumerate((a, b, c, d)): m.inputs[k + 1].default_value = x
    L.new(v, m.inputs[0]); return m.outputs[0]


def material_objeto(nombre, brillo, metal=0.0, rug=.4, k=16.0, relieve=.12, ao=.7, calor=0.0):
    """Color por objeto (rgb), emisión (alfa · k) y calor del borde (índice de objeto, 0-100).
    Encima lleva lo que separa un material de un color plano: manchas, rugosidad desigual,
    relieve fino, oclusión en las juntas y energía que se filtra por los bordes de cada pieza."""
    m = bpy.data.materials.new(nombre)
    N, L, b, _ = _nodos(m, "ShaderNodeBsdfPrincipled")
    o = N.new("ShaderNodeObjectInfo"); co = N.new("ShaderNodeTexCoord")
    az = N.new("ShaderNodeVectorMath"); az.operation = "ADD"; L.new(co.outputs["Object"], az.inputs[0]); L.new(o.outputs["Random"], az.inputs[1]); v = az.outputs[0]
    gr, fi = _ruido3(N, L, v, 1.6, 7), _ruido3(N, L, v, 16, 9, .68)
    oc = N.new("ShaderNodeAmbientOcclusion"); oc.inputs["Distance"].default_value = .55; oc.samples = 8
    tono = _mate(N, L, "MULTIPLY", _escala(N, L, gr, .3, .72, .72, 1.18), _mate(N, L, "MULTIPLY", _escala(N, L, fi, .35, .7, .90, 1.06), _escala(N, L, oc.outputs["AO"], 0, 1, 1 - ao, 1)))
    vm = N.new("ShaderNodeVectorMath"); vm.operation = "SCALE"; L.new(o.outputs["Color"], vm.inputs[0]); L.new(tono, vm.inputs["Scale"]); L.new(vm.outputs[0], b.inputs["Base Color"])
    L.new(_escala(N, L, _mate(N, L, "ADD", _mate(N, L, "MULTIPLY", gr, .6), _mate(N, L, "MULTIPLY", fi, .4)), .32, .68, max(.06, rug - .17), min(1, rug + .2)), b.inputs["Roughness"])
    # relieve: ondulación amplia + poro fino
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = relieve; bp.inputs["Distance"].default_value = .06; L.new(_mate(N, L, "ADD", gr, _mate(N, L, "MULTIPLY", fi, .35)), bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
    b.inputs["Metallic"].default_value = metal
    if not metal: b.inputs["Coat Weight"].default_value = .12; b.inputs["Coat Roughness"].default_value = .35
    lw = N.new("ShaderNodeLayerWeight"); filo = _mate(N, L, "MULTIPLY", _mate(N, L, "POWER", lw.outputs["Facing"], 4.0), .16)
    em = _mate(N, L, "MULTIPLY", _mate(N, L, "MULTIPLY", o.outputs["Alpha"], k), _escala(N, L, _ruido3(N, L, v, 3.2, 8, .6, .7), .34, .68, .35, 1.35))
    if calor:
        at = N.new("ShaderNodeAttribute"); at.attribute_name = "borde"; bo = _mate(N, L, "POWER", at.outputs["Fac"], 2.3)
        em = _mate(N, L, "ADD", em, _mate(N, L, "MULTIPLY", _mate(N, L, "MULTIPLY", bo, _mate(N, L, "DIVIDE", o.outputs["Object Index"], 100)), _mate(N, L, "MULTIPLY", _escala(N, L, fi, .35, .65, .45, 1.3), calor)))
    # cuerpo incandescente: poca energía = color saturado y oscuro; mucha = casi blanco
    osc = [x ** 1.7 for x in brillo]; L.new(_rampa(N, L, _mate(N, L, "DIVIDE", em, 9.0), [(0, osc), (.30, brillo), (1, mezcla(brillo, (1, 1, 1), .55))]), b.inputs["Emission Color"])
    L.new(em, b.inputs["Emission Strength"])
    return m


def material_anime(nombre, brillo, k=6.0, roca=False):
    """Dibujo animado con superficie: cuatro tonos, manchas, trama fina, arañazos, juntas oscuras y brillo recortado.
    El índice del objeto dice de qué está hecho: 0 tela, 40 cuero, 100 metal."""
    m = bpy.data.materials.new(nombre); N, L, d, sal = _nodos(m, "ShaderNodeBsdfDiffuse"); M = lambda q, a, c: _mate(N, L, q, a, c); R = lambda v, *q: _escala(N, L, v, *q); o = N.new("ShaderNodeObjectInfo"); co = N.new("ShaderNodeTexCoord"); v = co.outputs["Object"]; me = M("DIVIDE", o.outputs["Object Index"], 100)
    gr, fi = _ruido3(N, L, v, .22 if roca else 1.7, 7, .6), _ruido3(N, L, v, 1.6 if roca else 15, 8, .66); mp = N.new("ShaderNodeMapping"); L.new(v, mp.inputs[0]); mp.inputs["Scale"].default_value = (.35, .35, 5.5) if roca else (46, 46, 5); ve = _ruido3(N, L, mp.outputs[0], 1, 4, .5)
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .55 if roca else .20; bp.inputs["Distance"].default_value = .55 if roca else .035; L.new(M("ADD", M("MULTIPLY", fi, .6), M("MULTIPLY", ve, .5)), bp.inputs["Height"]); L.new(bp.outputs[0], d.inputs["Normal"]); d.inputs[0].default_value = (.8, .8, .8, 1)
    sr = N.new("ShaderNodeShaderToRGB"); L.new(d.outputs[0], sr.inputs[0]); bw = N.new("ShaderNodeRGBToBW"); L.new(sr.outputs[0], bw.inputs[0]); t = _rampa(N, L, M("ADD", bw.outputs[0], M("MULTIPLY", M("SUBTRACT", fi, .5), .05)), [(.03, (.20, .20, .33)), (.10, (.34, .34, .47)), (.13, (.60, .60, .69)), (.34, (.74, .74, .79)), (.40, (.97, .97, .97)), (.80, (1.10, 1.08, 1.03))])
    oc = N.new("ShaderNodeAmbientOcclusion"); oc.inputs["Distance"].default_value = 3.0 if roca else .42; oc.samples = 6; tex = M("MULTIPLY", M("MULTIPLY", R(gr, .3, .7, .80, 1.16), R(ve, .3, .7, .88 if not roca else .70, 1.08 if not roca else 1.20)), M("MULTIPLY", R(fi, .3, .7, .90, 1.08), R(oc.outputs["AO"], .35, 1, .52, 1))); ara = M("MULTIPLY", R(_ruido3(N, L, v, 5.2, 9, .75, 1.5), .615, .64, 0, .34), me)
    mu = N.new("ShaderNodeVectorMath"); mu.operation = "MULTIPLY"; L.new(o.outputs["Color"], mu.inputs[0]); L.new(t, mu.inputs[1]); e1 = N.new("ShaderNodeVectorMath"); e1.operation = "SCALE"; L.new(mu.outputs[0], e1.inputs[0]); L.new(M("ADD", tex, ara), e1.inputs["Scale"])
    gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = .32; L.new(bp.outputs[0], gl.inputs["Normal"]); s2 = N.new("ShaderNodeShaderToRGB"); L.new(gl.outputs[0], s2.inputs[0]); b2 = N.new("ShaderNodeRGBToBW"); L.new(s2.outputs[0], b2.inputs[0]); bri = M("MULTIPLY", R(b2.outputs[0], .34, .46, 0, .42), me)
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .35; f = R(lw.outputs["Facing"], .72, .80, 0, .0 if roca else .42); c2 = N.new("ShaderNodeVectorMath"); c2.operation = "ADD"; L.new(o.outputs["Color"], c2.inputs[0]); c2.inputs[1].default_value = [.10 * q for q in brillo]; c = N.new("ShaderNodeVectorMath"); c.operation = "SCALE"; L.new(c2.outputs[0], c.inputs[0]); L.new(M("ADD", M("ADD", f, bri), M("MULTIPLY", o.outputs["Alpha"], k)), c.inputs["Scale"])
    ad = N.new("ShaderNodeVectorMath"); ad.operation = "ADD"; L.new(e1.outputs[0], ad.inputs[0]); L.new(c.outputs[0], ad.inputs[1]); e = N.new("ShaderNodeEmission"); L.new(ad.outputs[0], e.inputs[0]); L.new(e.outputs[0], sal.inputs[0]); return m


def contorno(o, X, an=.045):
    """Casco invertido dentro de la misma malla: línea negra que sigue la silueta."""
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.normal_update(); V = {v: bm.verts.new(v.co + v.normal * an) for v in bm.verts[:]}
    for f in [f for f in bm.faces if f.verts[0] in V]: q = bm.faces.new([V[v] for v in f.verts][::-1]); q.material_index = 1; q.smooth = True
    bm.to_mesh(me); bm.free(); me.materials.append(X.mat_linea)


def material_luz(nombre, fuerza=6.0, atributo=True, color=(1, 1, 1), velo=False, tubo=False, flujo=None):
    """Emisión con color y alfa por vértice ('col'). velo = suma luz sin tapar (aditivo)."""
    m = bpy.data.materials.new(nombre)
    N, L, e, s = _nodos(m, "ShaderNodeEmission")
    e.inputs["Strength"].default_value = fuerza; e.inputs["Color"].default_value = (*color, 1)
    tr = N.new("ShaderNodeBsdfTransparent")
    if atributo:
        a = N.new("ShaderNodeVertexColor"); a.layer_name = "col"; L.new(a.outputs["Color"], e.inputs["Color"])
        if velo:
            mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = fuerza
            # vetas que fluyen por la superficie: sin ellas la energía parece plástico
            uv = N.new("ShaderNodeUVMap"); mp = N.new("ShaderNodeMapping"); no = N.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1; no.inputs["Detail"].default_value = 7; no.inputs["Distortion"].default_value = .8
            mp.inputs["Scale"].default_value = (26, 7, 1) if tubo else (34, 3.2, 1)
            L.new(uv.outputs[0], mp.inputs[0]); L.new(mp.outputs[0], no.inputs["Vector"]); rg = N.new("ShaderNodeMapRange"); rg.inputs[1].default_value = .36; rg.inputs[2].default_value = .70; rg.inputs[3].default_value = .10; rg.inputs[4].default_value = 1.7; L.new(no.outputs[0], rg.inputs[0])
            if flujo is not None: flujo.append(mp.inputs["Location"])
            v = N.new("ShaderNodeMath"); v.operation = "MULTIPLY"; L.new(a.outputs["Alpha"], v.inputs[0]); L.new(rg.outputs[0], v.inputs[1]); val = v.outputs[0]
            if tubo:  # borde que se desvanece: volumen de luz en vez de cristal
                lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .5; un = N.new("ShaderNodeMath"); un.operation = "SUBTRACT"; un.inputs[0].default_value = 1; L.new(lw.outputs["Facing"], un.inputs[1])
                po = N.new("ShaderNodeMath"); po.operation = "POWER"; po.inputs[1].default_value = 1.9; L.new(un.outputs[0], po.inputs[0]); w = N.new("ShaderNodeMath"); w.operation = "MULTIPLY"; L.new(val, w.inputs[0]); L.new(po.outputs[0], w.inputs[1]); val = w.outputs[0]
            L.new(val, mu.inputs[0]); L.new(mu.outputs[0], e.inputs["Strength"])
            su = N.new("ShaderNodeAddShader"); L.new(e.outputs[0], su.inputs[0]); L.new(tr.outputs[0], su.inputs[1]); L.new(su.outputs[0], s.inputs[0])
        else:
            mx = N.new("ShaderNodeMixShader"); L.new(a.outputs["Alpha"], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], s.inputs[0])
        m.surface_render_method = "BLENDED"
    m.use_backface_culling = False
    return m


# ---------- mallas ----------
def objeto(nombre, me, mat=None, sombra=True):
    o = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    o.visible_shadow = sombra
    return o


def con_borde(bm, ancho=.052):
    """Anillo interior en cada cara con atributo 'borde' (1 en la arista, 0 dentro): por ahí se filtra el calor."""
    c = bm.verts.layers.float.new("borde")  # antes de guardar vértices: crear una capa invalida las referencias
    bm.normal_update(); libres, grupos = set(bm.faces), []
    while libres:  # las caras de una misma curva forman un solo grupo: el borde va en la arista viva, no en cada faceta
        cola = [libres.pop()]; g = []
        while cola:
            f = cola.pop(); g.append(f)
            for e in f.edges:
                for q in e.link_faces:
                    if q in libres and q.normal.dot(f.normal) > .93: libres.discard(q); cola.append(q)
        grupos.append(g)
    dentro = set()
    for g in grupos:
        a = sum(f.calc_area() for f in g)
        if a > .006: bmesh.ops.inset_region(bm, faces=g, thickness=min(ancho, .22 * math.sqrt(a)), use_even_offset=True, use_boundary=True); dentro |= {v for f in g for v in f.verts}
    for v in bm.verts: v[c] = 0.0 if v in dentro else 1.0
    return bm


def de_bmesh(nombre, bm, mat=None, liso=False, **k):
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    if liso is not None: me.shade_smooth()
    if liso is False: me.set_sharp_from_angle(angle=rad(30))
    return objeto(nombre, me, mat, **k)


def _caja_bm(tam, bisel=.05):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*tam, 1)))
    if bisel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bisel, segments=2, profile=.6, affect="EDGES")
    return bm


def _cabeza_bm():
    bm = bmesh.new(); r, h, c = .61, .6, .2
    v = [bm.verts.new((math.cos(a) * rr, math.sin(a) * rr, z)) for rr, z in ((r - c, -h), (r - .05, -h + .07), (r, -h + c), (r, h - c), (r - .05, h - .07), (r - c, h)) for a in [i * math.tau / 32 for i in range(32)]]
    for k in range(5):
        for i in range(32): bm.faces.new((v[k * 32 + i], v[k * 32 + (i + 1) % 32], v[k * 32 + 32 + (i + 1) % 32], v[k * 32 + 32 + i]))
    bm.faces.new(v[:32][::-1]); bm.faces.new(v[-32:])
    return bm


# R6 mirando a +X: (tamaño, pivote en el torso, centro respecto al pivote)
MIEMBROS = {
    "torso": ((1, 2, 2), None, None),
    "cabeza": (None, (0, 0, 1), (0, 0, .6)),
    "bi": ((1, 1, 2), (0, 1.5, .5), (0, 0, -.5)), "bd": ((1, 1, 2), (0, -1.5, .5), (0, 0, -.5)),
    "pi": ((1, 1, 2), (0, .5, -1), (0, 0, -1)), "pd": ((1, 1, 2), (0, -.5, -1), (0, 0, -1)),
}


def forma(m, k=1.0, bisel=.05):
    if m == "cabeza":
        bm = _cabeza_bm(); bmesh.ops.scale(bm, vec=(k, k, k), verts=bm.verts); return bm
    return _caja_bm([s - 2 * .5 * (1 - k) * 1.0 for s in MIEMBROS[m][0]], bisel)


# Cuerpo articulado (peleas): (tamaño, centro de la caja dentro de su marco). El codo está en el centro del brazo y la rodilla en
# el de la pierna, así las piezas de ropa pensadas para el cuerpo simple siguen valiendo.
ARTICULADO = {
    "torso": ((1.02, 2.04, 1.36), (0, 0, .32)), "cadera": ((.96, 1.88, .74), (0, 0, -.64)), "cabeza": ((1.2, 1.2, 1.2), (0, 0, 0)),
    "bi": ((.92, .90, 1.06), (0, 0, .49)), "bd": ((.92, .90, 1.06), (0, 0, .49)), "abi": ((.84, .84, .92), (0, 0, -.40)), "abd": ((.84, .84, .92), (0, 0, -.40)),
    "pi": ((.98, .92, 1.08), (0, 0, .48)), "pd": ((.98, .92, 1.08), (0, 0, .48)), "ppi": ((.88, .86, 1.02), (0, 0, -.49)), "ppd": ((.88, .86, 1.02), (0, 0, -.49)),
}
PUNO, PIE = Vector((0, 0, -1.18)), Vector((.2, 0, -.95))  # nudillos y suela


def cajas(f):
    """(tamaño, centro) de cada pieza de una pose, sea el cuerpo simple o el articulado."""
    return ARTICULADO if "abi" in f else {m: (v[0] or (1.2, 1.2, 1.2), (0, 0, 0)) for m, v in MIEMBROS.items()}


W_REB, D_REB = 14.0, 7.0  # rebote al llegar: frecuencia y amortiguación


def canal(ts, xs, t, lim, g=.5):
    """Curva continua en posición y velocidad por todas las claves. Solo frena donde el valor cambia de sentido o se
    detiene; ahí llega con algo de velocidad y la disipa con un rebote amortiguado. Es función pura de t."""
    n = len(ts)
    if t <= ts[0] or n == 1: return xs[0]
    d = [(xs[k + 1] - xs[k]) / max(1e-6, ts[k + 1] - ts[k]) for k in range(n - 1)]; s = 0.0
    for k in range(1, n):
        u = t - ts[k]
        hu = min(1.3, ts[k + 1] - ts[k]) if k < n - 1 else 1.3
        if 0 < u < hu and (k == n - 1 or d[k - 1] * d[k] <= 0): s += max(-lim, min(lim, g * d[k - 1])) * math.sin(W_REB * u) * math.exp(-D_REB * u) / W_REB * (1 - u / hu) ** 2
    if t >= ts[-1]: return xs[-1] + s
    k = next(q for q in range(n - 1) if t <= ts[q + 1]); h = ts[k + 1] - ts[k]; u = (t - ts[k]) / h
    m0 = 0.0 if k == 0 or d[k - 1] * d[k] <= 0 else 2 * d[k - 1] * d[k] / (d[k - 1] + d[k])
    if k == n - 2 or d[k] * d[k + 1] <= 0: m1 = 2.0 * d[k] if h < .3 else max(-lim, min(lim, g * d[k]))  # golpe: llega acelerando
    else: m1 = 2 * d[k] * d[k + 1] / (d[k] + d[k + 1])
    return xs[k] * (2 * u ** 3 - 3 * u * u + 1) + m0 * h * (u ** 3 - 2 * u * u + u) + xs[k + 1] * (3 * u * u - 2 * u ** 3) + m1 * h * (u ** 3 - u * u) + s


RETRASO = dict(pos=0, giro=0, incl=0, bd=0, pi=.02, pd=.03, bi=.06, cab=.07)  # acción solapada: no todo se mueve a la vez


def plano_de(claves, t):
    """Claves del plano en curso. Una pose con "corte" empieza de cero: el personaje salta de sitio sin arrastre ni rebote."""
    a = 0; b = len(claves)
    for i, c in enumerate(claves):
        if i and c[1].get("corte"):
            if t >= c[0]: a = i
            else: b = i; break
    return claves[a:b] if a or b < len(claves) else claves


def interpola_pose(claves, t, vaiven=None):
    claves = plano_de(claves, t); ts = [c[0] for c in claves]; p = {}
    for k, v in claves[0][1].items():
        if k == "corte": continue
        u = t - (0 if "cod" in claves[0][1] else RETRASO.get(k, 0)); es = k == "pos"; lim, g = (5.0, .18) if es else (300.0, .5)
        p[k] = [canal(ts, [c[1][k][e] for c in claves], u, lim, g) for e in range(len(v))] if isinstance(v, (list, tuple)) else canal(ts, [c[1][k] for c in claves], u, lim, g)
    if vaiven:  # cuerpo colgado: péndulo en cadena sujeto por la cabeza
        a, b, am = vaiven; w = am * ventana(t, a, b, 1.0, 1.0); f = 2.7 * (t - a); dl = w * math.sin(f); i = rad(p["incl"]); q = rad(dl); g = rad(p["giro"])
        p["pos"] = [p["pos"][0] - math.cos(g) * 1.6 * math.cos(i) * q, p["pos"][1] - math.sin(g) * 1.6 * math.cos(i) * q, p["pos"][2] + 1.6 * math.sin(i) * q]; p["incl"] += dl
        for k, m, r in (("pi", 1.7, .75), ("pd", 2.0, .95), ("bi", 1.9, .9), ("bd", 1.5, 1.2)): p[k] = [p[k][0] + m * w * math.sin(f - r), p[k][1]]
    return p


def marcos(p, t=0, fase=0):
    """Matriz de mundo de cada miembro para una pose."""
    r = math.sin(t * 1.9 + fase); q = math.sin(t * 1.13 + fase * 1.7)  # respiración y peso: nada queda congelado
    base = Matrix.Translation(Vector(p["pos"]) + Vector((0, 0, .03 * r))) @ Matrix.Rotation(rad(p["giro"] + 1.1 * q), 4, "Z") @ Matrix.Rotation(rad(p["incl"] + .7 * r), 4, "Y")
    art = "cod" in p; torso = base @ Matrix.Translation((0, 0, -.35)) @ Matrix.Rotation(rad(p["tor"]), 4, "Z") @ Matrix.Translation((0, 0, .35)) if art else base; out = {"torso": torso}
    if art: out["cadera"] = base
    for m in ("bi", "bd", "pi", "pd"):
        _, piv, c = MIEMBROS[m]; f, ab = p[m]; s = 1 if m[1] == "i" else -1
        out[m] = (torso if m[0] == "b" else base) @ Matrix.Translation(piv) @ Matrix.Rotation(rad(-f - ((.5 if art else 1.4) * math.sin(t * 1.9 + fase - .6) if m[0] == "b" else 0)), 4, "Y") @ Matrix.Rotation(rad(ab * s), 4, "X") @ Matrix.Translation(c)
    if art:
        for k, l in enumerate("id"): out["ab" + l] = out["b" + l] @ Matrix.Rotation(rad(-p["cod"][k]), 4, "Y"); out["pp" + l] = out["p" + l] @ Matrix.Rotation(rad(p["rod"][k]), 4, "Y")
    c = p["cab"]
    out["cabeza"] = torso @ Matrix.Translation((0, 0, 1)) @ Matrix.Rotation(rad(c[1] + 1.5 * q), 4, "Z") @ Matrix.Rotation(rad(c[0] - .8 * r), 4, "Y") @ Matrix.Translation((0, 0, .6))
    C = cajas(out); bajo = min((M @ Vector(C[m][1])).z - sum(abs(M[2][k]) * C[m][0][k] / 2 for k in range(3)) for m, M in out.items())
    if art: bajo = min([bajo] + [(out[m] @ Vector((x, 0, -1.02))).z for m in ("ppi", "ppd") for x in (-.50, .88)])  # talón y puntera de la bota
    if bajo < 0:  # ningún pie bajo el suelo: sube el cuerpo entero lo justo
        for M in out.values(): M[2][3] -= bajo
    return out


def fracturar(bm0, n, rng, caja):
    """Celdas de Voronoi de un cuerpo convexo. Devuelve [(centro, bmesh centrado)]."""
    s = [Vector([rng.uniform(-.5, .5) * d for d in caja]) for _ in range(n)]
    for _ in range(2):  # separa semillas para que no salgan astillas
        for i, a in enumerate(s):
            j = min((k for k in range(n) if k != i), key=lambda k: (s[k] - a).length)
            a += (a - s[j]).normalized() * .12
            for e in range(3): a[e] = max(-.5 * caja[e], min(.5 * caja[e], a[e]))
    out = []
    for i, a in enumerate(s):
        bm = bm0.copy()
        for j, b in enumerate(s):
            if i == j or not bm.faces: continue
            r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(a + b) / 2, plane_no=b - a, clear_outer=True, dist=1e-5)
            br = [e for e in bm.edges if e.is_boundary]
            if br: bmesh.ops.holes_fill(bm, edges=br, sides=0)
        if len(bm.verts) < 4: bm.free(); continue
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        lo = Vector([min(v.co[e] for v in bm.verts) for e in range(3)]); hi = Vector([max(v.co[e] for v in bm.verts) for e in range(3)])
        c = (lo + hi) / 2
        for v in bm.verts: v.co -= c
        out.append((c, bm))
    return out


GRIS = (.30, .31, .34)


def _accesorio(f, t):
    """Formas sencillas para ropa y armadura: caja, cono, aro, media (luna) y tela."""
    bm = bmesh.new()
    if f == "bulto": bm.free(); return detalle.bloque(t, 10, 4.2)
    if f == "caja": bm.free(); return detalle.placa(t) if min(t) > .22 else detalle.correa(t)
    if f[:5] == "puno_": bm.free(); return detalle.puno(f[-1], t[0])
    if f == "bota": bm.free(); return detalle.bota()
    if f in personajes.FORMAS: bm.free(); return personajes.FORMAS[f](t)
    if f == "cono": bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=t[0], radius2=t[1], depth=t[2])
    elif f in ("aro", "luna"):
        n, m = 40, 8; giro = math.tau if f == "aro" else math.pi * 1.15; V = []
        for i in range(n + (f == "luna")):
            a = i / n * giro - (0 if f == "aro" else giro / 2 + math.pi / 2); w = t[1] * (1 if f == "aro" else math.sin(math.pi * min(1, max(0, i / n))) ** .8 + .04); V.append([bm.verts.new((math.cos(j / m * math.tau) * w * .6, math.cos(a) * (t[0] + math.sin(j / m * math.tau) * w), math.sin(a) * (t[0] + math.sin(j / m * math.tau) * w))) for j in range(m)])
        for i in range(len(V) if f == "aro" else len(V) - 1):
            for j in range(m): bm.faces.new((V[i][j], V[(i + 1) % len(V)][j], V[(i + 1) % len(V)][(j + 1) % m], V[i][(j + 1) % m]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


class Tela:
    """Bufanda o faldón: cadena que sigue al cuerpo con retraso, calculada desde el pasado reciente (sin simulación)."""
    def __init__(s, X, A, m, pos, ancho, largo, color, cae=.5): s.X, s.A, s.m, s.p, s.w, s.L, s.c = X, A, m, Vector(pos), ancho, largo, cae; me = bpy.data.meshes.new("tela"); n = 14; me.from_pydata([(0, 0, 0)] * (n * 3), [], [(i * 3 + j, i * 3 + 3 + j, i * 3 + 4 + j, i * 3 + 1 + j) for i in range(n - 1) for j in range(2)]); me.shade_smooth(); s.me = me; s.n = n; s.o = objeto("tela", me, X.mat_tela); s.o.color = (*color, 0)
    def poner(s, t):
        A = s.A; T0 = plano_de(A.poses, t)[0][0]; P = [marcos(A.pose(max(T0, t - .035 * i)), max(T0, t - .035 * i), A.fase)[s.m] @ s.p for i in range(s.n)]; M = marcos(A.pose(t), t, A.fase)["torso"].to_3x3(); atr = M @ Vector((-1, 0, 0)); la = M @ Vector((0, 1, 0)); C = [P[0]]; paso = s.L / (s.n - 1)
        for i in range(1, s.n): u = i / s.n; d = (P[i] - C[-1]) * 1.6 + atr * .42 + Vector((0, 0, -s.c * (.25 + u))) + Vector((0, .22 * math.sin(t * 7 - i * .7), .20 * math.sin(t * 9 - i * .8 + 1))) * u; q = C[-1] + d.normalized() * paso; q.z = max(.06, q.z); C.append(q)
        V = [c + la * s.w * (j - 1) * (1 - .35 * i / s.n) + Vector((0, 0, .06 * math.sin(i + j * 2 + t * 6))) for i, c in enumerate(C) for j in range(3)]; s.me.vertices.foreach_set("co", np.array(V, np.float32).reshape(-1)); s.me.update()


class Actor:
    def __init__(s, X, id, poses, celdas=None, tinte=None, arma=False, vaiven=None, aspecto=None):
        s.X, s.id, s.poses, s.tinte, s.c = X, id, poses, tinte, celdas
        s.obj = {}; s.celdas = []; s.nucleo = {}; s.vaiven = vaiven; s.piel = None
        rng = random.Random(X.e["semilla"] + len(id))
        s.fase = rng.random() * 6
        s.art = "cod" in poses[0][1]; ropa = lambda m: aspecto["cuerpo"][{"cadera": "pi", "abi": "bi", "abd": "bd", "ppi": "pi", "ppd": "pd"}.get(m, m)] if aspecto else GRIS
        for m in ARTICULADO if s.art else MIEMBROS:
            bm = detalle.cabeza() if m == "cabeza" and s.art else forma(m) if m == "cabeza" else detalle.miembro(m, *ARTICULADO[m], sem=len(s.obj)) if s.art else _caja_bm(MIEMBROS[m][0], .14)
            s.obj[m] = de_bmesh(f"{id}_{m}", bm, X.mat_cuerpo)
            s.obj[m].color = (*ropa(m), 0)
            if X.anime: contorno(s.obj[m], X)
        s.piezas = []; s.tono_pieza = {}; s.telas = []; s.gris = {m: ropa(m) for m in s.obj}
        propias = list((aspecto or {}).get("piezas", []))
        if s.art:  # puños y botas: es lo que el ojo sigue en una pelea
            g = (aspecto or {}).get("guante", (.5, .5, .55)); q = (aspecto or {}).get("bota", (.2, .2, .22)); propias += [("ab" + l, "puno_" + l, (0, 0, 0), (1.18, 1, 1), (0, 0, 0), g, 0) for l in "id"] + [("pp" + l, "bota", (0, 0, 0), (1, 1, 1), (0, 0, 0), q, 0) for l in "id"]
        s.lista = []
        for a in propias:
            m, f, pos, tam, giro, col, luz = a
            if s.art: m = {"bi": "abi", "bd": "abd", "pi": "ppi", "pd": "ppd"}.get(m, m) if pos[2] < -.05 and m[0] != "a" and m[:2] != "pp" else "cadera" if m == "torso" and pos[2] < -.5 else m
            if f != "tela": s.lista.append((m, f, pos, tam, giro, col, luz))
            if f == "tela": s.telas.append(Tela(X, s, m if m in s.obj else "torso", pos, tam[0], tam[1], col, tam[2])); continue
            o = de_bmesh(f"{id}_{f}", _accesorio(f, tam), X.mat_cuerpo); o.color = (*col, luz); o.pass_index = 45 if f[:4] in ("puno", "bota") else 0 if f == "bulto" or f == "caja" and min(tam) <= .22 else 80; s.piezas.append((o, m, Matrix.Translation(pos) @ Matrix.Rotation(rad(giro[2]), 4, "Z") @ Matrix.Rotation(rad(giro[1]), 4, "Y") @ Matrix.Rotation(rad(giro[0]), 4, "X")))
            if X.anime and not luz: contorno(o, X, .035)
        s.arma = de_bmesh(f"{id}_filo", _filo_bm(), X.mat_filo) if arma is True else None; s.armas = []
        if isinstance(arma, str):
            for q, pa in arma_bm(arma):
                o = de_bmesh(f"{id}_{arma}", q, X.mat_cuerpo); o.color = (*dict(metal=(.42, .44, .50), mango=(.20, .12, .08), luz=X.P["brillo"])[pa], .5 if pa == "luz" else 0); o.pass_index = dict(metal=100, mango=30, luz=0)[pa]; s.armas.append(o)
                if X.anime and pa != "luz": contorno(o, X, .04)
        if celdas:
            s.piel = Piel(X, s) if celdas["modo"] == "desintegrar" else None
            for m in MIEMBROS if not s.piel or X.exporta else ():
                bm = forma(m); caja = MIEMBROS[m][0] or (1.2, 1.2, 1.2)
                for i, (c, b) in enumerate(fracturar(bm, 34 if m == "torso" else 22, rng, caja)):
                    o = de_bmesh(f"{id}_{m}_c{i}", con_borde(b), X.mat_celda)
                    s.celdas.append(dict(o=o, m=m, c=c, r=rng.random(), eje=Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized()))
                bm.free()
                if s.piel: continue
                s.nucleo[m] = de_bmesh(f"{id}_{m}_n", forma(m, .93, .02), X.mat_nucleo)
                s.nucleo[m].color = (*X.P["brillo"], 0)
            if s.celdas: s._tiempos()

    def pose(s, t): return interpola_pose(s.poses, t, s.vaiven)

    def _tiempos(s):
        c = s.c; f = marcos(s.pose(c["contacto"]))
        o0 = f[c["desde"]] @ Vector((0, 0, .3)); ref = marcos(s.pose(sum(c["fin"]) / 2))
        for k in s.celdas:
            k["grieta"] = c["contacto"] + ((f[k["m"]] @ k["c"]) - o0).length / c["vel_grieta"] + k["r"] * .18
            k["muda"] = k["grieta"] + c["retardo"] * (.8 + .4 * k["r"])
            k["orden"] = -((ref[k["m"]] @ k["c"]) - (ref["cabeza"] @ Vector((0, 0, .5)))).length
        lo, hi = min(k["orden"] for k in s.celdas), max(k["orden"] for k in s.celdas)
        a, b = c["fin"]
        for k in s.celdas: k["va"] = a + (k["orden"] - lo) / (hi - lo) * (b - a) + k["r"] * .25

    def poner(s, t):
        f = marcos(s.pose(t), t, s.fase); s.f = f
        P = s.X.P
        k = tramo(t, *s.tinte) if s.tinte else 0
        roto = s.c and t >= s.c["contacto"]
        for m, o in s.obj.items():
            o.matrix_world = f[m]; o.hide_render = bool(roto)
            if s.tinte: o.color = (*mezcla(s.gris[m], P["base"], k), .035 * k + .5 * ventana(t, s.tinte[0] - .1, s.tinte[1] + .8, .1, .8))
        for o, m, M in s.piezas:
            o.matrix_world = f[m] @ M
            if s.tinte: o.color = (*mezcla(s.tono_pieza.setdefault(o.name, tuple(o.color)[:3]), P["base"], k), .03 * k)
        for q in s.telas: q.poner(t)
        for o in s.armas: o.matrix_world = f["abd" if s.art else "bd"] @ Matrix.Translation((.05, 0, -1.0)) @ Matrix.Rotation(rad(145), 4, "Y")  # prolonga el antebrazo: así el arma llega
        if s.arma: s.arma.matrix_world = f["abd" if s.art else "bd"] @ Matrix.Translation((.1, 0, -1.0)) @ Matrix.Rotation(rad(82), 4, "Y")
        s.frente = []
        if not s.c: return
        if s.piel: return s.piel.poner(t, f, roto)
        est = s.c["modo"] == "estallar"
        for m, o in s.nucleo.items():
            o.matrix_world = f[m]
            viv = [q for q in s.celdas if q["m"] == m]
            q = sum(t < c["va"] for c in viv) / len(viv)
            o.hide_render = not roto or q < .6
            calma = 1 - .55 * tramo(t, s.c["contacto"] + 1.5, s.c["contacto"] + 3.5)
            o.color = (*P["brillo"], (.34 + .08 * math.sin(t * 7)) * calma)
            o.scale = (1, 1, 1)
        for c in s.celdas:
            o = c["o"]; vivo = t < c["va"] + (1.6 if est else .85)
            o.hide_render = not roto or not vivo
            if o.hide_render:
                if roto and t - c["va"] < .5: s.frente.append((f[c["m"]] @ c["c"], c))
                continue
            abre = tramo(t, c["grieta"], c["grieta"] + .18); oro = tramo(t, c["muda"], c["muda"] + .35)
            chispa = ventana(t, c["muda"] - .12, c["muda"] + .8, .14, .66)
            enc = 1 - (.030 + .035 * c["r"]) * abre
            M = f[c["m"]] @ Matrix.Translation(c["c"])
            if est and t > c["va"]:
                u = t - c["va"]; cen = f[c["m"]] @ c["c"]; d = (cen - f["torso"].translation) + Vector((.5, 0, .7)) + c["eje"] * .8
                M = Matrix.Translation(d.normalized() * (15 * (1 - math.exp(-2.2 * u)) / 2.2 * (.6 + c["r"])) + Vector((0, 0, -9 * u * u * .5))) @ f[c["m"]] @ Matrix.Translation(c["c"]) @ Matrix.Rotation(u * 9 * (c["r"] + .3), 4, c["eje"])
                enc *= 1 - tramo(u, .7, 1.6); chispa = max(chispa, .5 * (1 - tramo(u, 0, .9)))
            elif not est:
                u = t - c["va"] + .12; chispa = max(chispa, .8 * tramo(u, -.3, .05))
                if u > 0:  # sale en curva, gira y se consume
                    v = u * u; M = Matrix.Translation(Vector((2.6 * v + .5 * u, (c["r"] - .5) * 1.1 * u, (1.5 * c["r"] - .2) * u - .25 * v))) @ M @ Matrix.Rotation(u * (2.2 + 4 * c["r"]), 4, c["eje"]); enc *= (1 - min(1, u / .97)) ** .7
            o.matrix_world = M @ Matrix.Scale(max(.001, enc), 4)
            frio = 1 - .72 * tramo(t, c["muda"] + .5, c["muda"] + 2.6)  # al rojo primero, luego solo un hilo de luz
            o.pass_index = int(100 * min(1, abre * frio * (.75 + .5 * c["r"]) * (1 + .15 * math.sin(t * 6 + c["r"] * 9)) + .8 * chispa))
            tono = .72 + .5 * c["r"]
            o.color = (*mezcla(GRIS, [min(1, x * tono) for x in P["base"]], oro), .010 * oro + (.02 + .11 * c["r"] ** 2) * chispa)


def arma_bm(n):
    """Armas propias, con el agarre en el origen y la cabeza hacia +Z. Devuelve [(bmesh, papel)]: metal, mango o luz."""
    L = []; pris = lambda P, g, pa, bi=.03: L.append((_prisma(P, g, bi), pa)); caja = lambda t, c, pa, bi=.05: L.append(((lambda m: (bmesh.ops.translate(m, verts=m.verts, vec=c), m)[1])(_caja_bm(t, bi)), pa))
    if n == "maza":  # geoda partida: piedra por fuera, cristal por dentro
        caja((.26, .26, 5.2), (0, 0, 1.3), "mango"); caja((.34, .34, .3), (0, 0, -1.25), "metal"); g = random.Random(4)
        for pa, R, k in (("metal", 1.0, 0), ("luz", .80, 1)):
            m = bmesh.new(); bmesh.ops.create_icosphere(m, subdivisions=2, radius=R)
            for v in m.verts: v.co *= 1 + g.uniform(-.16, .12); v.co.z *= .86; v.co.y *= .82
            if not k: bmesh.ops.bisect_plane(m, geom=m.verts[:] + m.edges[:] + m.faces[:], plane_co=(.34, 0, 0), plane_no=(1, 0, .15), clear_outer=True); bmesh.ops.holes_fill(m, edges=[e for e in m.edges if e.is_boundary], sides=0)
            bmesh.ops.translate(m, verts=m.verts, vec=(0, 0, 4.1)); L.append((m, pa))
    elif n == "espadon":  # hoja ancha con ventana central
        caja((.22, .24, 1.7), (0, 0, -.35), "mango"); caja((.95, .34, .26), (0, 0, .58), "metal"); pris([(-.42, .7), (.40, .7), (.52, 4.6), (.10, 5.7), (-.50, 5.0)], .16, "metal"); pris([(-.10, 1.4), (.10, 1.4), (.14, 4.2), (-.10, 4.5)], .20, "luz", 0)
    elif n == "guadana":  # asta larga y dos hojas en luna
        caja((.20, .20, 6.4), (0, 0, .9), "mango"); pris([(0, 3.7), (.9, 3.9), (1.9, 3.5), (2.7, 2.6), (1.8, 3.0), (.9, 3.2), (0, 3.1)], .12, "metal"); pris([(0, 3.4), (-.7, 3.7), (-1.2, 4.5), (-.5, 4.0), (0, 3.95)], .12, "metal"); caja((.42, .42, .42), (0, 0, 3.5), "luz")
    else: raise SystemExit(f"Arma desconocida: {n}. Hay: maza, espadon, guadana")
    return L


def _prisma(P, g, bi):
    m = bmesh.new(); A, B = [m.verts.new((x, -g / 2, z)) for x, z in P], [m.verts.new((x, g / 2, z)) for x, z in P]; m.faces.new(A); m.faces.new(B[::-1])
    for k in range(len(P)): j = (k + 1) % len(P); m.faces.new((A[j], A[k], B[k], B[j]))
    bmesh.ops.recalc_face_normals(m, faces=m.faces)
    if bi: bmesh.ops.bevel(m, geom=m.edges[:], offset=bi, segments=1, affect="EDGES")
    return m


def _filo_bm():
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((0, -.09, 0), (0, .09, 0), (.05, 0, 0), (-.05, 0, 0), (0, -.09, 4.2), (0, .05, 4.7), (.03, 0, 4.3), (-.03, 0, 4.3))]
    bmesh.ops.convex_hull(bm, input=v); bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((0, 0, -.1)) @ Matrix.Diagonal((.16, .62, .1, 1)))
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((0, 0, -.55)) @ Matrix.Diagonal((.12, .14, .9, 1)))
    return bm


# ---------- piel que se agrieta, se transforma y se consume ----------
def superficie(m, cara, u, v, radio=.13):
    """Punto de la superficie de un miembro. La usan la malla y el precálculo de la textura, así coinciden siempre."""
    if m == "cabeza":  # cilindro redondeado: u = ángulo, v = recorrido de tapa a tapa
        r, h, c = .61, .6, .2; L = np.array([r - c, c * math.pi / 2, 2 * h - 2 * c, c * math.pi / 2, r - c]); q = v * L.sum(); A = np.cumsum(np.r_[0, L]); a1, a2 = np.clip((q - A[1]) / c, 0, math.pi / 2), np.clip((q - A[3]) / c, 0, math.pi / 2)
        ra = np.where(q < A[1], q, np.where(q < A[3], r - c + c * np.sin(a1), np.where(q < A[4], r - c + c * np.cos(a2), A[5] - q))); z = np.where(q < A[1], -h, np.where(q < A[2], -h + c - c * np.cos(a1), np.where(q < A[3], -h + c + q - A[2], np.where(q < A[4], h - c + c * np.sin(a2), h)))); return np.stack([np.cos(u * math.tau) * ra, np.sin(u * math.tau) * ra, z], -1)
    t = MIEMBROS[m][0]; e, sg = cara // 2, cara % 2 * 2 - 1; a, b = [k for k in range(3) if k != e]; q = np.zeros(np.shape(u) + (3,)); q[..., e] = sg * t[e] / 2; q[..., a] = (u - .5) * t[a]; q[..., b] = (v - .5) * t[b]; li = np.array(t) / 2 - radio; d = np.clip(q, -li, li); w = q - d; return d + w / np.linalg.norm(w, axis=-1, keepdims=True) * radio


MOSAICO = lambda m: (1, 1) if m == "cabeza" else (3, 2)  # caras dentro de la textura


def malla_densa(m, paso=.09):
    V, F, UV = [], [], []; cu, cv = MOSAICO(m)
    for cara in range(cu * cv):
        if m == "cabeza": nu, nv = 64, 40
        else: t = MIEMBROS[m][0]; nu, nv = [max(4, round(t[k] / paso)) for k in range(3) if k != cara // 2]
        U, W = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing="ij"); b0 = len(V); V += superficie(m, cara, U, W).reshape(-1, 3).tolist(); X = (cara % cu + .012 + .976 * U) / cu; Y = (cara // cu + .012 + .976 * W) / cv; uv = np.stack([X, Y], -1).reshape(-1, 2).tolist(); gira = m != "cabeza" and (cara % 2 == 1) == (cara // 2 == 1)
        for i in range(nu):
            for j in range(nv): a = b0 + i * (nv + 1) + j; f = (a, a + nv + 1, a + nv + 2, a + 1); f = f[::-1] if gira else f; F.append(f); UV += [uv[q - b0] for q in f]
    return V, F, UV


def textura_piel(m, sem, lado=176):
    import texturas_vfx, tempfile
    r = os.path.join(os.path.expanduser("~/.cache"), f"piel_{m}_{sem}_{lado}.npy")
    if os.path.exists(r): return np.load(r)
    cu, cv = MOSAICO(m); w, h = (lado * 3, lado * 2) if m == "cabeza" else (lado, lado); im = np.zeros((h * cv, w * cu, 4), np.float32)
    for c in range(cu * cv): U, W = np.meshgrid(((np.arange(w) + .5) / w - .012) / .976, ((np.arange(h) + .5) / h - .012) / .976); im[c // cu * h:(c // cu + 1) * h, c % cu * w:(c % cu + 1) * w] = texturas_vfx.piel(superficie(m, c, np.clip(U, 0, 1), np.clip(W, 0, 1)) + {"torso": 0, "cabeza": 5, "bi": 9, "bd": 13, "pi": 17, "pd": 21}[m], sem)
    np.save(r, im); return im


def material_piel(X, m, sem, tiempo):
    """Venas que se adelantan, frente al blanco, metal acolchado entre grietas finas y borde que se consume.
    El patrón viene precalculado; aquí solo se decide qué se ve en cada instante. Cada vértice sabe cuándo le toca."""
    P = X.P; A = textura_piel(m, sem); im = bpy.data.images.new(f"piel_{m}", A.shape[1], A.shape[0], float_buffer=True, alpha=True, is_data=True); im.alpha_mode = "CHANNEL_PACKED"; im.pixels.foreach_set(A.reshape(-1)); im.pack()
    mt = bpy.data.materials.new(f"piel_{m}"); N, L, b, sal = _nodos(mt, "ShaderNodeBsdfPrincipled"); M = lambda o, x, y: _mate(N, L, o, x, y); R = lambda v, *q: _escala(N, L, v, *q); tv = N.new("ShaderNodeValue"); tiempo.append(tv.outputs[0]); t = tv.outputs[0]
    at = lambda n: (lambda a: (setattr(a, "attribute_name", n), a.outputs["Fac"])[1])(N.new("ShaderNodeAttribute")); campana = lambda x, an: M("POWER", 2.0, M("MULTIPLY", M("POWER", M("DIVIDE", x, an), 2.0), -1.0)); cae = lambda x, k: M("POWER", 2.0, M("MULTIPLY", M("MAXIMUM", x, 0.0), -k))
    ti = N.new("ShaderNodeTexImage"); ti.image = im; ti.interpolation = "Cubic"; se = N.new("ShaderNodeSeparateColor"); L.new(ti.outputs[0], se.inputs[0]); gri, d1, n2, fi = se.outputs[0], M("MULTIPLY", se.outputs[1], .5), se.outputs[2], ti.outputs[1]; no = M("SUBTRACT", n2, .5)
    a = M("SUBTRACT", M("SUBTRACT", t, at("t_grieta")), M("MULTIPLY", no, .8)); g = M("SUBTRACT", M("SUBTRACT", M("SUBTRACT", t, at("t_muda")), M("MULTIPLY", no, 1.0)), M("MULTIPLY", d1, .75)); x = M("SUBTRACT", M("ADD", M("ADD", at("t_va"), M("MULTIPLY", no, .9)), M("MULTIPLY", d1, .7)), t)
    vis = R(a, 0, .22, 0, 1); oro = R(g, -.02, .13, 0, 1); em = M("MULTIPLY", M("MULTIPLY", gri, vis), M("ADD", 1.25, M("MULTIPLY", cae(a, 1.7), 6.0)))
    for q in (M("MULTIPLY", M("MULTIPLY", campana(M("SUBTRACT", g, .05), .10), vis), M("MULTIPLY", 8.5, R(fi, .32, .66, .35, 1.4))), M("MULTIPLY", M("MULTIPLY", oro, cae(g, 2.2)), R(n2, .35, .65, .2, 1.1)), M("MULTIPLY", campana(x, .10), 12.0)): em = M("ADD", em, q)
    geo = N.new("ShaderNodeNewGeometry"); em = M("ADD", em, M("MULTIPLY", geo.outputs["Backfacing"], 5.0)); L.new(em, b.inputs["Emission Strength"]); L.new(_rampa(N, L, M("DIVIDE", em, 14.0), [(0, [q ** 1.8 for q in P["brillo"]]), (.22, P["brillo"]), (.62, mezcla(P["brillo"], (1, 1, 1), .35)), (1, (1, .97, .92))]), b.inputs["Emission Color"])
    B = P["base"]; me = M("ADD", M("MULTIPLY", n2, .65), M("MULTIPLY", fi, .35)); orom = _rampa(N, L, me, [(.36, [q * .30 for q in B]), (.50, B), (.64, mezcla(B, P.get("brillo2", P["brillo"]), .40))]); gris = _rampa(N, L, me, [(.36, [q * .80 for q in GRIS]), (.64, [q * 1.14 for q in GRIS])]); L.new(_mix(N, L, oro, gris, orom), b.inputs["Base Color"])
    L.new(M("MULTIPLY", oro, P["metal"]), b.inputs["Metallic"]); L.new(M("ADD", M("MULTIPLY", oro, R(fi, .3, .7, -.32, -.12)), .55), b.inputs["Roughness"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .7; bp.inputs["Distance"].default_value = .05; L.new(M("ADD", M("MULTIPLY", M("MULTIPLY", R(d1, 0, .16, 0, 1), vis), .8), M("MULTIPLY", fi, .14)), bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); L.new(M("GREATER_THAN", x, 0.0), mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(b.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], sal.inputs[0]); mt.surface_render_method = "DITHERED"; mt.use_backface_culling = False; return mt


class Piel:
    def __init__(s, X, A):
        s.A = A; c = A.c; s.t = []; s.o = {}; f = marcos(A.pose(c["contacto"]), c["contacto"], A.fase); tm = sum(c["fin"]) / 2; ref = marcos(A.pose(tm), tm, A.fase); o0 = np.array(f[c["desde"]] @ Vector(c.get("punto", (0, 0, .3)))); cab = np.array(ref["cabeza"] @ Vector((0, 0, .6))); D = {}
        for m in MIEMBROS:
            V, F, UV = malla_densa(m); V = np.array(V); w = lambda M: V @ np.array(M.to_3x3()).T + np.array(M.translation); D[m] = (V, F, UV, np.linalg.norm(w(f[m]) - o0, axis=1), -np.linalg.norm(w(ref[m]) - cab, axis=1))
        lo, hi = min(d[4].min() for d in D.values()), max(d[4].max() for d in D.values()); g = np.random.default_rng(X.e["semilla"]); s.mu = []
        for m, (V, F, UV, di, od) in D.items():
            me = bpy.data.meshes.new(f"{A.id}_{m}_piel"); me.from_pydata(V.tolist(), [], F); me.shade_smooth(); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(UV, np.float32).reshape(-1)); tg = c["contacto"] + di / c["vel_grieta"]; tv = c["fin"][0] + (od - lo) / (hi - lo) * (c["fin"][1] - c["fin"][0])
            for n, q in (("t_grieta", tg), ("t_muda", tg + c["retardo"]), ("t_va", tv)): me.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", q.astype(np.float32))
            s.o[m] = objeto(me.name, me, material_piel(X, m, X.e["semilla"], s.t)); Q = V[np.array([q[:3] for q in F])]; ar = np.linalg.norm(np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]), axis=1); k = g.choice(len(F), int(ar.sum() * 380), p=ar / ar.sum()); P = Q[k, 0] + (Q[k, 1] - Q[k, 0]) * g.uniform(0, 1, (len(k), 1)) + (Q[k, 2] - Q[k, 1]) * g.uniform(0, 1, (len(k), 1)); s.mu.append((m, P, tv[np.array([q[0] for q in F])[k]]))
    def poner(s, t, f, roto):
        for q in s.t: q.default_value = t
        for m, o in s.o.items(): o.matrix_world = f[m]; o.hide_render = not roto or t > s.A.c["fin"][1] + 1.3


# ---------- partículas analíticas ----------
class Enjambre:
    """N rombos cuya posición es función de t. Sirve para copos, chispas, polvo y absorción."""
    def __init__(s, X, nombre, n, fuerza=7, estira=False, tam=(.035, .10)):
        s.X, s.n, s.estira = X, n, estira
        s.g = np.random.default_rng(X.e["semilla"] + sum(map(ord, nombre)) + n)
        me = bpy.data.meshes.new(nombre)
        i = np.arange(n * 4, dtype=np.int32)
        me.vertices.add(n * 4); me.loops.add(n * 4); me.polygons.add(n)
        me.loops.foreach_set("vertex_index", i); me.polygons.foreach_set("loop_start", i[::4]); me.update(calc_edges=True)
        me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
        s.me = me; s.o = objeto(nombre, me, X.luz_mat(fuerza), sombra=False)
        s.tam = s.g.uniform(0, 1, n) ** 2.2 * (tam[1] - tam[0]) + tam[0]
        s.fase = s.g.uniform(0, math.tau, n); s.t0 = np.zeros(n); s.vida = np.ones(n)
        s.p0 = np.zeros((n, 3)); s.v0 = np.zeros((n, 3)); s.drag = 1.0; s.fuerza = np.zeros(3); s.turb = 0.0; s.cola = 1.5; s.purpurina = False
        s.tono = s.g.uniform(0, 1, n)

    def sitio(s, a):
        d = s.drag; e = (1 - np.exp(-d * a)) / d
        p = s.p0 + s.v0 * e[:, None] + s.fuerza * ((a - e) / d)[:, None]
        if s.turb:
            w = np.minimum(a, 2.5)[:, None] * s.turb
            q = s.p0 * .55 + np.stack([s.fase, s.fase * 1.7, s.fase * .6], 1) * .22
            b = a[:, None] * .9
            p = p + w * np.stack([np.sin(q[:, 1] * 1.3 + b[:, 0] + q[:, 2]), np.sin(q[:, 2] * 1.7 + b[:, 0] * 1.2 + q[:, 0]), np.sin(q[:, 0] * 1.1 + b[:, 0] * .8 + q[:, 1])], 1)
        return p

    def poner(s, t, luz=1.0):
        a = t - s.t0; viv = (a > 0) & (a < s.vida); s.o.hide_render = not viv.any()
        if s.o.hide_render: return
        ac = np.clip(a, 0, None); p = s.sitio(ac); u = np.clip(a / s.vida, 0, 1)
        cam = s.X.cam.matrix_world; dcha = np.array(cam.col[0][:3]); arr = np.array(cam.col[1][:3])
        r = (s.tam * np.minimum(1, u * 14) * (1 - u) ** .85 * viv)[:, None]
        if s.estira:
            v = p - s.sitio(np.clip(ac - .05, 0, None)); L = np.linalg.norm(v, axis=1, keepdims=True) + 1e-6
            ej = v / L; fr = np.array(cam.col[2][:3]); la = np.cross(ej, fr); la /= np.linalg.norm(la, axis=1, keepdims=True) + 1e-6
            q = np.stack([p + ej * r, p + la * r * .32, p - ej * (L * s.cola + r) * viv[:, None], p - la * r * .32], 1)
        else:
            g = s.fase + t * (1.8 + 3.4 * s.tono); c, z = np.cos(g)[:, None], np.sin(g)[:, None]
            A = dcha * c + arr * z; B = (arr * c - dcha * z) * (.45 + .55 * np.abs(np.sin(g * 1.7)))[:, None]
            q = np.stack([p + A * r, p + B * r, p - A * r, p - B * r], 1)
        s.me.vertices.foreach_set("co", q.reshape(-1).astype(np.float32))
        P = s.X.P; ca, fr = np.array(P["brillo"]), np.array(mezcla(P["brillo"], P["base"], .75))
        cal = np.clip(1.25 - u * 1.5, 0, 1)[:, None]
        col = fr * (1 - cal) + (ca * .9 + .1) * cal
        br = (.35 + .65 * np.abs(np.sin(s.fase + t * (1.6 + 3 * s.tono)))) * (.5 + 1.4 * s.tono ** 3) * luz
        if s.purpurina: br = luz * (.32 + 5.5 * np.clip(np.sin(s.fase * 3 + t * (3 + 9 * s.tono)), 0, 1) ** 18 + 1.6 * np.exp(-np.clip(a, 0, None) * 2.6))  # destella al girar
        rgba = np.concatenate([col * br[:, None], np.ones((s.n, 1)) * min(1, luz * 1.5)], 1)
        s.me.color_attributes["col"].data.foreach_set("color", np.repeat(rgba, 4, 0).reshape(-1).astype(np.float32))
        s.me.update()


def _esfera(g, n):
    v = g.normal(size=(n, 3)); return v / np.linalg.norm(v, axis=1, keepdims=True)


class Copos:
    def __init__(s, X, t, pos, n, radio=4, sube=2, viento=1.2, **_):
        s.e = e = Enjambre(X, "copos", n, 3, tam=(.02, .075))
        g = e.g; e.t0 = t[0] + g.uniform(0, 1, n) ** 1.6 * (t[1] - t[0]); e.vida = g.uniform(1.4, 3.8, n)
        d = _esfera(g, n); d[:, 2] = np.abs(d[:, 2]) * .4
        e.p0 = np.array(pos) + d * (g.uniform(0, 1, n) ** .5 * radio)[:, None]
        e.v0 = d * g.uniform(1, 5, n)[:, None] + np.array([viento, 0, sube]); e.drag = .8; e.fuerza = np.array([viento * .6, 0, sube * .35]); e.turb = .45
    def poner(s, t): s.e.poner(t)


class CoposCuerpo:
    """Purpurina que nace en la superficie justo donde el frente la está consumiendo."""
    def __init__(s, X, actor, viento=3.3):
        if actor.piel: G = [(m, P, t) for m, P, t in actor.piel.mu]
        else: G = [(c["m"], np.tile(np.array(c["c"]), (8, 1)), np.full(8, c["va"])) for c in actor.celdas]
        n = sum(len(P) for _, P, _ in G); s.e = e = Enjambre(X, "copos_cuerpo", n, 2.6, tam=(.007, .042)); g = e.g; e.purpurina = True; k = 0; e.vida = g.uniform(1.3, 4.4, n)
        for m, P, tv in G:
            j = slice(k, k + len(P)); k += len(P); ts = tv + g.normal(.10, .16, len(P)) if actor.piel else tv; e.t0[j] = ts
            for a in np.unique(np.round(ts * 12)):  # cada copo parte de donde está el cuerpo en ese instante
                q = np.where(np.round(ts * 12) == a)[0]; M = marcos(actor.pose(a / 12), a / 12, actor.fase)[m]; e.p0[k - len(P) + q] = P[q] @ np.array(M.to_3x3()).T + np.array(M.translation)
        e.p0 += g.normal(0, .03, (n, 3)); r = g.uniform(0, 1, n)
        e.v0 = _esfera(g, n) * (.12 + 1.5 * r ** 3)[:, None] + np.array([viento * .45, 0, .30]); e.v0[:, 0] *= g.uniform(.5, 1.6, n); sal = g.uniform(0, 1, n) < .05; e.v0[sal] += _esfera(g, n)[sal] * 3.5; e.v0[sal, 2] += 1.8
        e.drag = .75; e.fuerza = np.array([viento * 1.05, .2, .02]); e.turb = .50
        if not actor.piel: e.v0 = _esfera(g, n) * g.uniform(2, 13, n)[:, None]
    def poner(s, t): s.e.poner(t)


class Chispas:
    def __init__(s, X, t, pos, n, vel=12, vida=1, **_):
        s.e = e = Enjambre(X, "chispas", n, 6, True, (.03, .085)); g = e.g
        e.t0[:] = t + g.uniform(0, .05, n); e.vida = vida * g.uniform(.35, 1, n); d = _esfera(g, n)
        if pos[2] < 1: d[:, 2] = np.abs(d[:, 2]) * 1.3 + .1
        e.p0 = np.array(pos) + d * .15; e.v0 = d * (vel * g.uniform(.25, 1, n) ** 1.4)[:, None]; e.drag = 2.2; e.fuerza = np.array([0, 0, -13])
    def poner(s, t): s.e.poner(t)


class Polvo:
    def __init__(s, X, t, n, **_):
        s.t = t; s.e = e = Enjambre(X, "polvo", n, 1.6, tam=(.012, .04)); g = e.g
        e.t0 = g.uniform(t[0] - 5, t[1], n); e.vida = g.uniform(4, 8, n); e.p0 = g.uniform((-14, -7, .2), (14, 9, 9), (n, 3)); e.v0 = g.normal(0, .25, (n, 3)); e.turb = .25
    def poner(s, t): s.e.poner(t, .8 * ventana(t, s.t[0] - .5, s.t[1] + 1, .6, .6))


class Absorber:
    def __init__(s, X, t, pos, n, **_):
        s.pos = np.array(pos, float); s.e = e = Enjambre(X, "absorber", n, 5, True, (.018, .05)); e.cola = .8; g = e.g
        e.vida = g.uniform(.5, 1.0, n); e.t0 = t[0] + g.uniform(0, 1, n) ** .7 * np.maximum(.01, t[1] - t[0] - e.vida)
        d = _esfera(g, n); d[:, 2] = d[:, 2] * .8; e.p0 = d * g.uniform(2.6, 5.5, n)[:, None]
        e.p0[:, 2] = np.maximum(e.p0[:, 2], .1 - pos[2])
        def sitio(a):
            u = np.clip(a / e.vida, 0, 1); k = (1 - u ** 2.4)[:, None]; g2 = u ** 2 * 2.2
            c, z = np.cos(g2), np.sin(g2); q = e.p0 * k
            return s.pos + np.stack([q[:, 0] * c - q[:, 1] * z, q[:, 0] * z + q[:, 1] * c, q[:, 2]], 1)
        e.sitio = sitio
    def poner(s, t): s.e.poner(t)


# ---------- superficies de energía ----------
class Lamina:
    """Rejilla u×v con posición y alfa por vértice; base de ondas, haces, columnas, aura, tajos y rayos."""
    def __init__(s, X, nombre, nu, nv, fuerza=5, velo=True, cierra=False, tubo=False):
        s.nu, s.nv = nu, nv; me = bpy.data.meshes.new(nombre)
        q = [(i * nv + j, ((i + 1) % nu) * nv + j, ((i + 1) % nu) * nv + j + 1, i * nv + j + 1) for i in range(nu if cierra else nu - 1) for j in range(nv - 1)]
        me.from_pydata([(0, 0, 0)] * (nu * nv), [], q); me.color_attributes.new("col", "FLOAT_COLOR", "POINT"); me.shade_smooth()
        uv = me.uv_layers.new(name="UVMap"); K = nu if cierra else nu - 1
        uv.data.foreach_set("uv", np.array([c for i in range(K) for j in range(nv - 1) for c in (i / K, j / (nv - 1), (i + 1) / K, j / (nv - 1), (i + 1) / K, (j + 1) / (nv - 1), i / K, (j + 1) / (nv - 1))], np.float32))
        s.me = me; s.o = objeto(nombre, me, X.luz_mat(fuerza, velo, tubo), sombra=False)
    def poner(s, xyz, rgb, alfa):
        s.o.hide_render = False
        s.me.vertices.foreach_set("co", np.asarray(xyz, np.float32).reshape(-1))
        c = np.empty((s.nu * s.nv, 4), np.float32); c[:, :3] = np.asarray(rgb, np.float32).reshape(-1, 3) if np.ndim(rgb) > 1 else rgb; c[:, 3] = np.clip(np.asarray(alfa).reshape(-1), 0, 4)
        s.me.color_attributes["col"].data.foreach_set("color", c.reshape(-1)); s.me.update()
    def fuera(s): s.o.hide_render = True


def _ruido(x, y, t, sem=0):
    return (np.sin(x * 1.0 + t * 1.3 + sem) + np.sin(y * 1.7 - t * 2.1 + x * .6 + sem * 2) + np.sin(x * 2.3 + y * 1.1 + t * 1.7) + np.sin(y * 3.1 + x * 1.9 - t * 3.3)) / 4


class Onda:
    def __init__(s, X, t, pos, radio, dura, vertical=False, ancho=1.0, **_):
        s.an = ancho; s.X, s.t, s.pos, s.r, s.d, s.v = X, t, np.array(pos), radio, dura, vertical
        s.l = Lamina(X, "onda", 160, 14, 2.4, cierra=True); s.a = np.linspace(0, math.tau, 160, False)[:, None]; s.k = np.linspace(0, 1, 14)[None]
    def poner(s, t):
        u = (t - s.t) / s.d
        if not 0 < u < 1: return s.l.fuera()
        R = s.r * salida(u); an = s.r * (.05 + .16 * u) * s.an; irr = 1 + .010 * np.sin(s.a * 5 + 1) + .006 * np.sin(s.a * 13 + 2)
        r = np.maximum(0, R * irr - an * (1 - s.k)); alza = s.r * .020 * (1 - u) ** 1.5 * np.sin(s.k * math.pi) * (1 + .18 * np.sin(s.a * 6 + 1))
        c, z = np.cos(s.a) * r, np.sin(s.a) * r; h = np.broadcast_to(alza, r.shape)
        p = np.stack([c, h * .4, z], -1) if s.v == "frente" else np.stack([h * .4, c, z], -1) if s.v else np.stack([c, z, h], -1)
        al = min(1, u * 9) * np.broadcast_to(s.k ** 2.2 * np.where(s.k > .93, .3, 1), r.shape) * (1 - u) ** 1.4 * (.88 + .12 * np.sin(s.a * 7 + t * 3))
        s.l.poner(p + s.pos, mezcla(s.X.P["brillo"], (1, 1, 1), .22 * (1 - u)), al * 1.5)


class Columna:
    def __init__(s, X, t, pos, radio, alto, **_):
        s.X, s.t, s.pos, s.r, s.h = X, t, np.array(pos), radio, alto
        s.l = [Lamina(X, f"columna{i}", 48, 24, 2.6, cierra=True, tubo=True) for i in range(3)]; s.a = np.linspace(0, math.tau, 48, False)[:, None]; s.k = np.linspace(0, 1, 24)[None] ** 1.5
    def poner(s, t):
        a, b = s.t
        if not a < t < b: return [l.fuera() for l in s.l]
        f = tramo(t, a, a + .12) * (1 - tramo(t, b - .75 * (b - a), b)); an = 1 - .75 * tramo(t, a + .1, b)
        for i, l in enumerate(s.l):
            R = s.r * (1.6, .95, .30)[i] * an * (1 + 1.2 * np.exp(-s.k * 14)) * (1 + .13 * _ruido(s.a * 3, s.k * 22 - t * 14, t, i))
            z = np.broadcast_to(s.k * s.h * salida((t - a) / .16), R.shape)
            al = (.34, .75, 1.5)[i] * f * (1 - s.k) ** .8 * (.7 + .3 * _ruido(s.a * 4, s.k * 40 - t * 26, t, i))
            l.poner(np.stack([np.cos(s.a) * R, np.sin(s.a) * R, z], -1) + s.pos, mezcla(s.X.P["brillo"], (1, 1, 1), (0, .05, .6)[i]), al)


def largo_en(L, t): return canal([k[0] for k in L], [k[1] for k in L], t, 6.0, .2) if isinstance(L, (list, tuple)) else L


class Haz:
    def __init__(s, X, t, pos, radio, largo, sentido=1, **_):
        s.X, s.t, s.pos, s.r, s.largo, s.sg = X, t, np.array(pos), radio, largo, sentido; s.k = np.linspace(0, 1, 90)[None]
        s.l = [Lamina(X, f"haz{i}", 40, 90, 2.8, cierra=True, tubo=True) for i in range(3)]; s.a = np.linspace(0, math.tau, 40, False)[:, None]
        s.es = [Lamina(X, f"espiral{i}", 220, 3, 7) for i in range(3)]
    def poner(s, t):
        a, b = s.t
        if not a < t < b: return [l.fuera() for l in s.l + s.es]
        s.L = largo_en(s.largo, t); f = tramo(t, a, a + .08) * (1 - tramo(t, b - (.6 if not isinstance(s.largo, (list, tuple)) else .06), b)); av = salida((t - a) / .28); x = s.k * s.L * av
        for i, l in enumerate(s.l):
            pun = 1 - np.exp(-x * 1.6) * .75
            R = s.r * (1.65, 1.0, .34)[i] * f * pun * (1 + .16 * _ruido(s.a * 3, x * 1.6 - t * 34, t, i) + .03 * math.sin(t * 21))
            al = (.34, .75, 1.5)[i] * (.72 + .28 * _ruido(s.a * 2, x * 2.2 - t * 48, t, i))
            l.poner(np.stack([np.broadcast_to(x * s.sg, R.shape), np.cos(s.a) * R, np.sin(s.a) * R], -1) + s.pos, mezcla(s.X.P["brillo"], (1, 1, 1), (0, .05, .6)[i]), al)
        u = np.linspace(0, 1, 220)[:, None]; w = np.array([-1, 0, 1])[None]
        for i, l in enumerate(s.es):
            xx = u * min(s.L * av, 34); g = xx * .75 - t * 17 + i * math.tau / 3; R = s.r * f * (1.5 + .35 * np.sin(xx * .9 - t * 9 + i)) * np.minimum(1, xx * .6)
            p = np.stack([np.broadcast_to(xx * s.sg, (220, 3)) + w * .09, np.cos(g + w * .035) * R, np.sin(g + w * .035) * R], -1)
            l.poner(p + s.pos, mezcla(s.X.P["brillo"], (1, 1, 1), .4), np.broadcast_to((1 - u) ** .7 * .7 * f, (220, 3)))


class Aura:
    def __init__(s, X, t, pos, sigue=None, escala=1.0, pico=None, alfa=1.0, **_):
        s.al = alfa; s.X, s.t, s.sig, s.e, s.pico = X, t, sigue, escala, pico; s.pos = np.array(pos)
        s.l = [Lamina(X, f"aura{i}", 72, 26, 2.6, cierra=True, tubo=True) for i in range(3)]; s.a = np.linspace(0, math.tau, 72, False)[:, None]; s.k = np.linspace(0, 1, 26)[None]
    def poner(s, t):
        a, b = s.t; f = ventana(t, a, b, 1.2, .6)
        if f <= 0: return [l.fuera() for l in s.l]
        g = 1 if s.pico is None else .55 + .75 * tramo(t, s.pico, s.pico + .25)
        base = np.array(s.X.act[s.sig].f["torso"].translation) - (0, 0, 3.1) if s.sig else s.pos
        for i, l in enumerate(s.l):
            leng = .5 + .5 * np.sin(s.a * (5 + 2 * i) + 1.3 * np.sin(t * 3 + i) + i * 2) * np.sin(s.a * 3 - t * 2.3 + i)
            H = 7.6 * s.e * g * (.8 + .16 * i) * (.62 + .55 * leng); per = np.sin(np.clip(s.k * .93 + .07, 0, 1) * math.pi) ** .62 * (1 - s.k * .45)
            R = s.e * g ** .5 * (1.75 + .42 * i) * per * (1 + .2 * _ruido(s.a * 2, s.k * 9 - t * 9, t, i))
            al = s.al * f * (.62, .40, .28)[i] * np.sin(np.clip(s.k, 0, 1) * math.pi) ** .5 * (1 - s.k) ** .8 * np.clip(.35 + .9 * _ruido(s.a * 4, s.k * 11 - t * 12, t, i + 3), .04, 1.2)
            p = np.stack([np.cos(s.a) * R, np.sin(s.a) * R, s.k * H], -1) + (*base[:2], max(0, base[2]))
            l.poner(p, mezcla(s.X.P["brillo"], (1, 1, 1), .12 * (i == 0)), al)


class Rayos:
    def __init__(s, X, t, pos, n, largo, sigue=None, **_):
        s.X, s.t, s.pos, s.n, s.L, s.sig = X, t, np.array(pos, float), n, largo, sigue; s.l = [Lamina(X, f"rayo{i}", 40, 2, 12) for i in range(n * 2)]
    def poner(s, t):
        a, b = s.t
        if not a < t < b: return [l.fuera() for l in s.l]
        o = np.array(s.X.act[s.sig].f["torso"].translation) if s.sig else s.pos; fr = np.array(s.X.cam.matrix_world.col[2][:3])
        for i in range(s.n):
            paso = int(t * 11 + i * .37); g = np.random.default_rng(paso * 97 + i * 13 + s.X.e["semilla"]); fu = 1 - (t * 11 + i * .37 - paso)
            if g.uniform() < .35: s.l[2 * i].fuera(); s.l[2 * i + 1].fuera(); continue
            d = _esfera(g, 1)[0]
            if o[2] < 1.5: d[2] = abs(d[2]) * .8
            ini = o + d * g.uniform(.3, 1.2); fin = o + d * s.L * g.uniform(.5, 1) + g.normal(0, .8, 3); fin[2] = max(.02, fin[2])
            pr = s._tira(s.l[2 * i], ini, fin, g, fr, .05, fu); m = g.integers(10, 28); s._tira(s.l[2 * i + 1], pr[m], pr[m] + d * s.L * .35 + g.normal(0, .8, 3), g, fr, .028, fu * .8)
    def _tira(s, l, A, B, g, fr, w, f):
        n = 40; p = np.zeros((n, 3)); am = np.linalg.norm(B - A) * .17; paso = n - 1
        q = np.linspace(0, 1, n)[:, None]; p = A + (B - A) * q
        for o in (3, 6, 13, 39): p += np.stack([np.interp(q[:, 0], np.linspace(0, 1, o + 1), np.r_[0, g.normal(0, am, o - 1), 0]) for _ in range(3)], 1); am *= .52
        w = w * min(1.0, max(.22, np.linalg.norm((A + B) / 2 - np.array(s.X.cam.matrix_world.translation)) / 13)); t = np.gradient(p, axis=0); la = np.cross(t, fr); la /= np.linalg.norm(la, axis=1, keepdims=True) + 1e-6; e = w * (1.15 - q)
        l.poner(np.stack([p - la * e, p + la * e], 1), mezcla(s.X.P["brillo"], (1, 1, 1), .5), np.repeat(f * (1 - q * .6), 2, 1)); return p


class Tajo:
    def __init__(s, X, t, pos, radio, angulo, dura, viaja=(0, 0), **_):
        s.vi = np.array((viaja[0], 0, viaja[1]), float)
        s.X, s.t, s.pos, s.R, s.d = X, t, np.array(pos), radio, dura; s.l = [Lamina(X, f"tajo{i}", 80, 9, 6) for i in range(2)]
        s.M = np.array(Matrix.Rotation(rad(angulo), 3, "Y") @ Matrix.Rotation(rad(-22), 3, "X"))
    def poner(s, t):
        u = (t - s.t) / s.d
        if not 0 < u < 1: return [l.fuera() for l in s.l]
        q = np.linspace(0, 1, 80)[:, None]; w = np.linspace(0, 1, 9)[None]; fr = salida(u / .28) * 1.15; co = tramo(u, .25, 1)
        a = rad(-100) + q * rad(200)
        for i, l in enumerate(s.l):
            gr = np.sin(q * math.pi) ** .8 * s.R * (.26, .07)[i] * (1 - .7 * co); r = s.R * (1 + .06 * u) - gr * (1 - w)
            p = np.stack([np.sin(a) * r, np.zeros_like(r), np.cos(a) * r * .55], -1) @ s.M.T
            vis = np.clip((fr - q) * 9, 0, 1) * np.clip((q - co * .75) * 6 + (co < .05), 0, 1)
            l.poner(p + s.pos + s.vi * u, mezcla(s.X.P["brillo"], (1, 1, 1), (.1, .85)[i]), vis * w ** (1.6 - i) * (.7, 1.6)[i] * (1 - co) ** .6)


class Esfera:
    def __init__(s, X, t, pos, radio, mueve=None, **_):
        s.X, s.t, s.pos, s.r, s.mv = X, t, np.array(pos), radio, mueve; s.l = [Lamina(X, f"esfera{i}", 48, 26, 3, cierra=True, tubo=True) for i in range(3)]; s.a = np.linspace(0, math.tau, 48, False)[:, None]; s.k = np.linspace(0, math.pi, 26)[None]
    def poner(s, t):
        a, b = s.t
        if not a < t < b: return [l.fuera() for l in s.l]
        s.pos[0] = largo_en(s.mv, t) if s.mv else s.pos[0]; g = tramo(t, a, a + min(b - a - .2, 1.2)) ** .8 * (1 - .5 * tramo(t, b - .16, b)) * (1 + .06 * math.sin(t * 37))
        for i, l in enumerate(s.l):
            R = s.r * g * (.5, .85, 1.3)[i] * (1 + (.03, .12, .2)[i] * _ruido(s.a * 3, s.k * 4, t * 6, i)); st = np.sin(s.k)
            l.poner(np.stack([np.cos(s.a) * st * R, np.sin(s.a) * st * R, np.cos(s.k) * np.ones_like(s.a) * R], -1) + s.pos, mezcla(s.X.P["brillo"], (1, 1, 1), (.85, .1, 0)[i]), np.clip((1.2, .3, .1)[i] * (.7 + .4 * _ruido(s.a * 5, s.k * 6, t * 8, i)), 0, 2))


# ---------- círculos mágicos: discos con textura propia, cintas en órbita, glifos y destellos ----------
def imagen_vfx(X, n):
    import texturas_vfx
    if n not in X._img:
        A = texturas_vfx.TODAS[n](X.e["semilla"]).astype(np.float32); im = bpy.data.images.new(n, A.shape[1], A.shape[0], float_buffer=True, is_data=True); B = np.ones(A.shape + (4,), np.float32); B[..., :3] = A[::-1, :, None]; im.pixels.foreach_set(B.reshape(-1)); im.pack(); X._img[n] = im
    return X._img[n]


def material_textura(X, n, fuerza, vertice=False):
    """Luz aditiva con textura. Color: el del objeto (alfa = intensidad) o el de cada vértice."""
    k = (n, fuerza, vertice)
    if k in X._tex: return X._tex[k]
    m = bpy.data.materials.new(f"tex_{n}"); N, L, e, sal = _nodos(m, "ShaderNodeEmission"); ti = N.new("ShaderNodeTexImage"); ti.image = imagen_vfx(X, n); ti.extension = "CLIP"
    if vertice: c = N.new("ShaderNodeVertexColor"); c.layer_name = "col"; co, al = c.outputs["Color"], c.outputs["Alpha"]
    else: c = N.new("ShaderNodeObjectInfo"); co, al = c.outputs["Color"], c.outputs["Alpha"]
    v = _mate(N, L, "MULTIPLY", ti.outputs[0], al); L.new(_mate(N, L, "MULTIPLY", v, fuerza), e.inputs["Strength"]); L.new(co, e.inputs["Color"]); tr = N.new("ShaderNodeBsdfTransparent"); ad = N.new("ShaderNodeAddShader"); L.new(e.outputs[0], ad.inputs[0]); L.new(tr.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], sal.inputs[0]); m.surface_render_method = "BLENDED"; m.use_backface_culling = False; X._tex[k] = m; return m


def disco(X, nombre, tex, fuerza):
    me = bpy.data.meshes.new(nombre); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1]); return objeto(nombre, me, material_textura(X, tex, fuerza), sombra=False)


def rebote(x): x = min(1, max(0, x)); return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2  # se pasa un poco y vuelve


class Sello:
    """Astrolabio: cada disco gira a su ritmo y a distinta profundidad; entra creciendo con rebote y se cierra al final."""
    def __init__(s, X, t, pos, radio, suelo=False, inclina=0, **_):
        s.X, s.t, s.r, s.pos = X, t, radio, Vector(pos); s.B = Matrix() if suelo else Matrix.Rotation(rad(90 + inclina), 4, "X"); c2 = X.P.get("brillo2", X.P["brillo"]); s.d = [(disco(X, f"sello{k}", f"sello{k}", 2.5), c, v, z, q) for k, c, v, z, q in ((0, X.P["brillo"], 11, 0, 0), (1, c2, -17, .30, .22), (2, X.P["brillo"], 30, .62, .42), (1, X.P["brillo"], 7, -.35, .34))]; s.d[3] = (*s.d[3][:4], s.d[3][4])
    def poner(s, t):
        a, b = s.t
        for i, (o, c, v, z, q) in enumerate(s.d):
            o.hide_render = not a + q < t < b
            if o.hide_render: continue
            k = rebote((t - a - q) / .75) * (1 - .92 * tramo(t, b - .30, b) ** 2); pul = 1 + .012 * math.sin(t * 5 + i); f = ventana(t, a + q, b, .25, .22) * (1.0 if i < 3 else .28) * (1 + 1.4 * math.exp(-max(0, t - a - q) * 4) + 1.6 * tramo(t, b - .5, b - .2)); g = v * (t - a) + 200 * math.exp(-(t - a - q) * 2.6) * (1 if v > 0 else -1)
            o.matrix_world = Matrix.Translation(s.pos) @ s.B @ Matrix.Translation((0, 0, z)) @ Matrix.Rotation(rad(g), 4, "Z") @ Matrix.Scale(max(.001, s.r * k * pul * (1.28 if i == 3 else 1)), 4); o.color = (*mezcla(c, (1, 1, 1), .12), f)


class Remolino:
    def __init__(s, X, t, pos, radio, **_): s.X, s.t, s.r, s.pos = X, t, radio, Vector(pos); c2 = X.P.get("brillo2", X.P["brillo"]); s.d = [(disco(X, f"remolino{k}", "remolino", 2.6), c, v, e, .05 + .05 * k) for k, (c, v, e) in enumerate(((X.P["brillo"], -62, 1.0), (c2, -96, .74), (mezcla(X.P["brillo"], (1, 1, 1), .4), -150, .50)))]
    def poner(s, t):
        a, b = s.t
        for i, (o, c, v, e, z) in enumerate(s.d): o.hide_render = not a < t < b; k = salida((t - a - .08 * i) / .8) * (1 - .5 * tramo(t, b - .5, b)); o.matrix_world = Matrix.Translation(s.pos + Vector((0, 0, z))) @ Matrix.Rotation(rad(v * (t - a) + i * 70), 4, "Z") @ Matrix.Scale(max(.001, s.r * e * k), 4); o.color = (*c, ventana(t, a, b, .4, .5) * (1, .9, .8)[i])


def orbita(k, t, R, alto, cen, fase):
    """Curva cerrada inclinada con altibajos: cada cinta recorre la suya."""
    w = t * (2.3 + .22 * k) + fase; inc = rad(16 + 15 * k); r = R * (1 + .13 * np.sin(w * 2 + k)); x, y = np.cos(w) * r, np.sin(w) * r * .86; z = np.sin(w + k * 1.3) * R * math.sin(inc) * .95 + alto + .4 * np.sin(w * 3 + k); return np.stack([x + cen[0], y + cen[1], np.maximum(.15, z + cen[2])], -1)


class Cintas:
    """Haces de hilos que orbitan dejando estela; la cabeza va cargada de destellos."""
    def __init__(s, X, t, pos, radio, n=3, alto=3.6, **_):
        s.X, s.t, s.pos, s.R, s.alto, s.n = X, t, np.array(pos, float), radio, alto, n; s.l = [[Lamina(X, f"cinta{k}_{h}", 90, 2, 5, velo=True, tubo=False) for h in range(5)] for k in range(n)]; s.f = [k * math.tau / n for k in range(n)]
    def poner(s, t):
        a, b = s.t
        if not a < t < b: return [l.fuera() for q in s.l for l in q]
        ab = salida((t - a) / 1.1) * (1 + .5 * tramo(t, b - .6, b)); fu = ventana(t, a, b, .3, .5); cola = 1.55 * min(1, (t - a) / 1.2) + .02; u = np.linspace(0, 1, 90); fr = np.array(s.X.cam.matrix_world.translation)
        for k, hs in enumerate(s.l):
            for h, l in enumerate(hs):
                w = (h - 2) * .14; p = orbita(k, t - u * cola, s.R * ab * (1 + w * .22 * (1 + np.sin(u * 5 + h))[...]), s.alto, s.pos, s.f[k] + w * .10) + np.stack([0 * u, 0 * u, w * 1.7 * np.sin(u * 4 + t + h)], -1); p[:, 2] = np.maximum(.12, p[:, 2]); d = np.gradient(p, axis=0); la = np.cross(d, fr - p); la /= np.linalg.norm(la, axis=1, keepdims=True) + 1e-6; e = (.040 if h == 2 else .017) * (1 - u)[:, None] ** .6
                l.poner(np.stack([p - la * e, p + la * e], 1), mezcla(s.X.P["brillo"] if h % 2 else s.X.P.get("brillo2", s.X.P["brillo"]), (1, 1, 1), .28 if h == 2 else .05), np.repeat(((1 - u) ** 1.5 * fu * (1.7 if h == 2 else 1.0))[:, None], 2, 1))


class Carteles:
    """N cuadros con textura mirando a cámara, colocados por una función del tiempo."""
    def __init__(s, X, nombre, tex, n, fuerza, celdas=1):
        s.X, s.n = X, n; s.g = np.random.default_rng(X.e["semilla"] + n + len(nombre)); me = bpy.data.meshes.new(nombre); me.from_pydata([(0, 0, 0)] * (4 * n), [], [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n)]); me.color_attributes.new("col", "FLOAT_COLOR", "POINT"); c = s.g.integers(0, celdas * celdas, n); q = 1 / celdas; uv = np.array([[(x + a) * q, 1 - (y + 1 - b) * q] for x, y in zip(c % celdas, c // celdas) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))], np.float32); me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.reshape(-1)); s.me = me; s.o = objeto(nombre, me, material_textura(X, tex, fuerza, True), sombra=False)
    def poner(s, p, r, col, al, giro):
        M = s.X.cam.matrix_world; dx, dy = np.array(M.col[0][:3]), np.array(M.col[1][:3]); c, z = np.cos(giro)[:, None], np.sin(giro)[:, None]; A, B = dx * c + dy * z, dy * c - dx * z; r = np.asarray(r)[:, None]; s.o.hide_render = False; s.me.vertices.foreach_set("co", np.stack([p - A * r - B * r, p + A * r - B * r, p + A * r + B * r, p - A * r + B * r], 1).astype(np.float32).reshape(-1)); q = np.concatenate([np.broadcast_to(col, (s.n, 3)), np.asarray(al)[:, None]], 1); s.me.color_attributes["col"].data.foreach_set("color", np.repeat(q, 4, 0).astype(np.float32).reshape(-1)); s.me.update()


class Glifos:
    def __init__(s, X, t, pos, radio, n=26, alto=4.5, **_): s.X, s.t, s.p = X, t, np.array(pos, float); s.c = Carteles(X, "glifos", "glifos", n, 4, 4); g = s.c.g; s.a, s.r, s.h, s.f, s.e = g.uniform(0, 6.28, n), radio * g.uniform(.75, 1.35, n), alto + g.uniform(-3.4, 4.6, n), g.uniform(0, 1, n), g.uniform(.34, .70, n)
    def poner(s, t):
        a, b = s.t
        if not a < t < b: s.c.o.hide_render = True; return
        u = np.clip((t - a - s.f * 1.1) / .8, 0, 1); k = 1 - (1 - u) ** 3; sa = tramo(t, b - .55, b); w = s.a + (t - a) * (.42 + .3 * s.f) ; R = s.r * (.25 + .75 * k) * (1 - .8 * sa); p = np.stack([np.cos(w) * R, np.sin(w) * R * .8, np.maximum(.5, s.h * k + .3 * np.sin(t * 1.6 + s.a * 3))], -1) + s.p; c2 = np.array(s.X.P.get("brillo2", s.X.P["brillo"])); col = np.where((s.f > .5)[:, None], c2, np.array(s.X.P["brillo"])) * .8 + .2
        s.c.poner(p, s.e * k, col, u * (1 - sa) * (.55 + .45 * np.sin(t * 3 + s.a * 5) ** 2) * 1.2, .25 * np.sin(t + s.a * 4))


class Destellos4:
    """Brillos de cuatro puntas repartidos por el aro del sello y por la cabeza de las cintas."""
    def __init__(s, X, t, pos, radio, n=34, cintas=0, alto=3.6, orbita=5, **_): s.X, s.t, s.p, s.R, s.k, s.al, s.o = X, t, np.array(pos, float), radio, cintas, alto, orbita; s.c = Carteles(X, "destellos4", "estrella", n + cintas * 8, 5); s.n = n; g = s.c.g; s.a, s.f, s.e = g.uniform(0, 6.28, n), g.uniform(0, 1, n + cintas * 8), g.uniform(.18, .62, n + cintas * 8)
    def poner(s, t):
        a, b = s.t
        if not a < t < b: s.c.o.hide_render = True; return
        R = s.R * rebote((t - a) / .8); w = s.a + (t - a) * .19; P = [np.stack([np.cos(w) * R * .95, 0 * w - .1, np.sin(w) * R * .95], -1) + s.p]
        for k in range(s.k): P.append(orbita(k, t - np.linspace(0, .5, 8), s.o * salida((t - a) / 1.1), s.al, (s.p[0], 0, 0), k * math.tau / s.k))
        cic = (t * (.9 + s.f) + s.f * 9) % 1; br = np.sin(cic * math.pi) ** 3; s.c.poner(np.concatenate(P), s.e * (.35 + .9 * br), np.array(mezcla(s.X.P["brillo"], (1, 1, 1), .6)), br * ventana(t, a, b, .4, .4) * 1.5, s.f * .3)


# ---------- escenario roto ----------
class Cristales:
    """Agujas de cristal que brotan del suelo en abanico y, si se indica, estallan en esquirlas."""
    def __init__(s, X, t, pos, radio=4, n=26, alto=5, rompe=None, sentido=0, **_):
        s.X, s.t, s.ro, s.q = X, t, rompe, []; g = random.Random(X.e["semilla"] + n); m = X._tex.get("cristal")
        if not m:
            m = X._tex["cristal"] = bpy.data.materials.new("cristal"); N, L, b, sal = _nodos(m, "ShaderNodeEmission"); geo = N.new("ShaderNodeNewGeometry"); d = N.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; L.new(geo.outputs["Normal"], d.inputs[0]); d.inputs[1].default_value = Vector((-.45, -.55, .70)); o = N.new("ShaderNodeObjectInfo"); co = N.new("ShaderNodeTexCoord"); se = N.new("ShaderNodeSeparateXYZ"); L.new(co.outputs["Object"], se.inputs[0]); P = X.P["brillo"]; P2 = X.P.get("brillo2", (1, 1, 1)); h = _escala(N, L, se.outputs[2], 0, 1, 0, .34); v = _mate(N, L, "ADD", _mate(N, L, "ADD", _escala(N, L, d.outputs["Value"], -1, 1, 0, .60), h), _mate(N, L, "MULTIPLY", o.outputs["Random"], .10)); r_ = _rampa(N, L, v, [(.18, [q * .16 for q in mezcla(P, X.P["halo"], .5)]), (.40, [q * .42 for q in P]), (.62, [q * .88 for q in P]), (.80, mezcla(P, P2, .55)), (.97, mezcla(P2, (1, 1, 1), .55))]); L.new(r_, b.inputs[0]); L.new(_mate(N, L, "ADD", .95, _mate(N, L, "MULTIPLY", o.outputs["Alpha"], .9)), b.inputs[1])
        for i in range(n):
            u = (i / n) ** .6; a = g.uniform(0, math.tau); d = u * radio; h = alto * (1.12 - .72 * u) * g.uniform(.65, 1.15); w = h * g.uniform(.11, .17); bm = bmesh.new(); k = 6; an = [bm.verts.new((math.cos(j / k * math.tau) * w, math.sin(j / k * math.tau) * w, -.4)) for j in range(k)]; c = [bm.verts.new((math.cos(j / k * math.tau) * w * 1.12, math.sin(j / k * math.tau) * w * 1.12, h * g.uniform(.62, .80))) for j in range(k)]; pu = bm.verts.new((g.uniform(-.3, .3) * w, g.uniform(-.3, .3) * w, h))
            for j in range(k): bm.faces.new((an[j], an[(j + 1) % k], c[(j + 1) % k], c[j])); bm.faces.new((c[j], c[(j + 1) % k], pu))
            o = de_bmesh(f"cristal{i}", bm, m); o.color = (1, 1, 1, 0)
            if X.anime: contorno(o, X, .035)
            ej = Vector((-math.sin(a), math.cos(a), 0)); s.q.append((o, Vector(pos) + Vector((math.cos(a) * d + sentido * d * .8, math.sin(a) * d * .7, 0)), ej, 12 + 30 * u * g.uniform(.7, 1.2), u * .26 + g.uniform(0, .05), Vector((math.cos(a), math.sin(a) * .7, g.uniform(.5, 1.5))).normalized() * g.uniform(9, 24), g.uniform(3, 11), h))
    def poner(s, t):
        for o, p, ej, inc, ret, v, w, h in s.q:
            u = t - s.t - ret; k = rebote(u / .20) if u > 0 else 0; o.hide_render = u <= 0; M = Matrix.Translation(p) @ Matrix.Rotation(rad(inc), 4, ej)
            if s.ro and t > s.ro:
                q = t - s.ro; k *= max(0, 1 - q / 1.5) ** .7 * .55; o.hide_render |= q > 1.5; x = p + Vector((0, 0, h * .4)) + v * (1 - math.exp(-1.6 * q)) / 1.6 + Vector((0, 0, -9 * q * q)); x.z = max(.1, x.z); M = Matrix.Translation(x) @ Matrix.Rotation(w * q, 4, ej) @ Matrix.Rotation(rad(inc), 4, ej)
            o.matrix_world = M @ Matrix.Scale(max(.001, k), 4); o.color = (1, 1, 1, max(0, 1 - u / .35) + (max(0, 1 - (t - s.ro) / .2) if s.ro and t > s.ro else 0))


class Escombros:
    def __init__(s, X, t, pos, n, vel, tam=1.0, color=(.085, .084, .088), fin=1e9, **_):
        g = random.Random(X.e["semilla"] + n); s.t = t; s.fin = fin; s.q = []; mat = X._tex.setdefault("piedra", material_anime("piedra", (1, 1, 1)) if X.anime else X.mat_roca) if color[0] > .1 else X.mat_roca
        for i in range(n):
            z = tam * g.uniform(.09, .34) * (1.9 if g.random() < .12 else 1)
            bm = detalle.piedra(z * .62, i + n, 3 if z > .5 else 2)
            a = g.uniform(0, math.tau); r = g.uniform(.4, 2.6)
            oz = de_bmesh(f"escombro{i}", bm, mat); k = g.uniform(.7, 1.5) if color[0] < .1 else g.uniform(.6, 1.1); oz.color = (*[x * k for x in color], 0)
            s.q.append((oz, Vector(pos) + Vector((math.cos(a) * r, math.sin(a) * r, 0)), Vector((math.cos(a), math.sin(a), g.uniform(.7, 2.2))).normalized() * vel * g.uniform(.35, 1), Vector((g.gauss(0, 1), g.gauss(0, 1), g.gauss(0, 1))).normalized(), g.uniform(4, 14), z))
    def poner(s, t):
        for o, p, v, e, w, z in s.q:
            u = t - s.t; o.hide_render = u <= 0 or t > s.fin
            if o.hide_render: continue
            tv = 2 * v.z / 28; q = min(u, tv); x = p + Vector((v.x, v.y, 0)) * (q + .22 * (1 - math.exp(-6 * max(0, u - tv)))); x.z = max(z * .22, v.z * q - 14 * q * q)
            o.matrix_world = Matrix.Translation(x) @ Matrix.Rotation(w * (q + .1 * (1 - math.exp(-6 * max(0, u - tv)))), 4, e)


class Levitar:
    def __init__(s, X, t, pos, n, radio, **_):
        s.t = t; s.e = Escombros(X, 0, pos, n, 0); g = random.Random(5); s.q = [(o, Vector(pos) + Vector((math.cos(a) * r, math.sin(a) * r, 0)), g.uniform(1, 6), g.random(), e, w) for o, _, _, e, w, z in s.e.q for a, r in [(g.uniform(0, math.tau), g.uniform(1.8, radio))]]
    def poner(s, t):
        for o, p, h, r, e, w in s.q:
            a = s.t[0] + r * 2.4; u = t - a; o.hide_render = u <= 0
            if u > 0:
                cae = max(0, t - s.t[1] + .5); z = h * salida(u / 3.2) + .18 * math.sin(t * 1.7 + r * 9) * min(1, u); o.matrix_world = Matrix.Translation(p + Vector((0, 0, max(.05, z - 14 * cae * cae)))) @ Matrix.Rotation(w * .09 * u, 4, e)


class SueloRoto:
    """Grietas de luz que corren por el suelo y se apagan."""
    def __init__(s, X, t, pos, radio, fin, **_):
        s.X, s.t, s.fin, s.R = X, t, fin, radio; g = random.Random(X.e["semilla"]); V, Q, D = [], [], []
        def rama(p, a, L, w, d0, nivel):
            n = max(3, int(L / .55)); pts = [Vector(p)]
            for _ in range(n): a += g.gauss(0, .34); pts.append(pts[-1] + Vector((math.cos(a), math.sin(a), 0)) * (L / n))
            for i, q in enumerate(pts):
                dr = (pts[min(i + 1, n)] - pts[max(i - 1, 0)]).normalized(); la = Vector((-dr.y, dr.x, 0)) * w * (1 - i / n) * g.uniform(.65, 1.25)
                V.extend([q - la, q + la]); D.extend([d0 + L * i / n] * 2)
                if i: b = len(V); Q.append((b - 4, b - 3, b - 1, b - 2))
                if 0 < i < n and nivel < 2 and g.random() < .34: pend.append((q, a + g.choice((-1, 1)) * g.uniform(.5, 1.1), L * (1 - i / n) * .62, w * .62, d0 + L * i / n, nivel + 1))
        pend = [((pos[0], pos[1], .035), i * math.tau / 11 + g.uniform(-.2, .2), radio * g.uniform(.55, 1), .13, 0, 0) for i in range(11)]
        while pend: rama(*pend.pop())
        me = bpy.data.meshes.new("suelo_roto"); me.from_pydata(V, [], Q); me.color_attributes.new("col", "FLOAT_COLOR", "POINT"); s.me = me; s.D = np.array(D); s.o = objeto("suelo_roto", me, X.luz_mat(7), sombra=False)
    def poner(s, t):
        u = t - s.t; s.o.hide_render = not (0 < u and t < s.fin)
        if s.o.hide_render: return
        av = s.R * 1.3 * salida(u / .55); c = np.zeros((len(s.D), 4), np.float32); cal = np.exp(-u * .9) * .8; c[:, :3] = mezcla(s.X.P["brillo"], (1, 1, 1), .45 * cal)
        c[:, 3] = np.clip((av - s.D) * 3, 0, 1) * (.35 + .65 * math.exp(-u * .5)) * (1 - tramo(t, s.fin - 1.4, s.fin)) * (.85 + .15 * np.sin(s.D * 2 - t * 9))
        s.me.color_attributes["col"].data.foreach_set("color", c.reshape(-1)); s.me.update()


class Estela:
    """Fantasmas del personaje en los instantes anteriores: se lee la velocidad."""
    def __init__(s, X, t, sigue, n=5, **_):
        s.X, s.t, s.q, s.n = X, t, sigue, n
        if "fantasma" not in X._tex: m = bpy.data.materials.new("fantasma"); N, L, e, sal = _nodos(m, "ShaderNodeEmission"); o = N.new("ShaderNodeObjectInfo"); lw = N.new("ShaderNodeLayerWeight"); L.new(o.outputs["Color"], e.inputs[0]); L.new(_mate(N, L, "MULTIPLY", o.outputs["Alpha"], _escala(N, L, lw.outputs["Facing"], 0, 1, .35, 2.6)), e.inputs[1]); tr = N.new("ShaderNodeBsdfTransparent"); ad = N.new("ShaderNodeAddShader"); L.new(e.outputs[0], ad.inputs[0]); L.new(tr.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], sal.inputs[0]); m.surface_render_method = "BLENDED"; X._tex["fantasma"] = m
        A = X.act[sigue]
        def fan(m):
            bm = forma(m) if m == "cabeza" or not A.art else _caja_bm(ARTICULADO[m][0], .06)
            if A.art: bmesh.ops.translate(bm, verts=bm.verts, vec=ARTICULADO[m][1])
            return de_bmesh("fantasma", bm, X._tex["fantasma"], sombra=False)
        s.o = [{m: fan(m) for m in A.obj} for _ in range(n)]
    def poner(s, t):
        a, b = s.t; A = s.X.act[s.q]
        for k, q in enumerate(s.o):
            u = t - .032 * (k + 1); v = a < u < b
            f = marcos(A.pose(u), u, A.fase) if v else None
            for m, o in q.items():
                o.hide_render = not v
                if v: o.matrix_world = f[m]; o.color = (*s.X.P["brillo"], .30 * (1 - k / s.n) ** 1.4)


class Rastro:
    """Cinta que dibuja el recorrido del puño o del pie: hace visible un golpe que dura tres fotogramas."""
    def __init__(s, X, t, de, ancho=.62, punto=None, **_): s.X, s.t, s.de, s.w, s.pu = X, t, de, ancho, punto; s.l = Lamina(X, "rastro", 26, 7, 1.5)
    def poner(s, t):
        a, b = s.t
        if not a < t < b + .10: return s.l.fuera()
        A = s.X.act[s.de[0]]; m = s.de[1]; q = Vector(s.pu) if s.pu else PUNO if m[0] == "a" else PIE if m[:2] == "pp" else Vector((0, 0, 0)); P = []
        for k in range(26): u = max(a, min(b, t) - .0062 * k); P.append(np.array(marcos(A.pose(u), u, A.fase)[m] @ q))
        P = np.array(P); d = np.gradient(P, axis=0); fr = np.array(s.X.cam.matrix_world.translation) - P; la = np.cross(d, fr); la /= np.linalg.norm(la, axis=1, keepdims=True) + 1e-5; u = np.linspace(0, 1, 26)[:, None]; w = np.linspace(-1, 1, 7)[None]
        s.l.poner(P[:, None] + la[:, None] * (w * s.w * (1 - u) ** .7)[..., None], mezcla(s.X.P["brillo"], (1, 1, 1), .15), (1 - u) ** 1.7 * (1 - np.abs(w)) ** 1.3 * 1.1 * (1 - tramo(t, b, b + .10)) * np.minimum(1, np.linalg.norm(P[:1] - P[-1:]) / 1.2))


class Humo:
    """Polvareda: nubes que salen rasas, frenan, suben y se deshacen."""
    def __init__(s, X, t, pos, n=46, radio=9, color=(.42, .36, .33), dura=2.6, denso=1.0, **_): s.de = denso; s.X, s.t, s.p, s.R, s.d, s.col = X, t, np.array(pos, float), radio, dura, np.array(color); s.c = Carteles(X, f"humo{t}", "bruma", n, 0); g = s.c.g; s.c.o.data.materials[0] = _humo_mat(X); s.a, s.r, s.f, s.e = g.uniform(0, 6.28, n), g.uniform(.25, 1, n) ** .7, g.uniform(0, 1, n), g.uniform(1.4, 3.4, n)
    def poner(s, t):
        u = (t - s.t) / s.d
        if not 0 < u < 1: s.c.o.hide_render = True; return
        k = 1 - math.exp(-5.5 * u); R = s.R * s.r * k; e = s.e * (.35 + 1.0 * k) * s.R / 9; p = np.stack([np.cos(s.a) * R, np.sin(s.a) * R, e * .55 + s.f * 3.2 * u * s.R / 9], -1) + s.p; s.c.poner(p, e, s.col * (.75 + .5 * s.f)[:, None], np.clip(u * 14, 0, 1) * (1 - u) ** (2.4 / max(1, s.de)) * (.34 + .26 * s.f) * s.de, s.a + u * (s.f - .5) * 2)


def _humo_mat(X):
    if "humo" not in X._tex:
        m = bpy.data.materials.new("humo"); N, L, e, sal = _nodos(m, "ShaderNodeEmission"); ti = N.new("ShaderNodeTexImage"); ti.image = imagen_vfx(X, "bruma"); ti.extension = "CLIP"; c = N.new("ShaderNodeVertexColor"); c.layer_name = "col"; L.new(c.outputs[0], e.inputs[0]); e.inputs[1].default_value = .8; tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); a = _mate(N, L, "MULTIPLY", ti.outputs[0], _mate(N, L, "MULTIPLY", c.outputs["Alpha"], 1.5)); L.new(_mate(N, L, "MINIMUM", a, 1.0), mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], sal.inputs[0]); m.surface_render_method = "BLENDED"; X._tex["humo"] = m
    return X._tex["humo"]


class Niebla:
    """Bancos de niebla rasos que derivan con el viento. Se abren cerca de la cámara para no taparla."""
    def __init__(s, X, t, n=34, zona=(34, 22), alto=2.2, color=None, densidad=1.0, viento=1.1, pos=(0, 3, 0), **_): s.X, s.t, s.z, s.h, s.de, s.v, s.p = X, t, zona, alto, densidad, viento, np.array(pos, float); s.c = Carteles(X, "niebla", "bruma", n, 0); s.c.o.data.materials[0] = _humo_mat(X); g = s.c.g; s.a, s.b, s.f, s.e = g.uniform(-1, 1, n), g.uniform(-1, 1, n), g.uniform(0, 1, n), g.uniform(3.4, 8.0, n); s.col = np.array(color or mezcla(X.P["halo"], (.34, .38, .44), .72))
    def poner(s, t):
        a, b = s.t; f = ventana(t, a, b, 1.4, 1.2)
        if f <= 0: s.c.o.hide_render = True; return
        x = ((s.a + 1 + t * s.v * (.5 + s.f) / s.z[0]) % 2) - 1; p = np.stack([x * s.z[0], s.b * s.z[1], s.h * (.35 + .8 * s.f) + .25 * np.sin(t * .6 + s.f * 9)], -1) + s.p; d = np.linalg.norm(p - np.array(s.X.cam.matrix_world.translation), axis=1); s.c.poner(p, s.e * (1 + .10 * np.sin(t * .5 + s.f * 7)), s.col * (.7 + .6 * s.f)[:, None], s.de * f * .30 * np.clip(1 - np.abs(x), 0, .25) * 4 * np.clip((d - 5) / 9, 0, 1), s.f * 6 + t * .04 * (s.f - .5))


class Caen:
    """Cosas que caen flotando: petalo, pluma, ceniza, escarcha…"""
    def __init__(s, X, t, n=60, textura="petalo", zona=(16, 8, 14), tam=.32, cae=1.5, viento=1.2, brilla=.9, pos=(0, 0, 0), color=None, **_): s.X, s.t, s.z, s.v, s.w, s.p = X, t, zona, cae, viento, np.array(pos, float); s.c = Carteles(X, f"caen_{textura}", textura, n, brilla * 2); g = s.c.g; s.q = g.uniform(0, 1, (n, 3)); s.f, s.e = g.uniform(0, 6.28, n), tam * g.uniform(.6, 1.3, n); s.col = np.array(color or mezcla(X.P["brillo"], (1, 1, 1), .35))
    def poner(s, t):
        a, b = s.t; f = ventana(t, a, b, .8, .8)
        if f <= 0: s.c.o.hide_render = True; return
        z = 1 - ((1 - s.q[:, 2]) + (t - a) * s.v * (.7 + .5 * s.q[:, 0]) / s.z[2]) % 1; x = ((s.q[:, 0] + (t - a) * s.w / (2 * s.z[0])) % 1) * 2 - 1; p = np.stack([x * s.z[0] + .7 * np.sin(t * 1.3 + s.f), (s.q[:, 1] * 2 - 1) * s.z[1] + .5 * np.cos(t * 1.1 + s.f), z * s.z[2]], -1) + s.p; s.c.poner(p, s.e * (.35 + .65 * np.abs(np.cos(t * 1.7 + s.f))), s.col * (.7 + .5 * s.q[:, 1])[:, None], f * np.clip(z * 9, 0, 1) * np.clip((1 - z) * 7, 0, 1), s.f + t * (s.q[:, 1] - .5) * 3)


class Escudo:
    """Cúpula de hexágonos: nace del suelo, late y se enciende donde recibe golpes (lista [[t, ángulo], …])."""
    def __init__(s, X, t, pos, radio, golpes=(), opacidad=1.0, **_):
        s.X, s.t, s.pos, s.r, s.g, s.op = X, t, Vector(pos), radio, golpes, opacidad; n, m = 48, 14; V = [(math.cos(a / n * math.tau) * math.cos(e / m * math.pi / 2), math.sin(a / n * math.tau) * math.cos(e / m * math.pi / 2), math.sin(e / m * math.pi / 2)) for e in range(m + 1) for a in range(n + 1)]; F_ = [(e * (n + 1) + a, e * (n + 1) + a + 1, (e + 1) * (n + 1) + a + 1, (e + 1) * (n + 1) + a) for e in range(m) for a in range(n)]; me = bpy.data.meshes.new("escudo"); me.from_pydata(V, [], F_); me.shade_smooth(); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [c for f in F_ for i in f for c in (.5 + V[i][0] * .49 * (1 - V[i][2] * .35), .5 + V[i][1] * .49 * (1 - V[i][2] * .35))]); me.color_attributes.new("col", "FLOAT_COLOR", "POINT"); s.V = np.array(V); s.me = me; s.o = objeto("escudo", me, material_textura(X, "escudo", 3.0, True), sombra=False)
    def poner(s, t):
        a, b = s.t; s.o.hide_render = not a < t < b
        if s.o.hide_render: return
        k = rebote((t - a) / .5); s.o.matrix_world = Matrix.Translation(s.pos) @ Matrix.Scale(s.r * k * (1 + .008 * math.sin(t * 6)), 4); al = np.full(len(s.V), .30 * s.op * ventana(t, a, b, .2, .3)) + .5 * np.exp(-(s.V[:, 2] / .12) ** 2)
        for q, an in s.g:
            if 0 <= t - q < .7: d = np.arccos(np.clip(s.V @ np.array([math.cos(rad(an)) * .86, math.sin(rad(an)) * .86, .5]), -1, 1)); al = al + 2.6 * np.exp(-((d - (t - q) * 2.6) / .22) ** 2) * (1 - (t - q) / .7)
        c = np.concatenate([np.broadcast_to(mezcla(s.X.P["brillo"], (1, 1, 1), .12), (len(al), 3)), al[:, None]], 1); s.me.color_attributes["col"].data.foreach_set("color", c.astype(np.float32).reshape(-1)); s.me.update()


def cuadros_de(ruta, fps=15, tope=150):
    """Un archivo del usuario (imagen o vídeo) como lista de imágenes de Blender."""
    import subprocess, tempfile, glob
    ruta = os.path.expanduser(ruta)
    if not os.path.exists(ruta): raise SystemExit(f"No existe el archivo {ruta}")
    if not ruta.lower().endswith((".mp4", ".mov", ".webm", ".mkv", ".gif", ".m4v")): return [bpy.data.images.load(ruta)]
    d = os.path.join(os.path.expanduser("~/.cache"), "vfx_cuadros_" + __import__("hashlib").md5(f"{ruta}{os.path.getmtime(ruta)}{fps}".encode()).hexdigest()[:12])
    if not glob.glob(d + "/*.png"): os.makedirs(d, exist_ok=True); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ruta, "-vf", f"fps={fps},scale=512:-2", "-frames:v", str(tope), d + "/%04d.png"], check=True)
    return [bpy.data.images.load(q) for q in sorted(glob.glob(d + "/*.png"))]


class Imagen:
    """Pega en la escena una imagen o un vídeo del usuario. entra: rebote, fundido o barrido."""
    def __init__(s, X, t, archivo, pos=(0, 2, 5), alto=6, brillo=1.6, entra="rebote", mira=True, fps=15, **_):
        s.X, s.t, s.pos, s.h, s.en, s.mi, s.fps = X, t, Vector(pos), alto, entra, mira, fps; s.im = cuadros_de(archivo, fps); w, h = s.im[0].size; s.as_ = w / h; m = bpy.data.materials.new("pegada"); N, L, e, sal = _nodos(m, "ShaderNodeEmission"); s.ti = N.new("ShaderNodeTexImage"); s.ti.image = s.im[0]; s.ti.extension = "CLIP"; o = N.new("ShaderNodeObjectInfo"); L.new(s.ti.outputs[0], e.inputs[0]); e.inputs[1].default_value = brillo; tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); L.new(_mate(N, L, "MULTIPLY", s.ti.outputs[1], o.outputs["Alpha"]), mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], sal.inputs[0]); m.surface_render_method = "BLENDED"; me = bpy.data.meshes.new("pegada"); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1]); s.o = objeto("pegada", me, m, sombra=False)
    def poner(s, t):
        a, b = s.t; s.o.hide_render = not a < t < b
        if s.o.hide_render: return
        s.ti.image = s.im[int((t - a) * s.fps) % len(s.im)]; u = (t - a) / .5; k = rebote(u) if s.en == "rebote" else 1; sx = min(1, u) if s.en == "barrido" else 1; Q = s.X.cam.matrix_world.to_quaternion().to_matrix().to_4x4() if s.mi else Matrix.Rotation(rad(90), 4, "X"); s.o.matrix_world = Matrix.Translation(s.pos) @ Q @ Matrix.Diagonal((max(.001, s.h / 2 * s.as_ * k * sx), max(.001, s.h / 2 * k), 1, 1)); s.o.color = (1, 1, 1, ventana(t, a, b, .25, .3))


class EnPantalla:
    """Líneas de velocidad y fotograma de impacto: se dibujan al revelar."""
    def __init__(s, X, t, dura=.25, fuerza=1.0, pos=(0, 0, 3), clase="lineas", **_): s.t, s.d, s.f, s.pos, s.clase, s.P = t, dura, fuerza, pos, clase, X.P; X.pantalla.append(s)
    def poner(s, t): pass


# ---------- luz y fondo ----------
class Destello:
    def __init__(s, X, t, pos, fuerza, dura, **_):
        s.X, s.t, s.pos, s.f, s.d = X, t, pos, fuerza, dura; X.destellos.append(s)
        l = bpy.data.lights.new("destello", "POINT"); l.color = X.P["luz"]; l.shadow_soft_size = .4; s.l = l; s.o = bpy.data.objects.new("destello", l); s.o.location = pos; bpy.context.scene.collection.objects.link(s.o)
    def valor(s, t):
        u = t - s.t; return 0 if not 0 <= u < s.d else s.f * min(1, u / .05 + .2) * (1 - u / s.d) ** 3
    def poner(s, t): s.l.energy = 2600 * s.valor(t)


class Foco:
    def __init__(s, X, t, pos, fuerza, **_):
        s.t, s.f = t, fuerza; l = bpy.data.lights.new("foco", "POINT"); l.color = X.P["luz"]; l.shadow_soft_size = .7; s.l = l; o = bpy.data.objects.new("foco", l); o.location = pos; bpy.context.scene.collection.objects.link(o)
    def poner(s, t): s.l.energy = 165 * s.f * ventana(t, *s.t, .4, 1.2) * (1 + .06 * math.sin(t * 9) * math.sin(t * 4.3))


class Fondo:
    """Remate inmenso tras el horizonte: planeta, luna, sol o eclipse."""
    def __init__(s, X, t, clase, **_):
        s.t, s.c, s.X = t, clase, X; s.o = []
        if clase == "ninguno": return
        R = 150; s.R = R; m = bpy.data.materials.new("astro"); N, L, b, sal = _nodos(m, "ShaderNodeBsdfPrincipled"); b.inputs["Roughness"].default_value = .75
        co = N.new("ShaderNodeTexCoord"); rampa = lambda e, ps: _rampa(N, L, e, ps)
        def ru(esc, det, dist=0):
            n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = esc; n.inputs["Detail"].default_value = det; n.inputs["Distortion"].default_value = dist; L.new(co.outputs["Object"], n.inputs["Vector"]); return n.outputs[0]
        if clase == "planeta":
            tierra = rampa(ru(.0125, 12, .35), [(.50, (0, 0, 0)), (.515, (1, 1, 1))]); mar = rampa(ru(.03, 5), [(.35, (.004, .018, .07)), (.7, (.012, .07, .17))])
            suelo = rampa(ru(.05, 12, .4), [(.34, (.035, .10, .025)), (.50, (.10, .15, .05)), (.60, (.26, .23, .17)), (.72, (.42, .42, .42))]); nub = rampa(ru(.028, 14, 1.4), [(.55, (0, 0, 0)), (.74, (1, 1, 1))])
            c = _mix(N, L, tierra, mar, suelo); c = _mix(N, L, nub, c, (.8, .85, .92, 1)); L.new(c, b.inputs["Base Color"])
            bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .8; bp.inputs["Distance"].default_value = 3; L.new(ru(.09, 12), bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
        elif clase == "luna":
            L.new(rampa(ru(.022, 14, .3), [(.38, (.10, .10, .115)), (.62, (.46, .45, .44))]), b.inputs["Base Color"])
            v = N.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = .05; L.new(co.outputs["Object"], v.inputs["Vector"]); bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 1; bp.inputs["Distance"].default_value = 4; L.new(rampa(v.outputs[0], [(.18, (0, 0, 0)), (.42, (1, 1, 1))]), bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
        elif clase == "anillado":  # gigante gaseoso: bandas arrastradas por el viento
            se = N.new("ShaderNodeSeparateXYZ"); L.new(co.outputs["Object"], se.inputs[0]); w = _mate(N, L, "ADD", _mate(N, L, "MULTIPLY", se.outputs[2], .0105), _mate(N, L, "MULTIPLY", _mate(N, L, "SUBTRACT", ru(.020, 9, .6), .5), .34)); t1 = N.new("ShaderNodeTexNoise"); t1.noise_dimensions = "1D"; t1.inputs["Scale"].default_value = 4.2; t1.inputs["Detail"].default_value = 7; L.new(w, t1.inputs["W"]); h = X.P["halo"]; q = mezcla(h, (.8, .5, .3), .55)
            L.new(rampa(t1.outputs[0], [(.30, [k * .16 for k in q]), (.45, [k * .42 for k in mezcla(h, (.5, .3, .35), .6)]), (.56, mezcla(q, (.8, .72, .62), .55)), (.70, [k * .30 for k in q])]), b.inputs["Base Color"])
        elif clase == "eclipse": b.inputs["Base Color"].default_value = (0, 0, 0, 1); b.inputs["Roughness"].default_value = 1; b.inputs["Specular IOR Level"].default_value = 0
        else:
            L.new(rampa(ru(.05, 10, 1.2), [(.3, mezcla(X.P["halo"], (0, 0, 0), .45)), (.7, mezcla(X.P["halo"], (1, 1, .8), .5))]), b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 2.2
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=6, radius=R); s.astro = de_bmesh("astro", bm, m, liso=True, sombra=False)
        # halo: disco mirando a cámara detrás del astro, con nebulosa
        h = bpy.data.materials.new("halo"); N, L, e, sal = _nodos(h, "ShaderNodeEmission"); tr = N.new("ShaderNodeBsdfTransparent"); ad = N.new("ShaderNodeAddShader"); L.new(e.outputs[0], ad.inputs[0]); L.new(tr.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], sal.inputs[0]); h.surface_render_method = "BLENDED"
        co = N.new("ShaderNodeTexCoord"); le = N.new("ShaderNodeVectorMath"); le.operation = "LENGTH"; L.new(co.outputs["Object"], le.inputs[0]); mr = N.new("ShaderNodeMapRange"); mr.inputs[1].default_value = R * .985; mr.inputs[2].default_value = R * 1.5; mr.inputs[3].default_value = 1; mr.inputs[4].default_value = 0; L.new(le.outputs["Value"], mr.inputs[0])
        po = N.new("ShaderNodeMath"); po.operation = "POWER"; po.inputs[1].default_value = 3.4 if clase != "eclipse" else 5; L.new(mr.outputs[0], po.inputs[0]); n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = .022; n.inputs["Detail"].default_value = 9; n.inputs["Distortion"].default_value = 1.2; L.new(co.outputs["Object"], n.inputs["Vector"]); nr = N.new("ShaderNodeMapRange"); nr.inputs[1].default_value = .3; nr.inputs[2].default_value = .75; nr.inputs[3].default_value = .12; nr.inputs[4].default_value = 1.7; L.new(n.outputs[0], nr.inputs[0])
        a = N.new("ShaderNodeMath"); a.operation = "MULTIPLY"; L.new(po.outputs[0], a.inputs[0]); L.new(nr.outputs[0], a.inputs[1]); s.hm = N.new("ShaderNodeMath"); s.hm.operation = "MULTIPLY"; L.new(a.outputs[0], s.hm.inputs[0]); L.new(s.hm.outputs[0], e.inputs["Strength"]); e.inputs["Color"].default_value = (*X.P["halo"], 1)
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=64, radius=R * 1.6, matrix=Matrix.Rotation(rad(90), 4, "X")); s.halo = de_bmesh("halo", bm, h, sombra=False)
        # orilla fina de atmósfera
        at = bpy.data.materials.new("atmosfera"); N, L, e, sal = _nodos(at, "ShaderNodeEmission"); at.surface_render_method = "BLENDED"; tr = N.new("ShaderNodeBsdfTransparent"); ad = N.new("ShaderNodeAddShader"); L.new(e.outputs[0], ad.inputs[0]); L.new(tr.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], sal.inputs[0]); lw = N.new("ShaderNodeLayerWeight"); po = N.new("ShaderNodeMath"); po.operation = "POWER"; po.inputs[1].default_value = 7; L.new(lw.outputs["Facing"], po.inputs[0]); s.am = N.new("ShaderNodeMath"); s.am.operation = "MULTIPLY"; L.new(po.outputs[0], s.am.inputs[0]); L.new(s.am.outputs[0], e.inputs["Strength"]); e.inputs["Color"].default_value = (*mezcla(X.P["halo"], (.45, .65, 1) if clase == "planeta" else (1, 1, 1), .5), 1)
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=R * 1.006); s.atm = de_bmesh("atmosfera", bm, at, liso=True, sombra=False)
        s.sol = bpy.data.lights.new("contraluz", "SUN"); s.sol.color = mezcla((1, 1, 1), X.P["halo"], .25); so = bpy.data.objects.new("contraluz", s.sol); so.rotation_euler = Vector((.42, -.30, .86)).to_track_quat("Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(so)
        s.o = [s.astro, s.halo, s.atm]
        if clase == "anillado":
            an = bpy.data.materials.new("anillos"); N, L, b, sal = _nodos(an, "ShaderNodeBsdfDiffuse"); an.surface_render_method = "BLENDED"; co = N.new("ShaderNodeTexCoord"); le = N.new("ShaderNodeVectorMath"); le.operation = "LENGTH"; L.new(co.outputs["Object"], le.inputs[0]); q = N.new("ShaderNodeTexNoise"); q.noise_dimensions = "1D"; q.inputs["Scale"].default_value = .16; q.inputs["Detail"].default_value = 9; q.inputs["Roughness"].default_value = .7; L.new(le.outputs["Value"], q.inputs["W"]); al = _mate(N, L, "MULTIPLY", _escala(N, L, q.outputs[0], .40, .60, .0, .85), _mate(N, L, "MULTIPLY", _escala(N, L, le.outputs["Value"], R * 1.24, R * 1.30, 0, 1), _escala(N, L, le.outputs["Value"], R * 2.02, R * 2.18, 1, 0)))
            b.inputs[0].default_value = (*mezcla(X.P["halo"], (.95, .85, .72), .7), 1); em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (*mezcla(X.P["halo"], (1, .9, .8), .5), 1); em.inputs[1].default_value = .16; ad = N.new("ShaderNodeAddShader"); L.new(b.outputs[0], ad.inputs[0]); L.new(em.outputs[0], ad.inputs[1]); tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); L.new(al, mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(ad.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], sal.inputs[0])
            n = 160; me = bpy.data.meshes.new("anillos"); me.from_pydata([(math.cos(a / n * math.tau) * q, math.sin(a / n * math.tau) * q, 0) for q in (R * 1.22, R * 2.2) for a in range(n)], [], [(a, (a + 1) % n, n + (a + 1) % n, n + a) for a in range(n)]); s.anillos = objeto("anillos", me, an, sombra=False); s.o.append(s.anillos)
    def poner(s, t):
        if s.c == "ninguno": return
        x = min(1, max(0, (t - s.t[0]) / max(.1, s.t[1] - s.t[0]))); k = x ** 3 * (x * (x * 6 - 15) + 10); v = t > s.t[0]
        for o in s.o: o.hide_render = not v
        s.sol.energy = 2.2 * k
        z = -s.R * 1.12 + s.R * (1.02 if s.c != "eclipse" else 1.75) * k
        p = Vector((14, 345, z)); s.astro.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(rad(24 + t * .5), 4, "Y") @ Matrix.Rotation(rad(200), 4, "Z"); s.atm.location = p; s.halo.location = p + Vector((0, 60, 0))
        if s.c == "anillado": s.anillos.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(rad(-19), 4, "Y") @ Matrix.Rotation(rad(-15), 4, "X") @ Matrix.Rotation(rad(t * .6), 4, "Z"); s.astro.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(rad(-19), 4, "Y") @ Matrix.Rotation(rad(-15), 4, "X") @ Matrix.Rotation(rad(t * 1.5), 4, "Z")
        s.hm.inputs[1].default_value = (1.5 if s.c != "eclipse" else 4.5) * k; s.am.inputs[1].default_value = (3.2 if s.c != "sol" else .5) * k


def _rampa(N, L, ent, puntos):
    r = N.new("ShaderNodeValToRGB"); el = r.color_ramp.elements
    while len(el) < len(puntos): el.new(.5)
    for e, (p, c) in zip(el, puntos): e.position = p; e.color = (*c[:3], 1)
    L.new(ent, r.inputs[0]); return r.outputs[0]


def _mix(N, L, f, a, b):
    m = N.new("ShaderNodeMix"); m.data_type = "RGBA"; L.new(f, m.inputs[0])
    for i, v in ((6, a), (7, b)):
        if isinstance(v, tuple): m.inputs[i].default_value = v
        else: L.new(v, m.inputs[i])
    return m.outputs[2]


class Mundo:
    def __init__(s, X, t, **_): s.t = t; X.mundo_t = t
    def poner(s, t): pass


CAPAS = dict(cristales=Cristales, rastro=Rastro, niebla=Niebla, caen=Caen, escudo=Escudo, imagen=Imagen, estela=Estela, humo=Humo, lineas=EnPantalla, marco=lambda X, **k: EnPantalla(X, clase="marco", **k), sello=Sello, remolino=Remolino, cintas=Cintas, glifos=Glifos, destellos4=Destellos4, copos=Copos, chispas=Chispas, polvo=Polvo, absorber=Absorber, onda=Onda, columna=Columna, haz=Haz, aura=Aura, rayos=Rayos, tajo=Tajo, esfera=Esfera,
             escombros=Escombros, levitar=Levitar, suelo_roto=SueloRoto, destello=Destello, foco=Foco, fondo=Fondo, mundo=Mundo)

import decorado; CAPAS.update(decorado.CAPAS)


class Vista:
    """La misma escena vista con otra paleta."""
    def __init__(s, X, P): s.__dict__.update(_X=X, P=P)
    def __getattr__(s, k): return getattr(s._X, k)


class Escena:
    def __init__(s, e, ancho=640, alto=360, exporta=False):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s.e, s.P = e, e["paleta"]; s.exporta = exporta; s._luz = {}; s._img = {}; s._tex = {}; s.flujo = []; s.destellos = []; s.pantalla = []; import estilos; s.anime = e.get("estilo") in estilos.CON_CONTORNO; s.lugar = e.get("lugar"); s.mundo_t = None; sc = s.sc = bpy.context.scene
        sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = ancho, alto, 100
        sc.eevee.taa_render_samples = 24; sc.eevee.use_raytracing = True; sc.eevee.ray_tracing_options.resolution_scale = "2"; sc.eevee.shadow_pool_size = "1024"
        sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.render.image_settings.file_format = "PNG"
        cd = bpy.data.cameras.new("cam"); cd.sensor_fit = "VERTICAL"; s.cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(s.cam); sc.camera = s.cam; cd.clip_end = 2000
        P = s.P; s.mat_cuerpo = material_objeto("cuerpo", P["brillo"], rug=.52, k=6, relieve=.10); s.mat_celda = material_objeto("celda", P["brillo"], P["metal"], .30, 14, relieve=.32, ao=.45, calor=1.8); s.mat_nucleo = material_objeto("nucleo", P["brillo"], k=26, ao=0)
        s.mat_roca = material_objeto("roca", P["brillo"], rug=.82, k=4, relieve=.9, ao=.75); s.mat_filo = material("filo", (.7, .72, .78), .22, .9, P["brillo"], .5)
        if s.anime:
            s.mat_cuerpo = material_anime("cuerpo", (1, 1, 1)); m = s.mat_linea = bpy.data.materials.new("linea"); N, L, q, sal = _nodos(m, "ShaderNodeEmission"); q.inputs[0].default_value = (.012, .010, .018, 1); m.use_backface_culling = True; m.use_backface_culling_shadow = True
        s.mat_tela = material_anime("tela", (1, 1, 1)) if s.anime else s.mat_cuerpo
        s._mundo(); s._plato()
        if s.lugar: s._rocas()
        if s.lugar: q = s.lugar["sol"]; l = bpy.data.lights.new("sol", "SUN"); l.energy = q[1]; l.color = q[2]; l.angle = .02; o = bpy.data.objects.new("sol", l); o.rotation_euler = Vector(q[0]).to_track_quat("Z", "Y").to_euler(); sc.collection.objects.link(o)
        s.act = {a["id"]: Actor(s, **a) for a in e["actores"]}
        for c in e["capas"]:  # "en": ["jara", "bd"] coloca la capa en ese puño justo en su instante
            if "en" in c: t = c["t"][0] if isinstance(c["t"], (list, tuple)) else c["t"]; A = s.act[c["en"][0]]; q = marcos(A.pose(t), t, A.fase)[c["en"][1]] @ (PUNO if c["en"][1][:2] == "ab" else PIE if c["en"][1][:2] == "pp" else Vector((0, 0, -1.0))); c["pos"] = (q.x, q.y - c.get("delante", .5), max(.1, q.z))
        s.capas = [CAPAS[c["tipo"]](Vista(s, c["paleta"]) if "paleta" in c else s, **{k: v for k, v in c.items() if k not in ("tipo", "paleta", "en", "delante", "vol", "tono", "sin_contacto")}) for c in e["capas"]]
        s.capas += [CoposCuerpo(s, a) for a in s.act.values() if a.c]

    def luz_mat(s, f, velo=False, tubo=False):
        k = (f, velo, tubo)
        if k not in s._luz: s._luz[k] = material_luz(f"luz{k}", f, velo=velo, tubo=tubo, flujo=s.flujo)
        return s._luz[k]

    def _mundo(s):
        w = bpy.data.worlds.new("mundo"); s.sc.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links; bg = N["Background"] if "Background" in N else N.new("ShaderNodeBackground")
        co = N.new("ShaderNodeTexCoord"); se = N.new("ShaderNodeSeparateXYZ"); L.new(co.outputs["Generated"], se.inputs[0])
        r = N.new("ShaderNodeValToRGB"); L.new(se.outputs[2], r.inputs[0]); s.cr = r.color_ramp.elements; s.cr[0].position = 0; s.cr[1].position = .42
        v = N.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 95; L.new(co.outputs["Generated"], v.inputs["Vector"]); es = N.new("ShaderNodeMapRange"); es.inputs[1].default_value = .045; es.inputs[2].default_value = .0; es.inputs[3].default_value = 0; es.inputs[4].default_value = 1; L.new(v.outputs["Distance"], es.inputs[0])
        s.est = N.new("ShaderNodeMath"); s.est.operation = "MULTIPLY"; L.new(es.outputs[0], s.est.inputs[0]); ad = N.new("ShaderNodeVectorMath"); ad.operation = "ADD"; L.new(r.outputs[0], ad.inputs[0]); L.new(s.est.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], bg.inputs[0])
        if s.lugar: s._nubes(N, L, co, se, ad.outputs[0], bg)
        # Los metales son lo que reflejan: el objetivo ve el cielo, los reflejos ven un plató con paneles de luz.
        pl = N.new("ShaderNodeBackground"); rf = N.new("ShaderNodeVectorMath"); rf.operation = "ADD"; base = _rampa(N, L, _escala(N, L, se.outputs[2], -1, 1, 0, 1), [(0, (.010, .011, .013)), (.47, (.020, .024, .030)), (.53, (.16, .19, .23)), (.72, (.035, .042, .055)), (1, (.10, .12, .15))]); L.new(base, rf.inputs[0])
        luces = None
        for d, an, c in (((-.55, -.70, .45), .87, mezcla(s.P["luz"], (1, 1, 1), .35)), ((.80, -.35, .30), .93, (.55, .72, 1.0)), ((.1, .85, .50), .90, mezcla(s.P["halo"], (.8, .9, 1), .75))):
            dt = N.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"; L.new(co.outputs["Generated"], dt.inputs[0]); dt.inputs[1].default_value = Vector(d).normalized(); f = _escala(N, L, dt.outputs["Value"], an - .05, an + .05, 0, 5.0)
            vs = N.new("ShaderNodeVectorMath"); vs.operation = "SCALE"; vs.inputs[0].default_value = c; L.new(f, vs.inputs["Scale"])
            if luces: q = N.new("ShaderNodeVectorMath"); q.operation = "ADD"; L.new(luces, q.inputs[0]); L.new(vs.outputs[0], q.inputs[1]); luces = q.outputs[0]
            else: luces = vs.outputs[0]
        L.new(luces, rf.inputs[1]); L.new(rf.outputs[0], pl.inputs[0]); pl.inputs[1].default_value = .24
        lp = N.new("ShaderNodeLightPath"); mz = N.new("ShaderNodeMixShader"); L.new(lp.outputs["Is Camera Ray"], mz.inputs[0]); L.new(pl.outputs[0], mz.inputs[1]); L.new(bg.outputs[0], mz.inputs[2]); L.new(mz.outputs[0], next(n for n in N if n.type == "OUTPUT_WORLD").inputs[0])

    def _nubes(s, N, L, co, se, cielo, bg):
        """Nubes de dos tonos en perspectiva, más densas hacia el horizonte."""
        q = s.lugar; z = _mate(N, L, "ADD", se.outputs[2], .10); k = N.new("ShaderNodeVectorMath"); k.operation = "SCALE"; L.new(co.outputs["Generated"], k.inputs[0]); L.new(_mate(N, L, "DIVIDE", 1.0, z), k.inputs["Scale"]); n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = q.get("nubes", .62); n.inputs["Detail"].default_value = 11; n.inputs["Roughness"].default_value = .57; n.inputs["Distortion"].default_value = .5; L.new(k.outputs[0], n.inputs["Vector"]); f = _mate(N, L, "MULTIPLY", _escala(N, L, n.outputs[0], .50, .57, 0, .80), _escala(N, L, se.outputs[2], .015, .10, 0, 1)); c = _rampa(N, L, n.outputs[0], [(.50, mezcla(q["horizonte"], q["cenit"], .45)), (.60, mezcla(q["horizonte"], (1, 1, 1), .10)), (.72, mezcla(q["horizonte"], (1, .97, .92), .42 if max(q["horizonte"]) > .5 else .14))]); L.new(_mix(N, L, f, cielo, c), bg.inputs[0])

    def _plato(s):
        m = material("suelo", s.lugar["suelo"] if s.lugar else (.0085, .0095, .0105), .5); N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
        n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = .16; n.inputs["Detail"].default_value = 6; co = N.new("ShaderNodeTexCoord"); L.new(co.outputs["Object"], n.inputs["Vector"]); L.new(_rampa(N, L, n.outputs[0], [(.3, (.34, .34, .34)), (.7, (.50, .50, .50))]), b.inputs["Roughness"]); b.inputs["Specular IOR Level"].default_value = .32
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .025; bp.inputs["Distance"].default_value = .05; L.new(_ruido3(N, L, co.outputs["Object"], 2.2, 5), bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=96, radius=270); q = de_bmesh("suelo", bm, m)
        if s.lugar:  # tierra viva: manchas, grietas secas y grano; la luz rasante dibuja el relieve
            q.location.z = -.55; de_bmesh("suelo_cerca", detalle.suelo(), m, liso=True); v = co.outputs["Object"]; C = s.lugar["suelo"]; a, f = _ruido3(N, L, v, .10, 8, .6), _ruido3(N, L, v, 1.9, 9, .68); w = N.new("ShaderNodeVectorMath"); w.operation = "ADD"; L.new(v, w.inputs[0]); n3 = N.new("ShaderNodeTexNoise"); n3.inputs["Scale"].default_value = .7; L.new(v, n3.inputs["Vector"]); L.new(n3.outputs[1], w.inputs[1]); vo = N.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = .52; L.new(w.outputs[0], vo.inputs["Vector"]); gr = _mate(N, L, "MULTIPLY", _escala(N, L, vo.outputs[0], 0, .035, 1, 0), _escala(N, L, a, .44, .60, 0, .8)); col = _rampa(N, L, _mate(N, L, "ADD", _mate(N, L, "MULTIPLY", a, .55), _mate(N, L, "MULTIPLY", f, .45)), [(.34, [c * .50 for c in C]), (.50, C), (.66, [min(1, c * 1.55) for c in C])]); L.new(_mix(N, L, gr, col, (*[c * .22 for c in C], 1)), b.inputs["Base Color"]); L.new(_escala(N, L, f, .3, .7, .52, .92), b.inputs["Roughness"]); b2 = N.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = .75; b2.inputs["Distance"].default_value = .16; L.new(_mate(N, L, "SUBTRACT", _mate(N, L, "MULTIPLY", f, .8), gr), b2.inputs["Height"]); L.new(b2.outputs[0], b.inputs["Normal"])
        for n, e, col, rot, tam in (("clave", 330, (.80, .88, 1), (48, 0, 24), 5), ("contra", 620, (.72, .84, 1), (-62, 0, 14), 5), ("relleno", 70, (.6, .7, .85), (64, 0, -58), 9)):
            e = e * (s.lugar or {}).get("focos", 1); l = bpy.data.lights.new(n, "AREA"); l.energy = e * 3; l.color = col; l.size = tam; l.specular_factor = .4 if n == "contra" else .8; o = bpy.data.objects.new(n, l); o.rotation_euler = [rad(a) for a in rot]; o.location = o.rotation_euler.to_matrix() @ Vector((0, 0, 17)) + Vector((0, 0, 3)); s.sc.collection.objects.link(o)

    def _rocas(s):
        """Escenario: agujas erosionadas, dos cordilleras, suelo con relieve, cantos sueltos y matas."""
        q = s.lugar; g = random.Random(11); m = material_anime("roca_lugar", (0, 0, 0), roca=True) if s.anime else material_objeto("roca_lugar", (1, 1, 1), rug=.9, k=0, relieve=.8); ho, ce, ro = q["horizonte"], q["cenit"], q["roca"]; mal = [detalle.roca(1.0, 3.2, k) for k in range(7)]; mal = [(lambda me, b: (b.to_mesh(me), b.free(), me.shade_smooth(), me.set_sharp_from_angle(angle=rad(38)), me.materials.append(m), me)[-1])(bpy.data.meshes.new(f"aguja{k}"), b) for k, b in enumerate(mal)]; pon = lambda me, x, y, z, e, c, gi=0: (lambda o: (s.sc.collection.objects.link(o), setattr(o, "matrix_world", Matrix.Translation((x, y, z)) @ Matrix.Rotation(gi, 4, "Z") @ Matrix.Diagonal((*e, 1))), setattr(o, "color", (*c, 0)), o)[-1])(bpy.data.objects.new(me.name, me))
        for i in range(q.get("rocas", 0)):
            a = g.uniform(0, math.pi); d = g.uniform(34, 170); h = g.uniform(6, 30) * (.5 + d / 120); w = h * g.uniform(.20, .40); pon(mal[i % 7], math.cos(a) * d * 1.25, 14 + math.sin(a) * d, -.6, (w, w * g.uniform(.8, 1.1), h / 3.2), mezcla([c * g.uniform(.8, 1.2) for c in ro], ho, min(1, d / 190) * .66), g.uniform(0, 6))
            for _ in range(3): b = g.uniform(0, 6.28); e = w * g.uniform(.25, .6); pon(mal[g.randrange(7)], math.cos(a) * d * 1.25 + math.cos(b) * w * 1.7, 14 + math.sin(a) * d + math.sin(b) * w * 1.5, -.4, (e, e, e * g.uniform(.25, .5)), mezcla([c * g.uniform(.8, 1.2) for c in ro], ho, min(1, d / 190) * .66), b)
        for R, h, k in ((235, 46, .74), (262, 74, .86)) if q.get("cordillera", True) else (): o = de_bmesh("cordillera", detalle.cordillera(R, h, R * .1), m, liso=True, sombra=False); o.color = (*mezcla(ro, mezcla(ho, ce, .18), k), 0)
        ca = [de_bmesh(f"canto{k}", detalle.piedra(.5, 40 + k, 2), m).data for k in range(5)]; [bpy.data.objects.remove(o) for o in [o for o in bpy.data.objects if o.name.startswith("canto")]]
        for _ in range(q.get("cantos", 420)):  # cantos: muchos y pequeños cerca, pocos y grandes lejos; el centro queda libre para pelear
            x, y = g.gauss(0, 20), g.uniform(-9, 46); e = g.uniform(.05, .22) * (1 + 5 * (g.random() < .06))
            if e > .3 and abs(y) < 7: continue
            pon(ca[g.randrange(5)], x, y, e * .12, (e, e, e * .8), [c * g.uniform(.7, 1.3) for c in ro], g.uniform(0, 6))
        ma = [de_bmesh(f"mata{k}", detalle.mata(k), s.mat_tela).data for k in range(4)]; [bpy.data.objects.remove(o) for o in [o for o in bpy.data.objects if o.name.startswith("mata")]]; cm = q.get("mata", mezcla(ro, ho, .35))
        for _ in range(q.get("matas", 170)):
            x, y = g.gauss(0, 24), g.uniform(3.5, 44) if g.random() < .85 else g.uniform(-9, -4); e = g.uniform(.5, 1.5); pon(ma[g.randrange(4)], x, y, 0, (e, e, e * g.uniform(.7, 1.3)), [c * g.uniform(.7, 1.25) for c in cm], g.uniform(0, 6))

    def camara(s, t):
        """Entre cortes la cámara recorre una sola curva: no se para en cada punto."""
        C = s.e["camara"]; a = max([0] + [i for i, k in enumerate(C) if k[4] == "corte" and k[0] <= t]); b = next((i for i in range(a + 1, len(C)) if C[i][4] == "corte"), len(C)); P = C[a:b]; ts = [k[0] for k in P]
        q = lambda i, e: canal(ts, [k[i][e] for k in P], t, 2.0, .12)
        return [Vector([q(1, e) for e in range(3)]), Vector([q(2, e) for e in range(3)]), canal(ts, [k[3] for k in P], t, 20.0, .12)]

    def vista(s, t):
        """Cámara tal como se ve: recorrido, deriva de mano, sacudida y empujón de zoom. La usa también el revisor."""
        p, o, f = Escena.camara(s, t); q = 0
        for a, fu, d in s.e["sacudidas"]:
            if 0 <= t - a < d: q += fu * (1 - (t - a) / d) ** 2
        N = lambda i, v: noise.noise(Vector((t * v + i * 13, i, 0)))  # deriva lenta de mano + sacudida solo en los golpes
        o = o + Vector([N(i, .55) * .07 + N(i, 10) * q for i in (1, 2, 3)]); p = p + Vector([N(i, .45) * .12 + N(i, 10) * q * .7 for i in (4, 5, 6)]); p.z = max(.35, p.z)
        return p, o, f - min(7.0, 8.5 * q)

    def poner(s, t):
        p, o, f = s.vista(t); s.cam.matrix_world = Matrix.Translation(p) @ (o - p).to_track_quat("-Z", "Y").to_matrix().to_4x4(); s.cam.data.angle = rad(f)
        d = (o - p).length; s.cam.data.dof.use_dof = d < 8; s.cam.data.dof.focus_distance = d - .4; s.cam.data.dof.aperture_fstop = .35  # planos cortos: fondo desenfocado
        k = tramo(t, *s.mundo_t[:2]) * (1 - (tramo(t, *s.mundo_t[2:4]) if len(s.mundo_t) > 3 else 0)) if s.mundo_t else 0; L_ = s.lugar; g = (.050, .066, .070); c = s.P["cielo"]
        s.cr[0].color = (*mezcla(g, [x * 1.5 for x in c], k), 1); s.cr[1].color = (*mezcla([x * .55 for x in g], [x * .35 for x in c], k), 1); s.est.inputs[1].default_value = 1.6 * k * s.e["estrellas"]
        if L_: q = .78 * k if L_.get("oscurece", True) else 0; s.cr[0].color = (*mezcla(L_["horizonte"], [x * 1.5 for x in c], q), 1); s.cr[1].color = (*mezcla(L_["cenit"], [x * .4 for x in c], q), 1); s.est.inputs[1].default_value = L_.get("estrellas", 0)
        for q in s.flujo: q.default_value = (t * .7, -t * 9, t * 1.3)
        for a in s.act.values(): a.poner(t)
        for c in s.capas: c.poner(t)
        bpy.context.view_layer.update()

    def exposicion(s, t):
        d = s.e["duracion"]; return tramo(t, 0, .7) * (1 - tramo(t, d - .7, d)) if s.e["receta"] == "ejecucion" else tramo(t, 0, .3) * (1 - tramo(t, d - .4, d))
