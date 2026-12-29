"""«Monte partido»: pelea original de noche entre dos muñecos, en una ciudad de piedra a los pies de una montaña. 23 s:
intercambio en la avenida, vuelo a través de tres edificios, impacto contra la ladera, combate en el aire, torre hundida
y un choque final que abre la montaña en dos y deja ver la luna."""
import math, random

# piedra clara, piedra media, piedra oscura, cornisa, ventana encendida (4.º valor = luz), roca, roca oscura, pintura del suelo
COL = [(.30, .31, .38), (.22, .23, .30), (.13, .14, .20), (.36, .33, .36), (1, .55, .16, .13), (.17, .17, .23), (.11, .11, .16), (.42, .42, .46)]


def edificio(x, y, an, fo, pisos, t0=None, lado=1, nivel=1, h=3.0, sem=0, fuerza=1.0):
    """Edificio por plantas con ventanas encendidas. Con t0, revienta en la planta «nivel» y lo de arriba se desploma."""
    g = random.Random(sem); P = [["caja", (x, y, .2), (an + 1.0, fo + 1.0, .4), (0, 0, 0), 2]]; c0 = sem % 3
    for k in range(pisos):
        z = .4 + h * (k + .5); e = 1 - .05 * k; te = None if t0 is None else t0 + (.0 if k == nivel else .05 + .06 * abs(k - nivel))
        for i in (-1, 1):
            for j in ((-1, 1) if t0 is not None and pisos < 6 else (0,)):
                p = ["caja", (x + i * an * e / 4, y + j * fo * e / 4, z), (an * e / 2 * .99, fo * e / (2 if j else 1) * .99, h * .98), (0, 0, 0), (c0 + k) % 3]
                if te is not None:
                    v = (g.uniform(9, 17) if k == nivel else g.uniform(1, 6)) * fuerza; p += [te, (lado * v, (g.uniform(2, 9) if j > 0 else g.uniform(0, 4)) * fuerza, g.uniform(2, 9) if k == nivel else g.uniform(-2, 3)), (g.uniform(-.6, .6), lado, g.uniform(-.4, .4)), g.uniform(50, 190), 0]
                P.append(p)
        if g.random() < .86: w = ["caja", (x - g.choice((0, .12)) * an, y - fo * e / 2 - .05, z + .1), (an * e * g.choice((.72, .5, .36)), .12, h * .34), (0, 0, 0), 4]; P.append(w + ([te, (0, 0, 0), (0, 0, 1), 0, -1] if te is not None else []))
    P.append(["caja", (x, y, .4 + h * pisos + .25), (an * .92 + .5, fo * .92 + .5, .5), (0, 0, 0), 3] + ([t0 + .1, (lado * 4 * fuerza, g.uniform(1, 5), 2), (.3, lado, 0), 70, 0] if t0 is not None else []))
    return P


def cota(dx, dy):
    """Altura de la montaña a (dx, dy) de su cumbre: crestas que bajan en radios y repisas."""
    r, an = math.hypot(dx, dy * 1.2), math.atan2(dy, dx); R = 47 * (1 + .15 * math.sin(an * 3 + 1) + .11 * math.sin(an * 7 + 2.3) + .06 * math.sin(an * 13 + .5)); u = max(0.0, 1 - r / R); h = 62 * u ** 1.4 * (1 + .09 * math.sin(r * .55 + an * 4) + .05 * math.sin(r * 1.3 - an * 9)); return h + 1.3 * math.sin(h * .75) * min(1, h / 6)


def corte(y): return 2.6 * math.sin(y * .33) + 1.5 * math.sin(y * .9 + 1) + .8 * math.sin(y * 2.1)  # por dónde se parte


def ladera(dx, z):
    """Distancia a la cumbre, hacia la cámara, en la que la ladera tiene la altura z."""
    y = -46.0
    while y < 0 and cota(dx, y) < z: y += .25
    return y


def gira_en(c, a):
    """Clave de grupo que inclina «a» grados (eje Y) alrededor del punto c."""
    r = math.radians(a); x, y, z = c; return (x - (math.cos(r) * x + math.sin(r) * z), 0, z - (-math.sin(r) * x + math.cos(r) * z))


def monte_partido(p, final):
    from recetas import _Pelea, ART, ATAQUES, PALETAS, LUCHADORES, punto
    A, B = "claro", "oscuro"; d = _Pelea(A, B, "ciudad"); hu = d.lu["humo"]; cap = lambda tipo, **k: d.c.append(dict(tipo=tipo, **k)); lis = lambda q: {k: (list(v) if isinstance(v, (tuple, list)) else v) for k, v in q.items()}
    def pose(q, t, n, x, z, g, y=0, **k): P = lis({**(n if isinstance(n, dict) else ART[n]), **k}); P.update(pos=(x, y, z), giro=g); d._corta(q, t); d._pon(q, t, P); return P
    def alinea(q, t, n, m, o, g, **k): P = lis({**ART.get(n, {}), **k}) if isinstance(n, str) else lis({**n, **k}); P.update(pos=(0, 0, 0), giro=g); f = punto(P, m); return pose(q, t, P, o[0] - f[0], o[2] - f[2], g, o[1] - f[1])
    humo = lambda t, x, z, r, n=20, du=1.6, y=0: cap("humo", t=t, pos=(x, y, z), radio=r, n=n, dura=du, color=hu, denso=1.6); S = []; est = lambda q, a, b, n=6: cap("estela", paleta=d.P[q], t=[a, b], sigue=q, n=n)
    # 1 · la avenida: el oscuro entra corriendo y se cruzan golpes sin parar
    I = -62  # la pelea avanza hacia +X y acaba en el centro, frente a la montaña
    pose(A, 0, "guardia", I - 4.6, 2.66, 0); pose(B, 0, "quieto", I + 7.0, 3.0, 180); pose(A, .7, "guardia", I - 4.4, 2.56, 0); pose(B, .55, "rodilla", I + 7.2, 2.0, 180); pose(B, .92, "carrera", I + 1.6, 2.45, 180); est(B, .6, 1.1); pose(A, .95, "guardia", I - 4.4, 2.6, 0)
    d.ataca(1.14, B, "directo", .6, bloquea=True); d.ataca(1.44, B, "croche", .5, bloquea=True); d.ataca(1.74, A, "cuerpo", .5, empuje=.4); d.ataca(2.02, A, "directo_i", .4, empuje=.4); d.ataca(2.32, B, "rodillazo", .55, empuje=.5); d.ataca(2.62, B, "directo", .55, empuje=.5); d.ataca(2.94, A, "croche", .7, empuje=.6); x = d.ataca(3.34, A, "patada", 1.15, empuje=.8, sigue=False, marco=True, reaccion="lanzado")
    # 2 · atraviesa tres edificios seguidos
    X = [x + 10, x + 22, x + 34]; T = [3.62, 3.98, 4.34]; pose(A, 3.62, "guardia", x - 2.6, 2.6, 0); est(B, 3.36, 4.9, 7)
    for i, (xe, te) in enumerate(zip(X, T)):
        S += edificio(xe, 0, 7.5, 7, 5 - i % 2, t0=te, lado=1, nivel=1, sem=20 + i); pose(B, te, "lanzado", xe - 3.6, 5.0 - .3 * i, 180 , incl=-80 - 4 * i, y=0); d.golpe(te, A, (xe - 3.6, 4.8), .75, sin_contacto=True); humo(te + .02, xe, 4, 6, 24, 1.9); humo(te + .75, xe + 2, 0, 9, 26, 2.2); cap("escombros", t=te, pos=(xe, 0, 0), n=20, vel=15, tam=1.7, color=COL[0], fin=12.5)
    xl = X[2] + 13; pose(B, 4.78, "tumbado", xl - 4, 1.0, 180); pose(B, 5.15, "tumbado", xl, 1.0, 180); humo(4.78, xl - 4, 0, 5, 20, 1.5); d.sa.append([4.78, .4, .5]); cap("suelo_roto", paleta=d.P[A], t=4.78, pos=(xl - 2, 0, 0), radio=7, fin=9)
    # 3 · el claro llega de un salto; el oscuro golpea el suelo y lo recibe a puñetazos
    pose(A, 4.5, "rodilla", x - 2.4, 1.9, 0); pose(A, 4.95, "carrera", X[1], 14, 0, incl=30); pose(A, 5.45, "flotar", xl - 9, 12.5, 0, bi=(150, 10), bd=(150, 10)); est(A, 4.6, 5.9, 7); pose(B, 5.45, "rodilla", xl + .4, 1.9, 180)
    pose(A, 5.80, "rodilla", xl - 5.2, 1.9, 0); d.suelo(5.80, A, xl - 5.0, .8); pose(B, 5.80, "bloqueo", xl + 1.4, 2.5, 180); pose(A, 6.05, "carrera", xl - 3.2, 2.45, 0); pose(B, 6.05, "guardia", xl + 1.2, 2.6, 180)
    d.ataca(6.24, A, "directo", .6, empuje=.5); d.ataca(6.52, A, "directo_i", .45, empuje=.4); d.ataca(6.82, B, "croche", .48, empuje=.5); d.ataca(7.10, B, "cuerpo", .45, empuje=.4); d.ataca(7.38, A, "directo", .42, bloquea=True); d.ataca(7.66, B, "directo_i", .45, empuje=.4); xu = d.ataca(8.02, B, "gancho", 1.2, empuje=.6, sigue=False, marco=True)
    # 4 · vuela hasta la montaña y se clava en la ladera
    Yb = 66; Mx, Mz = xu + 7, 19.0; Q = Mx + 11; My = Yb + ladera(Mx - Q, Mz); pose(A, 8.20, "lanzado", xu - 2, 7.5, 0); pose(A, 8.42, "lanzado", xu - 5, 14, -40, y=12); pose(A, 8.86, "lanzado", Mx, Mz, -90, y=My - .9, incl=-20, bi=(96, 74), bd=(96, 74)); est(A, 8.06, 8.95, 8); pose(B, 8.40, "guardia", xu + 1.4, 2.6, 180)
    d.capa(B, "destello", t=8.86, pos=(Mx, My - 1.5, Mz), fuerza=1.2, dura=.6, sin_contacto=True); d.capa(B, "chispas", t=8.86, pos=(Mx, My - 1.5, Mz), n=240, vel=26, vida=1.0); d.capa(B, "onda", t=8.86, pos=(Mx, My - 1.6, Mz), radio=13, dura=.7, vertical="frente"); d.sa.append([8.86, 1.0, .7]); d.pa.append([8.87, .13]); [cap("humo", t=8.88 + .05 * i, pos=(Mx + dx, My - 3, Mz + dz), radio=7, n=20, dura=2.0, color=hu, denso=1.6) for i, (dx, dz) in enumerate(((0, 0), (-5, 3), (5, -3)))]
    g = random.Random(9)
    for i in range(26): a = g.uniform(0, math.tau); r = g.uniform(1, 7); e = g.uniform(.8, 3.0); S.append(["roca", (Mx + math.cos(a) * r, My - 1.4, Mz + math.sin(a) * r), (e * 1.2, e, e), (g.uniform(0, 360), g.uniform(0, 360), 0), 5 + i % 2, 8.86, (math.cos(a) * g.uniform(2, 13), -g.uniform(7, 24), g.uniform(0, 12)), (g.gauss(0, 1), g.gauss(0, 1), 1), g.uniform(60, 260), 1])
    pose(A, 9.35, "lanzado", Mx, Mz - .3, -90, y=My - .9, incl=-14, bi=(80, 66), bd=(80, 66), cab=(30, 0)); pose(A, 9.72, "rodilla", Mx, Mz - .2, -90, y=My - 1.6, incl=40); pose(A, 9.92, "rodilla", Mx, Mz - .4, -90, y=My - 1.4, incl=52)
    # sale disparado y se encuentran en el aire
    xc = xu + 15; pose(B, 9.75, "rodilla", xu + .6, 1.9, 180); pose(B, 10.05, "carrera", xc + 5, 10, 180, incl=20); pose(A, 10.12, "carrera", (Mx + xc) / 2, 19, -60, y=My * .5, incl=60); pose(A, 10.36, "carrera", xc - 3.6, 17.0, 0, y=2, incl=40); pose(B, 10.36, "flotar", xc + 1.6, 16.4, 180); est(A, 9.94, 10.5, 8); est(B, 9.78, 10.4, 6); d.golpe(9.94, A, (Mx, Mz, My - 2), .6, sin_contacto=True)
    d.ataca(10.52, A, "directo", .8, empuje=1.0, marco=True); d.ataca(10.84, A, "patada", .48, empuje=.9); d.ataca(11.16, B, "croche", .48, empuje=.9); d.ataca(11.44, B, "directo_i", .42, empuje=.8); d.ataca(11.72, A, "rodillazo", .48, empuje=.8); d.ataca(12.02, B, "directo", .7, empuje=1.0); d.ataca(12.32, A, "croche", .7, empuje=.8); u = d.ultima(B, 12.7)["pos"]
    # martillazo: baja la torre entera planta por planta
    pose(A, 12.62, "flotar", u[0] - 1.6, u[2] + 2.6, 0, bi=(150, 10), bd=(150, 10)); xm = d.ataca(12.92, A, "martillo", 1.2, empuje=.4, reaccion="lanzado", sigue=False, marco=True); xt = u[0] + 5; tz = 13.2
    pose(B, 13.04, "lanzado", xt - .4, tz, 180, incl=-86); pose(B, 13.62, "tumbado", xt, 1.6, 180); pose(B, 14.7, "tumbado", xt + .2, 1.6, 180); est(B, 12.94, 13.6, 7)
    for k in range(4):
        z = .4 + 3 * (3 - k + .5); t = 13.06 + .13 * k
        for i in (-1, 1):
            for j in (-1, 1): S.append(["caja", (xt + i * 2.2, j * 2.0, z), (4.3, 3.9, 2.9), (0, 0, 0), k % 3, t, (g.uniform(7, 19), g.uniform(3, 13) if j > 0 else g.uniform(1, 6), g.uniform(3, 10)), (j * .6, i, .2), g.uniform(60, 170), 0])
        S.append(["caja", (xt, -4.0, z), (6.0, .14, 1.0), (0, 0, 0), 4, t, (0, 0, 0), (0, 0, 1), 0, -1]); humo(t, xt + 2, z - 1, 6, 11, 1.2); d.sa.append([t, .45, .3])
    d.golpe(13.62, A, (xt, 1.2), 1.1, True, sin_contacto=True); humo(13.64, xt + 3, 0, 9, 22, 1.4); cap("onda", paleta=d.P[A], t=13.62, pos=(xt, 0, .15), radio=24, dura=.9); cap("suelo_roto", paleta=d.P[A], t=13.62, pos=(xt, 0, 0), radio=12, fin=19); cap("escombros", t=13.62, pos=(xt, 0, 0), n=34, vel=17, tam=1.7, color=COL[1], fin=21)
    # 5 · se levantan, los cascotes flotan y se lanzan el uno contra el otro
    pose(A, 13.3, "flotar", xt - 9, 9, 0); pose(A, 13.8, "rodilla", xt - 13, 1.9, 0); pose(A, 14.5, "guardia", xt - 13, 2.6, 0); pose(B, 15.0, "rodilla", xt + 1.2, 1.9, 180); pose(B, 15.35, "cargar", xt + 1.4, 2.5, 180); pose(A, 15.0, "cargar", xt - 13, 2.5, 0); pose(A, 16.3, "gritar", xt - 13, 2.75, 0); pose(B, 16.3, "gritar", xt + 1.4, 2.75, 180); c = xt - 5.8
    for q, xx in ((A, xt - 13), (B, xt + 1.4)): cap("aura", paleta=d.P[q], t=[15.0, 17.0], pos=(0, 0, 0), sigue=q, escala=1.0, alfa=.5); cap("absorber", paleta=d.P[q], t=[14.9, 16.3], pos=(xx, 0, 3), n=260); cap("onda", paleta=d.P[q], t=16.3, pos=(xx, 0, .15), radio=11, dura=.7); cap("destello", paleta=d.P[q], t=16.3, pos=(xx, -1, 3.2), fuerza=.45, dura=.5, sin_contacto=True); cap("rayos", paleta=d.P[q], t=[16.3, 17.0], pos=(0, 0, 3), n=5, largo=4, sigue=q)
    cap("levitar", t=[14.8, 17.1], pos=(c, 0, 0), n=30, radio=13); d.sa.append([16.3, .5, .8])
    F = 17.24; con = ATAQUES["directo"][1]
    for q, s, gi in ((A, 1, 0), (B, -1, 180)):
        pose(q, 16.86, "rodilla", c - s * 7.0, 2.0, gi); alinea(q, F - .1, ATAQUES["directo"][0], "abd", (c - s * 4.2, 0, 3.4), gi); alinea(q, F, con, "abd", (c - s * .3, 0, 3.7), gi); alinea(q, F + .55, con, "abd", (c - s * .28, 0, 3.65), gi, incl=29); est(q, 16.88, F + .04, 7); cap("rastro", paleta=d.P[q], t=[F - .1, F + .06], de=[q, "abd"], ancho=.8)
        pose(q, F + 1.0, "encaja_cuerpo", c - s * 3.4, 2.42, gi); pose(q, F + 1.7, "rodilla", c - s * 3.8, 1.9, gi); pose(q, F + 3.2, "rodilla", c - s * 3.8, 1.9, gi); pose(q, F + 4.0, "quieto", c - s * 3.6, 3.0, gi); pose(q, 23.2, "quieto", c - s * 3.5, 3.0, gi, cab=(-14, s * 22))
    d.golpe(F, A, (c, 3.7), 1.5, True); cap("columna", paleta=d.P[A], t=[F, F + 1.0], pos=(c, .5, 0), radio=1.5, alto=70); cap("burbuja", paleta=PALETAS["hielo"], t=[F + .02, F + 1.1], pos=(c, 0, 0), radio=[[F + .02, .3], [F + .35, 9], [F + 1.1, 30]]); [cap("onda", paleta=d.P[q], t=F + .03 + .12 * i, pos=(c, 0, .15), radio=34 + 14 * i, dura=1.2) for i, q in enumerate((A, B))]; cap("suelo_roto", paleta=d.P[A], t=F, pos=(c, 0, 0), radio=17, fin=22.4); humo(F + .1, c, 0, 11, 30, 1.3); d.sa.append([F + .5, .8, 2.2])
    # la onda alcanza los edificios de alrededor, unos antes que otros
    for i, (dx, y, an, pi) in enumerate(((-19, 13, 8, 5), (-7, 16, 7, 6), (17, 14, 8, 5), (27, 12, 7, 4))): t = F + .22 + math.hypot(dx, y) / 62; S += edificio(c + dx, y, an, 6, pi, t0=t, lado=1 if dx > 0 else -1, nivel=1, sem=40 + i, fuerza=.9); humo(t + .1, c + dx, 1, 8, 20, 2.4, y)
    # 6 · la grieta sube y la montaña se abre
    mi = lambda s: [["monte_d" if s > 0 else "monte_i", (Q, Yb, -.3), (48, 84, 62), (0, 0, 0), 5]]
    for s in (-1, 1):
        t1 = F + 1.35; K = [[0, (0, 0, 0), (0, 0, 0)], [t1, (0, 0, 0), (0, 0, 0)]] + [[t1 + .28 * i, gira_en((Q + s * 7, Yb, 0), s * a), (0, s * a, 0)] for i, a in ((1, .8), (2, 2.6), (4, 7.5), (6, 13), (8, 17), (9, 17.6))]; cap("solidos", t=[0, 99], piezas=mi(s), colores=COL, claves=K)
    for i in range(6): z = 4 + 9 * i; d.capa(B, "destello", t=F + 1.0 + .06 * i, pos=(Q, Yb + ladera(0, min(z, 50)) - 1.5, z), fuerza=.35, dura=.45, sin_contacto=True); cap("humo", t=F + 1.35 + .1 * i, pos=(Q, Yb + ladera(0, min(z, 50)) - 3, z), radio=9, n=13, dura=2.0, color=hu, denso=1.4)
    cap("columna", paleta=d.P[B], t=[F + 1.05, F + 1.9], pos=(Q, Yb - 6, 0), radio=1.3, alto=74); d.sa.append([F + 1.35, .7, 2.0])
    for i in range(16): e = g.uniform(2, 5); s = g.choice((-1, 1)); S.append(["roca", (Q + s * g.uniform(1, 7), Yb - 26, g.uniform(16, 40)), (e * 1.2, e, e), (g.uniform(0, 360), g.uniform(0, 360), 0), 5 + i % 2, F + 1.4 + .09 * i, (s * g.uniform(1, 9), -g.uniform(3, 12), g.uniform(0, 5)), (1, g.gauss(0, 1), 0), g.uniform(40, 150), 1])
    cap("fondo", clase="luna", t=[F + 1.2, F + 4.2])
    # ciudad: avenida, aceras y casas que no se tocan
    for i in range(34): S.append(["caja", (I - 34 + 5 * i, -5.6, .02), (2.4, .24, .03), (0, 0, 0), 7])
    S += [["caja", (I + 60, 7.2, .12), (220, .5, .24), (0, 0, 0), 2], ["caja", (I + 60, -9.0, .12), (220, .5, .24), (0, 0, 0), 2]]; g2 = random.Random(3)
    for f, y0 in enumerate((15, 26, 36)):
        for i in range(16):
            xx = I - 40 + 10.5 * i + g2.uniform(-1.5, 1.5) + 4 * f; an = g2.uniform(6, 9)
            if f == 0 and any(abs(xx - (c + dx)) < (an + w) / 2 + 1.0 for dx, _, w, _ in ((-19, 0, 8, 0), (-7, 0, 7, 0), (17, 0, 8, 0), (27, 0, 7, 0))): continue
            if abs(xx - Q) < (11, 26, 44)[f]: continue  # la montaña y su grieta quedan a la vista
            S += edificio(xx, y0 + g2.uniform(-1, 1), an, g2.uniform(5, 7), g2.randrange(2, 6 if f else 5), sem=100 + i + 40 * f)
    cap("solidos", t=[0, 99], piezas=S, colores=COL); cap("polvo", t=[0, 23.2], n=120); cap("niebla", t=[-2, 24], n=26, zona=[70, 12], alto=1.4, densidad=.42, pos=[c - 30, 20, 0], color=hu)
    P = lambda a, b, dx, y, *q, **w: d.plano(a, b, dx, y * 1.2, *q, **w); k = lambda t, p_, o, f=45, m="": [t, p_, o, f, m]
    C = [k(0, (I - 10.5, -13.5, 1.8), (I + 1.5, 3, 5.4), 50, "corte"), k(.98, (I - 7.0, -11.5, 1.9), (I - .6, 0, 3.4), 48)] + P(.99, 1.68, 1.6, -8.6, 2.4, 3.0, 42) + P(1.69, 2.56, -2.4, -8.2, 1.7, 3.1, 44, dx1=-.8) + P(2.57, 3.26, 2.8, -8.4, 3.0, 3.0, 42) + [k(3.27, (x - 4.6, -7.6, 1.9), (x - .6, 0, 3.4), 46, "corte"), k(3.44, (x - 3.6, -8.4, 2.0), (x + 1.4, 0, 3.8), 48)]
    C += [k(3.45, (x + 7, -21, 5.0), (x + 6, 0, 5.2), 50, "corte"), k(3.98, (X[1] - 3, -22, 5.6), (X[1] - 4, 0, 5.2), 50), k(4.40, (X[2] - 1, -22, 5.6), (X[2] - 1, 0, 5.0), 50), k(4.95, (xl - 4, -19, 4.6), (xl - 5, 0, 4.4), 48), k(4.96, (xl + 7.5, -7.5, 1.7), (xl - 6, 1, 6.6), 52, "corte"), k(5.70, (xl + 6.6, -8.4, 1.9), (xl - 4, 0, 4.4), 50)] + P(5.71, 6.44, -4.6, -9.4, 2.2, 3.0, 46, dx1=-2.4) + P(6.45, 7.26, 2.2, -8.4, 2.6, 3.1, 42) + P(7.27, 7.92, -2.0, -8.0, 1.6, 3.2, 44) + P(7.93, 8.16, .6, -8.6, 1.1, 4.4, 50, alto1=6)
    C += [k(8.17, (xu + 9, -15, 5.5), (xu - 7, 16, 12), 52, "corte"), k(8.66, (xu + 6, -10, 7), (Mx + 2, My - 8, 16), 50), k(8.67, (Mx - 13, My - 25, Mz + 3), (Mx, My, Mz), 48, "corte"), k(9.40, (Mx - 11, My - 22, Mz + 2), (Mx, My, Mz - .4), 46), k(9.41, (Mx - 4.4, My - 9.6, Mz - 1.8), (Mx, My - 1, Mz), 46, "corte"), k(9.96, (Mx - 3.6, My - 9.0, Mz - 1.6), (Mx, My - 1.4, Mz), 44), k(9.97, (xc + 1, -19, 12), (xc - 2, 6, 15.4), 52, "corte"), k(10.40, (xc, -13.5, 15.4), (xc - .8, 0, 16.4), 48)]
    C += P(10.41, 11.06, 2.2, -9.4, 17.6, 16.6, 44) + P(11.07, 11.86, -3.0, -9.0, 14.6, 16.6, 46, dx1=-1.4) + P(11.87, 12.54, 2.6, -9.0, 17.0, 16.6, 44) + [k(12.55, (u[0] + 5.5, -12.0, u[2] - 2.6), (u[0] + 1, 0, u[2] + 1.0), 48, "corte"), k(12.98, (u[0] + 5.0, -12.5, u[2] - 2.2), (u[0] + 2, 0, u[2] - .4), 48), k(12.99, (xt - 13, -21, 8.4), (xt, 0, 8.0), 50, "corte"), k(13.60, (xt - 11, -20, 5.4), (xt, 0, 4.2), 50), k(14.30, (xt - 11, -21, 5.0), (xt - 1, 0, 3.6), 50)]
    C += [k(14.31, (xt + 5.4, -6.4, 1.5), (xt - .6, 0, 2.6), 46, "corte"), k(15.30, (xt + 5.0, -6.8, 1.8), (xt + .6, 0, 3.0), 44), k(15.31, (xt - 17.4, -6.6, 1.8), (xt - 12, 0, 3.2), 44, "corte"), k(16.05, (xt - 16.6, -7.0, 1.9), (xt - 12, 0, 3.2), 44), k(16.06, (c, -22, 3.0), (c, 0, 5.0), 48, "corte"), k(16.84, (c, -19.5, 2.6), (c, 0, 4.4), 46), k(16.85, (c + .6, -8.6, 2.6), (c, 0, 3.4), 46, "corte"), k(F + .10, (c + .3, -8.0, 3.2), (c, 0, 3.6), 44)]
    C += [k(F + .11, (c - 3, -33, 9), (c, 4, 10), 54, "corte"), k(F + 1.0, (c - 2, -38, 11), (c, 8, 14), 54), k(F + 1.01, (c - 5, -10, 3.0), (Q, Yb, 25), 56, "corte"), k(F + 3.4, (c - 2, -17, 4.0), (Q, Yb, 25), 54), k(F + 3.41, (c - 1.2, -13.5, 1.6), (c, 4, 5.6), 50, "corte"), k(23.2, (c, -20.0, 2.2), (c, 8, 9.0), 50)]
    print("CENTRO", round(c, 1), "monte", round(Q, 1), "torre", round(xt, 1))
    return dict(duracion=23.2, estilo="anime", lugar=d.lu, actores=[dict(id=q, arma=False, aspecto=LUCHADORES[q]["aspecto"], poses=sorted(d.po[q], key=lambda k: k[0])) for q in d.id], capas=d.c, camara=C, sacudidas=sorted(d.sa), pausas=sorted(d.pa))
