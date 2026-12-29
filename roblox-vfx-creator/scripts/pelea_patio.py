"""Pelea de entrenamiento con dos muñecos lisos en un patio de pilares al amanecer. Coreografía propia, 12 s:
tanteo, puñetazo que revienta un pilar, cascote partido de un golpe, agarre con giro, rebote en un muro, combate aéreo y choque final."""
import math, random

COL = [(.42, .43, .54), (.56, .56, .66), (.22, .23, .32), (.80, .46, .40)]


def pilar(x, y, al=13, r=1.5, t0=None, z=4.4, lado=1, sem=0):
    """Pilar de tambores. Con t0, revienta a la altura z hacia el lado indicado."""
    g = random.Random(sem); h = 1.3; P = [["caja", (x, y, .3), (3.0 * r, 3.0 * r, .6), (0, 0, 0), 2]]; n = int((al - .6) / h)
    for i in range(n):
        c = .6 + h * (i + .5); p = ["tambor", (x, y, c), (2 * r, 2 * r, h * .98), (0, 0, 0), i % 2]; d = c - z
        if t0 is None or d < -2.4: P.append(p)
        elif d < 2.0: P.append(p + [t0, (0, 0, 0), (0, 0, 1), 0, -1])
        else: P.append(p + [t0 + .03, (lado * (1.5 + .35 * d), g.uniform(-1, 1), g.uniform(-1, 1)), (g.uniform(-.3, .3), 1, 0), lado * (.5 + .05 * d), 0])
    P.append(["caja", (x, y, .6 + h * n + .3), (2.9 * r, 2.9 * r, .6), (0, 0, 0), 3] + ([] if t0 is None else [t0 + .03, (lado * 5, 0, 1), (0, 1, 0), lado * 1.2, 0]))
    if t0 is not None:
        for i in range(30): e = g.uniform(.3, 1.2); P.append(["roca", (x + g.uniform(-r, r) * .7, y + g.uniform(-r, r) * .7, z + g.uniform(-2.2, 1.8)), (e * 1.2, e, e), (g.uniform(0, 360), g.uniform(0, 360), 0), i % 3, t0, (lado * g.uniform(2, 20), g.uniform(-8, 8), g.uniform(-2, 12)), (g.gauss(0, 1), g.gauss(0, 1), 1), g.uniform(3, 11), 1])
    return P


def pelea_patio(p, final):
    from recetas import _Pelea, ART, ATAQUES, PALETAS, LUCHADORES, punto
    A, B = "claro", "oscuro"; d = _Pelea(A, B, "patio"); hu = d.lu["humo"]; cap = lambda tipo, **k: d.c.append(dict(tipo=tipo, **k)); lis = lambda q: {k: (list(v) if isinstance(v, (tuple, list)) else v) for k, v in q.items()}
    def pose(q, t, n, x, z, g, y=0, **k): P = lis({**(n if isinstance(n, dict) else ART[n]), **k}); P.update(pos=(x, y, z), giro=g); d._corta(q, t); d._pon(q, t, P); return P
    def alinea(q, t, n, m, o, g, **k): P = lis({**(n if isinstance(n, dict) else ART[n]), **k}); P.update(pos=(0, 0, 0), giro=g); f = punto(P, m); return pose(q, t, P, o[0] - f[0], o[2] - f[2], g, o[1] - f[1])
    humo = lambda t, x, z, r, n=22, du=1.5: cap("humo", t=t, pos=(x, 0, z), radio=r, n=n, dura=du, color=hu, denso=1.8); S = []
    # tanteo: se miden dando pasos; el oscuro entra primero y falla
    for q, s, g in ((A, -1, 0), (B, 1, 180)): pose(q, 0, "guardia", s * 4.6, 2.66, g); pose(q, .4, "guardia", s * 3.7, 2.52, g, incl=13); pose(q, .75, "guardia", s * 3.9, 2.70, g)
    d.ataca(1.15, B, "directo", .35, bloquea=True); d.ataca(1.56, A, "cuerpo", .55, empuje=.6); x = d.ataca(1.90, A, "directo", 1.05, empuje=.8, sigue=False, marco=True, reaccion="lanzado")
    # vuela y revienta el pilar de la derecha
    X1 = x + 9.5; pose(B, 2.02, "lanzado", x + 3.0, 4.6, 180); pose(B, 2.24, "lanzado", X1 - .6, 4.4, 180, incl=-82); pose(B, 2.55, "tumbado", X1 + 4.6, 1.0, 180); pose(B, 2.95, "tumbado", X1 + 5.4, 1.0, 180); pose(A, 2.12, "guardia", x - 2.2, 2.6, 0); S += pilar(X1, 0, t0=2.24, lado=1, sem=1)
    cap("estela", paleta=d.P[A], t=[1.90, 2.3], sigue=B, n=5); d.golpe(2.24, A, (X1, 4.4), .8, sin_contacto=True); humo(2.25, X1, 3.4, 6, 32, 1.8); humo(2.55, X1 + 4.6, 0, 4)
    # el oscuro se levanta y patea un cascote; el claro lo parte con el puño
    pose(B, 3.30, "rodilla", X1 + 5.0, 1.9, 180); pose(B, 3.62, ATAQUES["patada"][0], X1 + 4.2, 2.9, 180); pose(B, 3.76, ATAQUES["patada"][1], X1 + 3.7, 2.95, 180); pose(B, 4.0, "guardia", X1 + 3.4, 2.66, 180)
    xa = d.ultima(A, 3.3)["pos"][0]; pose(A, 3.4, "guardia", xa, 2.62, 0); con = ATAQUES["directo"][1]; F = (xa + 2.6, -.4, 4.0); pose(A, 3.98, ATAQUES["directo"][0], xa - .5, 2.62, 0); alinea(A, 4.10, con, "abd", F, 0); pose(A, 4.42, "guardia", xa + .2, 2.6, 0)
    v = (F[0] + 1.2 - (X1 + 2.2)) / .34; S.append(["roca", (X1 + 2.2, -.4, 3.2), (2.5, 2.3, 2.2), (20, 40, 0), 1, 3.76, (v, 0, 7.4), (0, 1, 0), -6, 0]); cap("solidos", t=[0, 4.10], piezas=[S.pop()], colores=COL)
    d.golpe(3.76, B, (X1 + 2.4, 3.2), .45, sin_contacto=True); d.golpe(4.10, A, (F[0] + .5, F[2]), .8, sin_contacto=True); cap("rastro", paleta=d.P[A], t=[3.99, 4.16], de=[A, "abd"], ancho=.7); cap("escombros", t=4.10, pos=(F[0] + .8, 0, 0), n=30, vel=13, tam=1.2, color=COL[1], fin=9.4); humo(4.1, F[0] + .6, 3, 3, 14, .9)
    # llega detrás del polvo, le caza la muñeca, gira con él y lo suelta contra el muro
    xb = F[0] + 3.0; pose(B, 4.34, "carrera", xb + 4, 2.45, 180); cap("estela", paleta=d.P[B], t=[4.1, 4.6], sigue=B, n=5); ag = dict(ART["palma"], tor=20, bd=(84, 20), cod=(60, 4)); C0 = (xb - 1.9, 3.6); R = 2.0
    alinea(A, 4.62, dict(con, bd=(84, 40)), "abd", (C0[0], 0, C0[1]), 0); alinea(B, 4.62, ag, "abd", (C0[0], 0, C0[1] + .1), 180); d.golpe(4.62, B, (C0[0], C0[1]), .35, sin_contacto=True)
    for i in range(1, 6):  # vuelta y media: el agarrado se despega del suelo
        t = 4.62 + .13 * i; an = 180 + 108 * i; r = math.radians(an); xo, yo = C0[0] + 1.9, 0; pose(B, t, dict(ag, bi=(80, -10), incl=-10 - 2 * i), xo, 2.5, an); k = 1.9 + .55 * i; pose(A, t, dict(ART["lanzado"], incl=-60 - 5 * i, bi=(150, 10), bd=(165, 10)), xo + math.cos(r) * k, 3.4 + .35 * i, an + 180, math.sin(r) * k)
    cap("tajo", paleta=d.P[B], t=5.0, pos=(xo, 0, 3.4), radio=4.0, angulo=6, dura=.5); Xm = xo - 15; pose(B, 5.55, "guardia", xo, 2.6, 540); pose(A, 5.42, dict(ART["lanzado"], incl=-80), xo - 6, 6.4, 360, .0)
    # cae de pie en el muro inclinado, lo agrieta y sale disparado de vuelta
    en = dict(ART["rodilla"], incl=72, pi=(80, 8), pd=(60, 8), rod=(110, 100), cab=(-50, 0)); pose(A, 5.72, en, Xm + 1.9, 6.6, 360); pose(A, 5.98, en, Xm + 1.5, 6.4, 360, incl=80); S += [["caja", (Xm - 1.2, 0, 6), (1.6, 13, 12), (0, 0, 0), 0], ["caja", (Xm - 1.2, 0, 12.3), (2.2, 13.6, .7), (0, 0, 0), 3], ["caja", (Xm - 1.2, 0, .4), (2.6, 14, .8), (0, 0, 0), 2]]
    d.golpe(5.72, A, (Xm, 6.0), .6, sin_contacto=True); cap("onda", paleta=d.P[A], t=5.72, pos=(Xm - .2, 0, 6), radio=6, dura=.5, vertical=True); humo(5.74, Xm + .5, 5, 4, 18, 1.1); humo(6.02, Xm + .5, 5, 4, 14, .9); cap("escombros", t=5.74, pos=(Xm + 1.0, 0, 0), n=26, vel=9, color=COL[0], fin=9.4); cap("estela", paleta=d.P[A], t=[6.0, 6.36], sigue=A, n=6)
    pose(B, 6.2, "guardia", xo, 2.6, 540); pose(A, 6.16, dict(ART["carrera"], incl=70), xo - 8, 5.6, 360)
    for q in (A, B): L = d.po[q]; [k[1].update(giro=k[1]["giro"] - (360 if q == A else 360)) for k in L if k[0] > 5.56]; L.sort(key=lambda k: k[0])
    for q, g in ((A, 0), (B, 180)):  # deshace las vueltas sin que se vea: cambia de cuenta justo en un corte de cámara
        k = max((k for k in d.po[q] if k[0] <= 5.56), key=lambda k: k[0]); n = min((k for k in d.po[q] if k[0] > 5.56), key=lambda k: k[0]); n[1]["corte"] = 1; m = lis(k[1]); d.po[q].append([n[0] - .002, {**lis(n[1]), "giro": n[1]["giro"] + 360}]); d.po[q][-1][1].pop("corte")
    d.ataca(6.40, A, "patada", .9, empuje=1.4, marco=True); d.ataca(6.86, B, "croche", .6, empuje=.7); d.ataca(7.18, A, "directo_i", .5, empuje=.6); xg = d.ataca(7.54, A, "gancho", 1.0, empuje=.6, sigue=False)
    # arriba: persecución y martillo al suelo
    pose(B, 7.86, "lanzado", xg + 1.6, 10.6, 180); pose(B, 8.10, "lanzado", xg + 2.2, 11.4, 180, incl=-84); pose(A, 7.72, "rodilla", xg - 1.8, 2.0, 0); pose(A, 8.02, "flotar", xg + .3, 13.4, 0, bi=(150, 10), bd=(150, 10)); cap("estela", paleta=d.P[A], t=[7.74, 8.2], sigue=A, n=6); d.ataca(8.30, A, "martillo", .95, empuje=.4, reaccion="lanzado", sigue=False); xs = xg + 5.0; pose(B, 8.47, "tumbado", xs, 1.0, 180); pose(B, 8.9, "tumbado", xs + .2, 1.0, 180); d.suelo(8.47, A, xs, 1.1); pose(A, 8.72, "flotar", xg - 1.5, 8.0, 0); pose(A, 9.0, "rodilla", xg - 4.0, 1.9, 0)
    # último choque, puño contra puño; cuando baja el polvo se dan la mano
    c = (xs + xg - 4) / 2; pose(B, 9.3, "rodilla", c + 5.6, 1.9, 180); pose(B, 9.62, "cargar", c + 5.8, 2.5, 180); pose(A, 9.62, "cargar", c - 5.8, 2.5, 0); [cap("absorber", paleta=d.P[q], t=[9.2, 9.8], pos=(c + s * 5.8, 0, 3), n=180) for q, s in ((A, -1), (B, 1))]
    for q, s, g in ((A, 1, 0), (B, -1, 180)): alinea(q, 9.96, ATAQUES["directo"][0], "abd", (c - s * 4.4, 0, 3.4), g); alinea(q, 10.06, con, "abd", (c - s * .3, 0, 3.7), g); alinea(q, 10.5, con, "abd", (c - s * .28, 0, 3.65), g, incl=29); cap("estela", paleta=d.P[q], t=[9.82, 10.1], sigue=q, n=6); cap("rastro", paleta=d.P[q], t=[9.96, 10.12], de=[q, "abd"], ancho=.7); pose(q, 10.95, "quieto", c - s * 1.9, 3.0, g); ma = dict(ART["quieto"], tor=20, bd=(64, 20), cod=(14, 24)); alinea(q, 11.45, ma, "abd", (c - s * .22, 0, 3.0), g); alinea(q, 11.7, ma, "abd", (c - s * .22, 0, 2.85), g); alinea(q, 12.6, ma, "abd", (c - s * .22, 0, 2.95), g)
    d.golpe(10.06, A, (c, 3.7), 1.4, True); cap("burbuja", paleta=PALETAS["hielo"], t=[10.07, 10.62], pos=(c, 0, 3.4), radio=[[10.07, .3], [10.30, 5.5], [10.62, 15]]); cap("onda", paleta=d.P[B], t=10.08, pos=(c, 0, .15), radio=26, dura=.9); humo(10.12, c, 0, 10, 40, 1.9); cap("suelo_roto", paleta=d.P[A], t=10.06, pos=(c, 0, 0), radio=9, fin=12.4)
    # patio
    for i in range(13): S.append(["caja", (-30 + 6 * i, 4, .02), (.10, 44, .03), (0, 0, 0), 2])
    for i in range(7): S.append(["caja", (6, -14 + 6 * i, .02), (84, .10, .03), (0, 0, 0), 2])
    for i, (x_, y_) in enumerate(((-24, 15), (-12, 17), (0, 18), (12, 17), (24, 15), (36, 13), (-34, 12), (46, 12))): S += pilar(x_, y_, 15 - i % 3 * 2.4, 1.6, sem=i + 5)
    S += [["caja", (6, 23, 1.2), (96, 2.4, 2.4), (0, 0, 0), 0], ["caja", (6, 23, 2.7), (97, 3.0, .6), (0, 0, 0), 3]]; cap("solidos", t=[0, 99], piezas=S, colores=COL)
    P = d.plano; C = [[0, (-6.5, -11.5, 1.9), (-.6, 0, 3.0), 40, "corte"], [.95, (-3.6, -9.8, 2.1), (0, 0, 3.0), 40, ""]] + P(.96, 1.72, 2.0, -8.6, 2.6, 3.0, 42) + P(1.73, 1.98, -1.8, -7.4, 2.2, 3.4, 44)
    C += [[1.99, (x + 3, -17, 3.2), (x + 5.5, 0, 4.0), 44, "corte"], [2.6, (X1 - 1, -18, 3.4), (X1 + 1.5, 0, 4.2), 44, ""], [3.2, (X1 + 1, -15, 2.6), (X1 + 3.4, 0, 3.2), 42, ""], [3.21, (X1 + 8.6, -5.6, 2.6), (X1, 0, 3.0), 46, "corte"], [3.84, (X1 + 7.6, -6.0, 2.6), (X1 - 1, 0, 3.2), 46, ""], [3.85, (F[0] - 4.6, -8.0, 2.6), (F[0], 0, 3.6), 44, "corte"], [4.30, (F[0] - 2.6, -8.6, 2.6), (F[0] + .6, 0, 3.4), 44, ""], [4.60, (C0[0] - .6, -9.4, 2.8), (C0[0] + .6, 0, 3.4), 44, ""], [5.30, (xo - .6, -12.6, 5.6), (xo, 0, 3.8), 48, ""], [5.56, (xo - 3, -13.6, 5.6), (xo - 3, 0, 4.4), 48, ""]]
    C += [[5.57, (Xm + 7.6, -8.4, 3.4), (Xm + 1.4, 0, 6.2), 46, "corte"], [6.02, (Xm + 7.0, -7.8, 3.6), (Xm + 1.6, 0, 6.2), 44, ""], [6.10, (Xm + 9.4, -9.6, 3.4), (Xm + 6, 0, 5.4), 46, ""], [6.44, (xo - 1.4, -9.8, 2.6), (xo - .2, 0, 3.8), 44, ""]] + P(6.56, 7.02, 3.0, -8.4, 2.4, 3.0, 42) + P(7.03, 7.72, -2.2, -8.4, 1.3, 3.4, 45, alto1=4.6)
    C += [[7.73, (xg - 2, -16, 4.0), (xg + .6, 0, 9.0), 48, "corte"], [8.34, (xg + 1.6, -13.5, 11.4), (xg + 1.6, 0, 11.4), 46, ""], [8.40, (xs + 1, -9.5, 17.0), (xs, 0, .6), 48, "corte"], [8.98, (xs + 1.6, -11, 19.0), (xs, 0, .6), 50, ""], [8.99, (c, -17, 1.9), (c, 0, 3.4), 44, "corte"], [9.86, (c, -14.6, 1.8), (c, 0, 3.2), 42, ""], [9.87, (c + .4, -7.0, 3.4), (c, 0, 3.6), 42, "corte"], [10.16, (c + .2, -7.6, 3.4), (c, 0, 3.6), 42, ""], [10.17, (c, -22, 3.4), (c, 0, 4.6), 48, "corte"], [10.95, (c - 1, -20, 3.0), (c, 0, 4.0), 46, ""], [11.4, (c - 2.2, -10.0, 2.7), (c, 0, 3.4), 42, ""], [12.6, (c - 2.6, -9.0, 2.7), (c, 0, 3.5), 40, ""]]
    cap("polvo", t=[0, 12.6], n=80); return dict(duracion=12.6, estilo="anime", lugar=d.lu, actores=[dict(id=q, arma=False, aspecto=LUCHADORES[q]["aspecto"], poses=sorted(d.po[q], key=lambda k: k[0])) for q in d.id], capas=d.c, camara=C, sacudidas=d.sa, pausas=d.pa)
