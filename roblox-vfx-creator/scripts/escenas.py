"""Escenas de efecto y escenario, sin personajes. En el juego el jugador puede estar dentro mientras ocurren (camara = false)."""
import math, random


def brasero(P, fin):
    """Un anillo de pilares de basalto rodea un brasero dormido. Late tres veces, revienta los pilares en espiral, y sus trozos
    quedan flotando hasta que una cúpula de brasas los barre."""
    import recetas as r
    g = random.Random(4); COL = [(.115, .115, .15), (.20, .19, .24), (.42, .17, .07), (.075, .075, .10)]; S = []; ca = []; d = lambda tipo, **k: ca.append(dict(tipo=tipo, **k))
    # brasero: tres gradas, cuenco y cuatro garras
    for z, a, h in ((.20, 9.4, .4), (.58, 7.2, .36), (.92, 5.2, .32)): S.append(["tambor", (0, 0, z), (a, a, h), (0, 0, 0), 1])
    S += [["cil", (0, 0, 1.5), (1.5, 1.5, .9), (0, 0, 0), 3], ["tambor", (0, 0, 2.15), (3.5, 3.5, .5), (0, 0, 0), 2]]
    for i in range(4): a = math.radians(45 + 90 * i); S.append(["aguja", (math.cos(a) * 1.9, math.sin(a) * 1.9, 2.9), (.5, .5, 2.0), (0, 0, 0), 2])
    # ocho pilares; caen de uno en uno siguiendo la espiral
    n = 8; T0 = 4.2
    for i in range(n):
        a = math.radians(200 + 360 / n * i); x, y = math.cos(a) * 13, math.sin(a) * 11 + 1.5; t = T0 + .17 * i; alto = 9.5 + 2.4 * math.sin(i * 2.1); k = 5
        S.append(["caja", (x, y, .35), (3.4, 3.4, .7), (0, 0, math.degrees(a)), 1])
        for j in range(k):
            h = alto / k; z = .7 + h * (j + .5); f = .35 + .65 * j / k; S.append(["tambor", (x, y, z), (2.3 - .10 * j, 2.3 - .10 * j, h * .985), (0, 0, 17 * j), 0 if j % 2 else 3, t + .035 * j, (math.cos(a) * g.uniform(5, 9) * f, math.sin(a) * g.uniform(5, 9) * f, g.uniform(3, 9) * f), (-math.sin(a), math.cos(a), g.uniform(-.3, .3)), g.uniform(60, 190), 0])
        d("destello", t=t, pos=(x * .93, y * .93, 3.6), fuerza=.42, dura=.32, sin_contacto=True); d("chispas", t=t, pos=(x * .93, y * .93, 3.6), n=110, vel=17, vida=.8); d("escombros", t=t, pos=(x, y, 0), n=9, vel=12, tam=1.6, color=COL[1], fin=11.4); d("humo", t=t + .03, pos=(x, y, 0), radio=3.0, n=9, dura=1.5, color=(.30, .27, .34))
    d("solidos", t=[0, 99], piezas=S, colores=COL)
    # latidos: cada uno más fuerte que el anterior
    for t, f in ((1.5, .35), (2.45, .55), (3.3, .8)): d("destello", t=t, pos=(0, 0, 3.6), fuerza=f, dura=.5, sin_contacto=True); d("onda", t=t, pos=(0, 0, .16), radio=6 + 11 * f, dura=.8); d("chispas", t=t, pos=(0, 0, 3.4), n=int(70 + 160 * f), vel=8 + 9 * f, vida=.9)
    d("polvo", t=[0, 11.5], n=110); d("copos", t=[1.2, 10.5], pos=(0, 0, 2.6), n=900, radio=1.5, sube=2.6, viento=.5); d("foco", t=[1.0, 11.4], pos=(0, -1.0, 4.4), fuerza=3.0)
    d("esfera", t=[1.5, 7.3], pos=(0, 0, 4.1), radio=.95); d("cintas", t=[2.4, 7.3], pos=(0, 0, 1.6), radio=3.4, n=3, alto=4.6); d("suelo_roto", t=3.32, pos=(0, 0, 0), radio=13, fin=11.0)
    d("onda", t=T0 - .02, pos=(0, 0, .2), radio=21, dura=1.0); d("destello", t=T0 - .02, pos=(0, 0, 4), fuerza=1.0, dura=.6, sin_contacto=True)
    d("levitar", t=[5.0, 7.5], pos=(0, 0, 0), n=26, radio=10); d("absorber", t=[6.2, 7.25], pos=(0, 0, 4.1), n=320)
    # la cúpula
    F = 7.4; d("destello", t=F, pos=(0, 0, 4), fuerza=1.5, dura=.9, sin_contacto=True); d("columna", t=[F, F + 1.5], pos=(0, 0, 2.2), radio=1.0, alto=46); d("burbuja", t=[F, 10.3], pos=(0, 0, 0), radio=[[F, .4], [F + .5, 8.5], [9.6, 11.5], [10.3, 15]]); d("onda", t=F, pos=(0, 0, .2), radio=30, dura=1.3); d("onda", t=F + .1, pos=(0, 0, 4), radio=14, dura=.8, vertical="frente"); d("chispas", t=F, pos=(0, 0, 4), n=230, vel=25, vida=1.3)
    lug = dict(horizonte=(.26, .10, .20), cenit=(.020, .022, .085), suelo=(.105, .095, .135), roca=(.10, .085, .15), rocas=20, sol=[(-.45, -.55, .62), 1.9, (.70, .76, 1)], focos=.55, estrellas=1.2, oscurece=False, humo=(.30, .27, .34), nubes=.55, cantos=240, matas=0)
    cam = [[0, (-19.5, -16.4, 2.4), (0, 0, 4.2), 42, "corte"], [2.4, (-14.5, -12.2, 2.2), (0, 0, 4.0), 42, ""], [2.41, (2.6, -7.2, 1.5), (0, 0, 3.7), 46, "corte"], [4.1, (1.6, -9.0, 1.9), (0, 0, 3.9), 46, ""],
           [4.11, (-1, -25, 9.5), (0, 0, 4), 48, "corte"], [5.9, (9, -24, 7.5), (0, 0, 4), 48, ""], [5.91, (4.6, -6.6, 1.5), (0, 0, 4.4), 54, "corte"], [7.3, (3.4, -7.6, 1.8), (0, 0, 4.6), 54, ""], [7.31, (0, -27, 4.0), (0, 0, 7.0), 50, "corte"], [9.2, (-4, -31, 6.0), (0, 0, 7.5), 50, ""], [11.8, (-7, -34, 9.0), (0, 0, 5.0), 48, ""]]
    return dict(duracion=11.8, estilo="anime", lugar=lug, actores=[], capas=ca, camara=cam, sacudidas=[[1.5, .12, .3], [2.45, .2, .35], [3.3, .35, .45], [T0, .5, 1.5], [F, .9, .9]], pausas=[[3.31, .07], [F + .02, .12]])
