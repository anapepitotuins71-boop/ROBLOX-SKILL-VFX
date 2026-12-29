"""Golpes sueltos para jugar: cada uno es una animación corta hecha con las poses de Blender más su efecto en el contacto.
exportar.py los convierte en Datos.luau y roblox/Movimiento.luau los aplica al avatar del jugador."""

# nombre: (ataque, contacto, final, fuerza). El contacto es el instante en que el servidor comprueba a quién toca.
GOLPES = dict(jab=("directo_i", .13, .40, .35), directo=("directo", .15, .46, .5), croche=("croche", .18, .58, .75), patada=("patada", .20, .66, .85), gancho=("gancho", .22, .74, 1.0), martillo=("martillo", .56, 1.05, 1.3))


def movimiento(p, final, cual="jab"):
    from recetas import ART, ATAQUES
    lis = lambda q, **k: {**{a: (list(v) if isinstance(v, (tuple, list)) else v) for a, v in q.items()}, **k}; G = lis(ART["guardia"]); capas = []
    if cual in GOLPES:
        at, t, fin, f = GOLPES[cual]; pre, con = lis(ATAQUES[at][0]), lis(ATAQUES[at][1]); con2 = lis(con, tor=con["tor"] * 1.2, incl=con["incl"] + (7 if at != "gancho" else -8))
        if cual == "martillo":  # encoge, salta con los brazos arriba y cae golpeando el suelo con los dos puños
            sue = lis(con, incl=58, bd=[62, -8], bi=[62, -8], rod=[96, 78], pi=[84, 8], pd=[30, 10]); sue["pos"] = [0, 0, 1.9]; pre["pos"] = [0, 0, 3]; P = [[0, G], [.10, lis(ART["rodilla"])], [.30, pre], [.44, pre], [t, sue], [t + .16, lis(sue, incl=62)], [fin, G]]
        else: P = [[0, G], [t * .55, pre], [t, con], [t + .06, con2], [t + .16, con2], [fin, G]]
        z = 3.0 if cual != "martillo" else .3; o = (0, 0, z); capas = [dict(tipo="destello", t=.01, pos=o, fuerza=f * .8, dura=.25 + .25 * f), dict(tipo="chispas", t=.01, pos=o, n=int(50 + 150 * f), vel=10 + 13 * f, vida=.3 + .4 * f), dict(tipo="onda", t=.01, pos=o, radio=1.4 + 3.4 * f, dura=.22 + .2 * f, vertical=False if cual == "martillo" else "frente", ancho=.6)]
        if cual == "martillo": capas += [dict(tipo="suelo_roto", t=.01, pos=(0, 0, 0), radio=9, fin=2.4), dict(tipo="escombros", t=.01, pos=(0, 0, 0), n=26, vel=13, tam=1.1), dict(tipo="onda", t=.05, pos=(0, 0, .2), radio=13, dura=.6), dict(tipo="humo", t=.01, pos=(0, 0, 0), radio=6, n=26, dura=1.3)]
        d = max(fin, 2.6 if cual == "martillo" else .9)
    else:
        P = dict(bloqueo=[[0, G], [.10, lis(ART["bloqueo"])], [30, lis(ART["bloqueo"])]], encaja=[[0, G], [.05, lis(ART["encaja_cara"])], [.20, lis(ART["encaja_cara"], incl=-18)], [.48, G]], encaja_cuerpo=[[0, G], [.05, lis(ART["encaja_cuerpo"])], [.24, lis(ART["encaja_cuerpo"], incl=44)], [.52, G]],
                 lanzado=[[0, lis(ART["encaja_arriba"])], [.12, lis(ART["lanzado"], pos=[0, 0, 3])], [.70, lis(ART["lanzado"], pos=[0, 0, 3], incl=-84)], [.90, lis(ART["tumbado"])], [1.5, lis(ART["tumbado"])], [1.9, lis(ART["rodilla"])], [2.3, G]])[cual]; d = P[-1][0]
    return dict(duracion=d, estilo="anime", actores=[dict(id="yo", poses=P)], capas=capas, camara=[[0, (0, -12, 3), (0, 0, 3), 45, "corte"], [d, (0, -12, 3), (0, 0, 3), 45, ""]], sacudidas=[], pausas=[])


TODOS = [*GOLPES, "bloqueo", "encaja", "encaja_cuerpo", "lanzado"]
