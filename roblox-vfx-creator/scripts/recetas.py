"""Recetas completas: cada una es un guion de tiempos, poses, cámara y capas.
Un prompt pobre solo necesita elegir receta + paleta + final; lo demás ya sale con acabado.
Unidades: studs, Z arriba, el protagonista mira a +X y la cámara lo ve desde -Y."""

# base = superficie transformada · brillo = grietas/energía · luz = color del foco · cielo = color final del mundo
import math

PALETAS = {
    "oro":        dict(base=(.92, .47, .07), brillo=(1.0, .70, .22), luz=(1.0, .66, .25), cielo=(.012, .018, .055), halo=(.30, .30, 1.0), metal=.75),
    "patina":     dict(base=(.86, .30, .10), brillo=(.05, .85, .62), brillo2=(1.0, .55, .25), luz=(.45, 1.0, .85), cielo=(.007, .016, .026), halo=(.22, .62, .74), metal=.85),
    "astral":     dict(base=(.12, .07, .30), brillo=(.40, .26, 1.0), brillo2=(.10, .85, .88), luz=(.62, .52, 1.0), cielo=(.010, .008, .034), halo=(.34, .30, 1.0), metal=.4),
    "coral":      dict(base=(.50, .10, .08), brillo=(1.0, .24, .20), brillo2=(1.0, .70, .25), luz=(1.0, .42, .34), cielo=(.006, .012, .030), halo=(1.0, .34, .30), metal=.2),
    "jade":       dict(base=(.05, .24, .14), brillo=(.08, .90, .34), brillo2=(.85, 1.0, .25), luz=(.45, 1.0, .60), cielo=(.010, .020, .034), halo=(.25, .9, .5), metal=.3),
    "ambar":      dict(base=(.60, .28, .04), brillo=(1.0, .50, .06), brillo2=(1.0, .82, .36), luz=(1.0, .68, .30), cielo=(.020, .012, .034), halo=(.80, .40, .60), metal=.2),
    "fuego":      dict(base=(.16, .05, .03), brillo=(1.0, .28, .04), luz=(1.0, .35, .08), cielo=(.040, .010, .006), halo=(1.0, .25, .06), metal=.1),
    "hielo":      dict(base=(.45, .72, .90), brillo=(.20, .68, 1.0), luz=(.50, .80, 1.0), cielo=(.010, .030, .060), halo=(.35, .75, 1.0), metal=.15),
    "rayo":       dict(base=(.20, .24, .42), brillo=(.20, .40, 1.0), luz=(.55, .68, 1.0), cielo=(.012, .014, .050), halo=(.40, .45, 1.0), metal=.4),
    "vacio":      dict(base=(.035, .015, .06), brillo=(.62, .16, 1.0), luz=(.60, .25, 1.0), cielo=(.016, .004, .034), halo=(.70, .15, 1.0), metal=.3),
    "sangre":     dict(base=(.20, .008, .012), brillo=(1.0, .05, .06), luz=(1.0, .12, .10), cielo=(.034, .003, .006), halo=(1.0, .06, .08), metal=.3),
    "veneno":     dict(base=(.07, .16, .04), brillo=(.40, 1.0, .12), luz=(.50, 1.0, .25), cielo=(.006, .024, .010), halo=(.35, 1.0, .25), metal=.1),
    "sagrado":    dict(base=(.90, .84, .70), brillo=(1.0, .90, .62), luz=(1.0, .92, .72), cielo=(.050, .055, .090), halo=(1.0, .85, .55), metal=.2),
    "agua":       dict(base=(.05, .28, .42), brillo=(.20, .72, 1.0), luz=(.35, .75, 1.0), cielo=(.004, .020, .046), halo=(.20, .60, 1.0), metal=.2),
    "naturaleza": dict(base=(.20, .30, .08), brillo=(.70, 1.0, .30), luz=(.80, 1.0, .50), cielo=(.010, .026, .020), halo=(.55, 1.0, .45), metal=.0),
}

# Poses R6. pos = centro del torso; giro = hacia dónde mira (0 = +X); incl = inclinación al frente.
# bi/bd (brazos) y pi/pd (piernas) = [al frente, hacia fuera] en grados. cab = [abajo, a un lado].
POSES = {
    "quieto":    dict(pos=(0, 0, 3), giro=0, incl=0, bi=[4, 4], bd=[-4, 4], pi=[3, 1], pd=[-3, 1], cab=[4, 0]),
    "alcanzar":  dict(pos=(.15, 0, 2.95), giro=0, incl=6, bi=[-14, 6], bd=[88, -4], pi=[16, 2], pd=[-15, 2], cab=[8, 0]),
    "sostener":  dict(pos=(.1, 0, 2.95), giro=0, incl=3, bi=[-10, 6], bd=[104, -4], pi=[14, 2], pd=[-13, 2], cab=[-2, 0]),
    "sentado":   dict(pos=(0, 0, 1.45), giro=0, incl=22, bi=[-25, 12], bd=[-20, 12], pi=[108, 6], pd=[100, 6], cab=[18, 0]),
    "arrodillado": dict(pos=(0, 0, 1.36), giro=0, incl=35, bi=[-12, 10], bd=[-6, 10], pi=[-57, 4], pd=[-53, 4], cab=[16, 0]),
    "guardia":   dict(pos=(0, 0, 2.8), giro=0, incl=10, bi=[72, -12], bd=[46, 8], pi=[27, 9], pd=[-25, 9], cab=[-4, 0]),
    "carrera":   dict(pos=(0, 0, 2.5), giro=0, incl=54, bi=[-46, 20], bd=[-58, 20], pi=[26, 4], pd=[-42, 4], cab=[-36, 0]),
    "directo":   dict(pos=(0, 0, 2.6), giro=0, incl=20, bi=[-42, 22], bd=[72, -8], pi=[46, 8], pd=[-40, 8], cab=[-6, 0]),
    "directo_i": dict(pos=(0, 0, 2.6), giro=0, incl=20, bi=[72, -8], bd=[-42, 22], pi=[-40, 8], pd=[46, 8], cab=[-6, 0]),
    "gancho":    dict(pos=(0, 0, 3.3), giro=0, incl=-10, bi=[-34, 24], bd=[168, 0], pi=[12, 8], pd=[-34, 8], cab=[-22, 0]),
    "patada":    dict(pos=(0, 0, 3.05), giro=0, incl=-28, bi=[34, 54], bd=[-24, 54], pi=[10, 5], pd=[116, 4], cab=[16, 0]),
    "bloqueo":   dict(pos=(0, 0, 2.6), giro=0, incl=6, bi=[112, -34], bd=[112, -34], pi=[26, 10], pd=[-28, 10], cab=[14, 0]),
    "encaja":    dict(pos=(0, 0, 2.8), giro=0, incl=-28, bi=[44, 52], bd=[52, 42], pi=[32, 10], pd=[-8, 10], cab=[-28, 12]),
    "lanzado":   dict(pos=(0, 0, 4), giro=0, incl=-74, bi=[84, 60], bd=[98, 50], pi=[42, 14], pd=[18, 14], cab=[-32, 0]),
    "martillo":  dict(pos=(0, 0, 4), giro=0, incl=46, bi=[96, -12], bd=[104, -12], pi=[62, 8], pd=[20, 8], cab=[-20, 0]),
    "palma":     dict(pos=(0, 0, 2.65), giro=0, incl=12, bi=[-48, 26], bd=[80, 2], pi=[44, 10], pd=[-42, 10], cab=[-4, 0]),
    "rodilla":   dict(pos=(0, 0, 1.95), giro=0, incl=22, bi=[24, 10], bd=[-10, 14], pi=[78, 6], pd=[-34, 6], cab=[8, 0]),
    "colgado":   dict(pos=(0, 0, 2.2), giro=0, incl=30, bi=[-22, 8], bd=[-28, 8], pi=[-4, 3], pd=[-12, 3], cab=[-14, 0]),
    "paso_i":    dict(pos=(0, 0, 2.88), giro=0, incl=5, bi=[-24, 5], bd=[24, 5], pi=[27, 1], pd=[-27, 1], cab=[4, 0]),
    "paso_d":    dict(pos=(0, 0, 2.88), giro=0, incl=5, bi=[24, 5], bd=[-24, 5], pi=[-27, 1], pd=[27, 1], cab=[4, 0]),
    "agachado":  dict(pos=(0, 0, 2.1), giro=0, incl=38, bi=[-55, 14], bd=[-60, 14], pi=[62, 8], pd=[-28, 8], cab=[-20, 0]),
    "salto":     dict(pos=(0, 0, 8.6), giro=0, incl=-16, bi=[150, 18], bd=[176, 8], pi=[46, 6], pd=[-34, 6], cab=[10, 0]),
    "golpe":     dict(pos=(0, 0, 1.75), giro=0, incl=62, bi=[-70, 26], bd=[116, -6], pi=[84, 10], pd=[-32, 10], cab=[-28, 0]),
    "cargar":    dict(pos=(0, 0, 2.75), giro=0, incl=-6, bi=[14, 38], bd=[14, 38], pi=[12, 13], pd=[-12, 13], cab=[-10, 0]),
    "gritar":    dict(pos=(0, 0, 3.6), giro=0, incl=-22, bi=[-26, 66], bd=[-26, 66], pi=[-10, 14], pd=[-24, 14], cab=[-32, 0]),
    "flotar":    dict(pos=(0, 0, 5.0), giro=0, incl=-4, bi=[6, 30], bd=[6, 30], pi=[4, 5], pd=[-22, 5], cab=[4, 0]),
    "reunir":    dict(pos=(-.2, 0, 2.7), giro=0, incl=14, bi=[-52, -6], bd=[-58, -6], pi=[34, 8], pd=[-28, 8], cab=[-4, 0]),
    "disparar":  dict(pos=(.3, 0, 2.7), giro=0, incl=10, bi=[84, -16], bd=[84, -16], pi=[40, 8], pd=[-34, 8], cab=[2, 0]),
    "desenvainar": dict(pos=(0, 0, 2.3), giro=0, incl=34, bi=[-30, 10], bd=[60, -40], pi=[56, 8], pd=[-38, 8], cab=[-18, 0]),
    "tajo":      dict(pos=(0, 0, 2.5), giro=0, incl=18, bi=[-60, 20], bd=[96, 58], pi=[48, 8], pd=[-42, 8], cab=[-6, 0]),
    "derribado": dict(pos=(0, 0, 2.5), giro=0, incl=-34, bi=[60, 40], bd=[70, 40], pi=[34, 10], pd=[10, 10], cab=[-24, 0]),
}


def _pose(n, **k):
    return {**POSES[n], **k}


def ejecucion(p, final):
    """Llega andando, toca a la víctima, la agrieta, la transforma y el viento se la lleva mientras aparece algo inmenso."""
    V = dict(giro=180); A = lambda n, x, z=2.95, **k: _pose(n, pos=(x, 0, z), **k)
    return dict(duracion=11.0, actores=[
        dict(id="atacante", poses=[
            [0, A("paso_i", -6.0, 2.88)], [.42, A("paso_d", -4.35, 2.88)], [.84, A("paso_i", -2.75, 2.88)], [1.2, A("quieto", -1.95, 3)],
            [1.38, A("quieto", -1.95, 2.95, bd=[-22, 8], incl=-3)], [1.64, A("alcanzar", -1.62, bd=[60, -34], incl=9)], [2.9, A("alcanzar", -1.62, bd=[63, -34], incl=11)],
            [3.9, A("sostener", -1.75, bd=[104, -34])], [6.4, A("sostener", -1.72, bd=[107, -34], incl=5)], [8.7, A("sostener", -1.75, bd=[108, -34], incl=1)], [9.5, A("quieto", -1.8, 3, bd=[30, 12])], [10.3, A("quieto", -1.85, 3, giro=-28, cab=[-6, -16])]]),
        dict(id="victima", vaiven=[3.5, 9.2, 6.0], poses=[
            [0, _pose("arrodillado", pos=(1.05, 0, 1.36), **V)], [1.62, _pose("arrodillado", pos=(1.05, 0, 1.36), **V)],
            [2.0, _pose("arrodillado", pos=(1.12, 0, 1.40), **{**V, "incl": 27, "cab": [-12, 0]})], [2.8, _pose("arrodillado", pos=(1.08, 0, 1.42), **{**V, "incl": 31, "cab": [-4, 0]})],
            [3.9, _pose("colgado", pos=(1.22, 0, 2.75), **V)]],
            celdas=dict(contacto=1.64, desde="cabeza", vel_grieta=2.9, retardo=.62, punto=(.1, .35, .5), modo="desintegrar", fin=[3.9, 8.5]))],
        capas=[
            dict(tipo="destello", t=1.64, pos=(.02, -.62, 2.95), fuerza=1.0, dura=1.1),
            dict(tipo="foco", t=[1.6, 8.8], pos=(.1, -1.7, 3.1), fuerza=1.0),
            dict(tipo="chispas", t=1.64, pos=(.05, -.4, 2.95), n=110, vel=10, vida=.75),
            dict(tipo="fondo", clase=final, t=[4.3, 8.0]), dict(tipo="mundo", t=[4.2, 6.6]), dict(tipo="polvo", t=[0, 11.0], n=130), dict(tipo="niebla", t=[-2, 13], n=40, zona=[40, 20], alto=1.5, densidad=.8, pos=[0, 9, 0])],
        camara=[  # t, posición, objetivo, fov, modo ("corte" salta; si no, recorre una curva continua)
            [0, (-2.4, -13.0, 2.2), (-2.2, 0, 2.6), 38, "corte"], [1.40, (-.3, -10.6, 2.8), (-.2, 0, 2.6), 38, ""],
            [1.50, (.1, -6.2, 2.9), (.1, 0, 2.65), 38, "corte"], [2.86, (1.0, -5.1, 2.1), (.55, 0, 2.2), 38, ""],
            [2.87, (-.8, -11.0, 2.2), (.2, 0, 2.5), 38, "corte"], [4.6, (.4, -12.6, 2.1), (.6, 0, 2.8), 39, ""],
            [8.2, (1.6, -23.5, 1.8), (1.3, 0, 5.9), 43, ""], [11.0, (2.2, -27.0, 1.8), (1.3, 0, 6.8), 44, ""]],
        sacudidas=[[1.64, .20, .45]], pausas=[[1.66, .07]])


def impacto(p, final):
    """Salto y golpe al suelo: anticipación, parón, onda, grietas en el suelo y escombros."""
    T = 2.6
    return dict(duracion=8.0, actores=[
        dict(id="atacante", poses=[
            [0, _pose("quieto")], [.5, _pose("quieto")], [1.0, _pose("agachado")], [1.35, _pose("agachado")],
            [1.95, _pose("salto")], [2.35, _pose("salto", pos=(0, 0, 9.0))], [T, _pose("golpe")],
            [3.5, _pose("golpe", incl=56)], [4.4, _pose("agachado", pos=(-.2, 0, 2.3), incl=26)], [5.4, _pose("quieto", pos=(-.4, 0, 3))], [6.6, _pose("quieto", pos=(-.4, 0, 3), giro=-24, cab=[-4, -14])]])],
        capas=[
            dict(tipo="polvo", t=[0, 8], n=90),
            dict(tipo="absorber", t=[1.7, 2.5], pos=(1.4, 0, 9.4), n=260),
            dict(tipo="destello", t=T, pos=(1.6, 0, .5), fuerza=1.7, dura=1.1),
            dict(tipo="foco", t=[T, 5.8], pos=(1.6, -.6, 1.2), fuerza=1.6),
            dict(tipo="suelo_roto", t=T, pos=(1.6, 0, 0), radio=13, fin=7.0),
            dict(tipo="onda", t=T, pos=(1.6, 0, .15), radio=26, dura=1.1),
            dict(tipo="onda", t=T + .18, pos=(1.6, 0, .6), radio=15, dura=.9),
            dict(tipo="columna", t=[T, T + 1.3], pos=(1.6, 0, 0), radio=1.7, alto=26),
            dict(tipo="escombros", t=T, pos=(1.6, 0, 0), n=70, vel=17),
            dict(tipo="chispas", t=T, pos=(1.6, 0, .4), n=420, vel=24, vida=1.5),
            dict(tipo="copos", t=[T, T + 1.6], pos=(1.6, 0, .4), n=1500, radio=5, sube=3.2),
            dict(tipo="rayos", t=[T, T + 1.5], pos=(1.6, 0, .4), n=7, largo=8),
            dict(tipo="fondo", clase=final, t=[T, T + 1.6]), dict(tipo="mundo", t=[1.4, T])],
        camara=[
            [0, (4.5, -13, 2.2), (0, 0, 2.8), 42, "corte"], [1.3, (4.0, -11, 1.4), (0, 0, 2.6), 42, ""],
            [2.2, (5.5, -14, 1.0), (.4, 0, 7.2), 50, ""], [T, (6.0, -15, 1.5), (1.2, 0, 3.0), 52, ""],
            [T + .5, (7.5, -19, 3.2), (1.6, 0, 2.6), 54, ""], [8, (5.0, -17, 3.6), (1.0, 0, 2.6), 46, ""]],
        sacudidas=[[T, .85, .8], [T + .18, .3, .7]], pausas=[[T + .03, .10]])


def transformacion(p, final):
    """Carga, tensión creciente, estallido y forma final flotando con aura."""
    T = 4.6
    return dict(duracion=10.0, actores=[
        dict(id="atacante", poses=[
            [0, _pose("quieto")], [.6, _pose("quieto")], [1.5, _pose("cargar")], [4.1, _pose("cargar", pos=(0, 0, 2.6), incl=16)],
            [T, _pose("gritar")], [5.6, _pose("gritar")], [7.2, _pose("flotar")], [10, _pose("flotar", pos=(0, 0, 5.4))]],
            tinte=[T, T + .3])],
        capas=[
            dict(tipo="polvo", t=[0, 10], n=120),
            dict(tipo="suelo_roto", t=1.6, pos=(0, 0, 0), radio=8, fin=9.4),
            dict(tipo="absorber", t=[1.0, 4.3], pos=(0, 0, 3), n=700),
            dict(tipo="levitar", t=[1.6, 9.6], pos=(0, 0, 0), n=38, radio=8),
            dict(tipo="onda", t=2.0, pos=(0, 0, .2), radio=9, dura=.9), dict(tipo="onda", t=3.1, pos=(0, 0, .2), radio=11, dura=.8),
            dict(tipo="aura", t=[1.7, 10], pos=(0, 0, 0), sigue="atacante", escala=1.0, pico=T),
            dict(tipo="rayos", t=[2.4, 9.8], pos=(0, 0, 3), n=5, largo=4.5, sigue="atacante"),
            dict(tipo="destello", t=T, pos=(0, -1, 3.8), fuerza=2.0, dura=1.2),
            dict(tipo="foco", t=[1.6, 10], pos=(0, -1.8, 3.2), fuerza=1.1),
            dict(tipo="columna", t=[T, T + 1.5], pos=(0, 0, 0), radio=2.4, alto=40),
            dict(tipo="onda", t=T, pos=(0, 0, .2), radio=30, dura=1.2),
            dict(tipo="onda", t=T + .1, pos=(0, 0, 3.6), radio=11, dura=.7, vertical="frente"),
            dict(tipo="chispas", t=T, pos=(0, 0, 3.6), n=420, vel=22, vida=1.4),
            dict(tipo="copos", t=[T, 9.5], pos=(0, 0, .4), n=1100, radio=5, sube=2.6),
            dict(tipo="fondo", clase=final, t=[T, T + 2.2]), dict(tipo="mundo", t=[1.0, T])],
        camara=[
            [0, (5.5, -12, 2.4), (0, 0, 2.9), 40, "corte"], [2.4, (3.6, -9.5, 1.6), (0, 0, 3.0), 40, ""],
            [4.4, (1.6, -7.0, 1.8), (0, 0, 3.2), 38, ""], [T + .35, (2.0, -16, 1.6), (0, 0, 4.0), 54, ""],
            [10, (-4.5, -17, 1.7), (0, 0, 5.2), 46, ""]],
        sacudidas=[[2.0, .08, 2.6], [T, .8, .9]], pausas=[[T + .03, .09]])


def haz(p, final):
    """Reúne energía en las manos y dispara un haz largo."""
    T = 3.6
    return dict(duracion=9.0, actores=[
        dict(id="atacante", poses=[
            [0, _pose("quieto", pos=(-6, 0, 3))], [.4, _pose("quieto", pos=(-6, 0, 3))], [1.2, _pose("reunir", pos=(-6.2, 0, 2.7))],
            [3.4, _pose("reunir", pos=(-6.4, 0, 2.6))], [T, _pose("disparar", pos=(-5.7, 0, 2.7))],
            [4.7, _pose("disparar", pos=(-6.0, 0, 2.62), incl=16)], [5.8, _pose("disparar", pos=(-5.8, 0, 2.7), incl=7)], [7.0, _pose("disparar", pos=(-6.2, 0, 2.6), incl=14)], [8.2, _pose("quieto", pos=(-6, 0, 3))]])],
        capas=[
            dict(tipo="polvo", t=[0, 9], n=110),
            dict(tipo="esfera", t=[1.1, T], pos=(-7.35, -1.0, 2.55), radio=.95),
            dict(tipo="absorber", t=[1.1, 3.4], pos=(-7.35, -1.0, 2.55), n=620),
            dict(tipo="rayos", t=[1.6, T], pos=(-7.35, -1.0, 2.55), n=4, largo=2.2),
            dict(tipo="foco", t=[1.1, 7.2], pos=(-5.6, -1.6, 2.9), fuerza=1.2),
            dict(tipo="destello", t=T, pos=(-3.6, -.4, 3.2), fuerza=1.7, dura=1.0),
            dict(tipo="haz", t=[T, 7.0], pos=(-3.8, 0, 3.2), radio=.95, largo=60),
            dict(tipo="onda", t=T, pos=(-3.6, 0, 3.2), radio=7, dura=.6, vertical=True),
            dict(tipo="onda", t=T + .25, pos=(-3.6, 0, 3.2), radio=5, dura=.6, vertical=True),
            dict(tipo="onda", t=T, pos=(-4, 0, .15), radio=16, dura=1.0),
            dict(tipo="copos", t=[T, 7.0], pos=(3, 0, 3.2), n=1500, radio=8, sube=.4, viento=9),
            dict(tipo="chispas", t=T, pos=(-3.6, 0, 3.2), n=260, vel=20, vida=1.2),
            dict(tipo="escombros", t=T, pos=(-1, 0, 0), n=34, vel=11),
            dict(tipo="fondo", clase=final, t=[T, T + 2]), dict(tipo="mundo", t=[1.0, T])],
        camara=[
            [0, (-12.5, -9, 2.6), (-6.2, 0, 2.9), 40, "corte"], [3.3, (-11.8, -5.6, 2.1), (-6.7, 0, 2.7), 40, ""],
            [3.45, (2.5, -17, 2.4), (0, 0, 3.4), 52, "corte"], [7.0, (4.5, -19, 2.9), (1.0, 0, 3.4), 52, ""],
            [9, (0, -17, 3), (-2, 0, 3.2), 46, ""]],
        sacudidas=[[T, .55, .8], [T, .10, 3.3]], pausas=[[T + .02, .06]])


def tajo(p, final):
    """Dash, tres cortes, silencio y la víctima se parte con retraso."""
    V = dict(giro=180)
    return dict(duracion=7.0, actores=[
        dict(id="atacante", arma=True, poses=[
            [0, _pose("quieto", pos=(-7, 0, 3))], [.7, _pose("desenvainar", pos=(-7.2, -.9, 2.3))], [1.5, _pose("desenvainar", pos=(-7.3, -1.0, 2.2))],
            [1.72, _pose("tajo", pos=(5.6, -1.0, 2.5))], [3.4, _pose("tajo", pos=(6.0, -.6, 2.5))], [4.4, _pose("quieto", pos=(6.2, 0, 3))]]),
        dict(id="victima", poses=[
            [0, _pose("quieto", pos=(0, 0, 3), **V)], [1.6, _pose("quieto", pos=(0, 0, 3), **V)],
            [2.0, _pose("derribado", pos=(.2, 0, 3.0), **V)], [3.1, _pose("derribado", pos=(.35, 0, 3.4), **V)]],
            celdas=dict(contacto=1.9, desde="torso", vel_grieta=3.2, retardo=9, modo="estallar", fin=[3.1, 3.12]))],
        capas=[
            dict(tipo="polvo", t=[0, 7], n=100),
            dict(tipo="tajo", t=1.66, pos=(0, -.7, 3.0), radio=5.2, angulo=18, dura=.75),
            dict(tipo="tajo", t=1.84, pos=(0, -.7, 3.2), radio=4.6, angulo=-38, dura=.75),
            dict(tipo="tajo", t=2.02, pos=(0, -.7, 2.9), radio=5.8, angulo=74, dura=.85),
            dict(tipo="chispas", t=1.72, pos=(0, 0, 3), n=160, vel=16, vida=.7),
            dict(tipo="destello", t=3.1, pos=(.3, -.8, 3.4), fuerza=1.6, dura=1.0, sin_contacto=True),
            dict(tipo="foco", t=[1.66, 5.0], pos=(0, -1.8, 3), fuerza=1.2),
            dict(tipo="onda", t=3.1, pos=(.3, 0, 3.2), radio=9, dura=.7, vertical="frente"),
            dict(tipo="onda", t=3.1, pos=(.3, 0, .15), radio=16, dura=.9),
            dict(tipo="chispas", t=3.1, pos=(.3, 0, 3.2), n=360, vel=22, vida=1.2),
            dict(tipo="copos", t=[3.1, 5.0], pos=(.3, 0, 3.0), n=1100, radio=2.4, sube=1.2, viento=2),
            dict(tipo="fondo", clase=final, t=[2.2, 3.4]), dict(tipo="mundo", t=[1.2, 1.7])],
        camara=[
            [0, (-9.5, -9, 2.2), (-6, 0, 2.7), 40, "corte"], [1.5, (-10.2, -7, 1.8), (-6, 0, 2.5), 38, ""],
            [1.55, (1.0, -14, 2.3), (0, 0, 3.0), 48, "corte"], [3.0, (1.6, -11.5, 2.2), (.4, 0, 3.0), 44, ""],
            [3.35, (2.2, -16, 2.6), (.8, 0, 3.2), 50, ""], [7, (4.2, -17, 2.4), (2.4, 0, 3.2), 46, ""]],
        sacudidas=[[1.7, .3, .35], [3.1, .7, .7]], pausas=[[1.86, .05], [3.12, .12]])


def _tonos(piel, torso, brazo, pierna): return dict(torso=torso, cabeza=piel, bi=brazo, bd=brazo, pi=pierna, pd=pierna)


# Personajes originales. pieza = (miembro, forma, posición, tamaño, giro, color, luz)
LUCHADORES = {
    "jara": dict(paleta="jade", aspecto=dict(guante=(.62, .46, .18), bota=(.10, .07, .05), cuerpo=_tonos((.50, .30, .20), (.03, .16, .11), (.04, .20, .14), (.025, .05, .05)), piezas=[
        ("cabeza", "caja", (-.06, 0, .30), (1.30, 1.34, .72), (0, 0, 0), (.05, .24, .17), 0), ("cabeza", "luna", (.10, 0, 1.12), (.58, .15), (0, 0, 90), (.80, .66, .30), 0), ("cabeza", "caja", (.60, 0, .02), (.10, .86, .13), (0, 0, 0), (.65, 1, .3), .5),
        ("torso", "caja", (0, 0, -.72), (1.16, 2.16, .30), (0, 0, 0), (.62, .46, .18), 0), ("torso", "caja", (.10, 0, .30), (1.02, .34, 1.45), (0, 0, 0), (.62, .46, .18), 0), ("bi", "caja", (0, 0, -.62), (1.14, 1.14, .52), (0, 0, 0), (.62, .46, .18), 0), ("bd", "caja", (0, 0, -.62), (1.14, 1.14, .52), (0, 0, 0), (.62, .46, .18), 0),
        ("torso", "tela", (-.55, .55, -.55), (.42, 2.5, .9), 0, (.03, .16, .11), 0), ("torso", "tela", (-.55, -.55, -.55), (.42, 2.5, .9), 0, (.03, .16, .11), 0)])),
    "onix": dict(paleta="fuego", aspecto=dict(guante=(.17, .14, .16), bota=(.15, .125, .14), cuerpo=_tonos((.10, .09, .11), (.055, .05, .065), (.10, .09, .11), (.045, .04, .055)), piezas=[
        ("cabeza", "caja", (.10, 0, -.26), (1.30, 1.10, .42), (0, 0, 0), (.055, .05, .065), 0), ("cabeza", "caja", (.61, .26, .12), (.10, .26, .14), (0, 0, 0), (1, .35, .05), .8), ("cabeza", "caja", (.61, -.26, .12), (.10, .26, .14), (0, 0, 0), (1, .35, .05), .8), ("cabeza", "caja", (-.05, 0, .66), (.95, .30, .34), (0, -10, 0), (.16, .13, .14), 0),
        ("torso", "caja", (.10, 0, .42), (1.22, 2.24, 1.10), (0, 0, 0), (.15, .125, .14), 0), ("torso", "caja", (.72, 0, .42), (.10, .46, .46), (45, 0, 0), (1, .35, .05), .9), ("torso", "caja", (0, 0, -.60), (1.14, 2.14, .34), (0, 0, 0), (.30, .10, .05), 0),
        ("bi", "caja", (0, .10, .72), (1.46, 1.42, .82), (-10, 0, 0), (.15, .125, .14), 0), ("bd", "caja", (0, -.10, .72), (1.46, 1.42, .82), (10, 0, 0), (.15, .125, .14), 0), ("bi", "caja", (0, 0, -.70), (1.26, 1.26, .74), (0, 0, 0), (.15, .125, .14), 0), ("bd", "caja", (0, 0, -.70), (1.26, 1.26, .74), (0, 0, 0), (.15, .125, .14), 0), ("bi", "caja", (0, 0, -.22), (1.10, 1.10, .10), (0, 0, 0), (1, .35, .05), .6), ("bd", "caja", (0, 0, -.22), (1.10, 1.10, .10), (0, 0, 0), (1, .35, .05), .6)])),
    "sable": dict(paleta="astral", aspecto=dict(guante=(.10, .09, .16), bota=(.32, .20, .72), cuerpo=_tonos((.72, .60, .55), (.78, .78, .84), (.78, .78, .84), (.05, .05, .08)), piezas=[
        ("torso", "caja", (0, .52, 0), (1.06, 1.02, 2.06), (0, 0, 0), (.05, .05, .08), 0), ("cabeza", "caja", (-.10, 0, .40), (1.22, 1.30, .56), (0, 0, 0), (.05, .05, .08), 0), ("cabeza", "caja", (-.62, 0, .10), (.34, .50, .50), (0, 0, 0), (.05, .05, .08), 0), ("cabeza", "caja", (.60, 0, .06), (.08, .80, .10), (0, 0, 0), (.4, .3, 1), .6),
        ("torso", "caja", (0, 0, 1.02), (1.20, 1.50, .36), (0, 0, 0), (.32, .20, .72), 0), ("torso", "caja", (0, 0, -.66), (1.12, 2.12, .24), (0, 0, 0), (.32, .20, .72), 0), ("torso", "tela", (-.62, .28, 1.0), (.26, 4.2, .35), 0, (.32, .20, .72), 0), ("torso", "tela", (-.62, -.28, 1.0), (.26, 3.4, .45), 0, (.40, .27, .85), 0)])),
    "coral": dict(paleta="coral", aspecto=dict(guante=(.95, .72, .30), bota=(.80, .24, .20), cuerpo=_tonos((.34, .17, .12), (.80, .24, .20), (.34, .17, .12), (.86, .78, .68)), piezas=[
        ("torso", "aro", (-.85, 0, .75), (1.35, .085), (0, 0, 0), (1, .38, .30), .10), ("cabeza", "cono", (-.05, 0, .74), (.50, .30, .5), (0, -12, 0), (.95, .88, .78), 0), ("cabeza", "cono", (-.30, 0, 1.06), (.32, .05, .7), (0, -38, 0), (.95, .88, .78), 0), ("cabeza", "caja", (.02, 0, .34), (1.26, 1.26, .20), (0, 0, 0), (.80, .24, .20), 0),
        ("torso", "caja", (0, 0, -.64), (1.12, 2.12, .32), (0, 0, 0), (.95, .72, .30), 0), ("bi", "caja", (0, 0, -.62), (1.40, 1.40, .96), (0, 0, 0), (.95, .72, .30), 0), ("bd", "caja", (0, 0, -.62), (1.40, 1.40, .96), (0, 0, 0), (.95, .72, .30), 0), ("bi", "caja", (0, 0, -.62), (1.46, .20, .20), (0, 0, 0), (1, .45, .40), .6), ("bd", "caja", (0, 0, -.62), (1.46, .20, .20), (0, 0, 0), (1, .45, .40), .6), ("pi", "caja", (0, 0, -.70), (1.14, 1.14, .62), (0, 0, 0), (.80, .24, .20), 0), ("pd", "caja", (0, 0, -.70), (1.14, 1.14, .62), (0, 0, 0), (.80, .24, .20), 0)])),
    # muñecos lisos: para enseñar solo la animación. En el juego los sustituye cualquier avatar.
    "claro": dict(paleta="ambar", aspecto=dict(guante=(.62, .64, .68), bota=(.50, .52, .56), cuerpo=_tonos((.70, .72, .76), (.62, .64, .68), (.66, .68, .72), (.56, .58, .62)), piezas=[])),
    "oscuro": dict(paleta="hielo", aspecto=dict(guante=(.12, .13, .16), bota=(.09, .10, .12), cuerpo=_tonos((.17, .18, .22), (.13, .14, .17), (.15, .16, .20), (.10, .11, .14)), piezas=[])),
}
LUGARES = {
    "ciudad": dict(horizonte=(.13, .17, .33), cenit=(.010, .015, .055), suelo=(.105, .11, .15), roca=(.09, .10, .16), rocas=0, cantos=0, matas=0, nubes=.55, sol=[(-.42, -.62, .60), 2.3, (.70, .80, 1)], focos=.55, estrellas=1.4, oscurece=False, humo=(.36, .39, .50)),
    "patio": dict(horizonte=(.86, .46, .52), cenit=(.10, .13, .36), suelo=(.20, .21, .28), roca=(.2, .2, .3), rocas=0, cordillera=False, cantos=0, matas=0, nubes=.7, sol=[(-.50, -.60, .55), 3.0, (1, .86, .78)], focos=.4, humo=(.72, .70, .80), roblox=True),
    "salar": dict(horizonte=(.95, .42, .26), cenit=(.10, .10, .34), suelo=(.30, .19, .17), roca=(.26, .13, .13), rocas=30, sol=[(-.55, -.50, .42), 3.2, (1, .80, .62)], focos=.35, humo=(.62, .42, .36)),
    "cantera": dict(horizonte=(.40, .16, .42), cenit=(.05, .03, .14), suelo=(.13, .09, .17), roca=(.20, .11, .27), rocas=28, sol=[(-.45, -.55, .60), 2.9, (1, .84, .74)], focos=.45, estrellas=.5, oscurece=False, humo=(.46, .36, .52)),
    "marea": dict(horizonte=(.05, .16, .24), cenit=(.006, .012, .05), suelo=(.010, .022, .034), roca=(.035, .05, .085), rocas=22, sol=[(.35, -.60, .70), 1.7, (.62, .78, 1)], focos=.55, estrellas=1.4, oscurece=False, humo=(.30, .40, .50)),
}


def _art(pos, incl, tor, bi, bd, cod, pi, pd, rod, cab): return dict(pos=(0, 0, pos), giro=0, incl=incl, tor=tor, bi=list(bi), bd=list(bd), cod=list(cod), pi=list(pi), pd=list(pd), rod=list(rod), cab=list(cab))


# Poses articuladas. tor = giro de hombros (+ adelanta el derecho) · cod / rod = codos y rodillas [izquierda, derecha].
# Para que un brazo apunte al frente con los hombros girados, su «hacia fuera» vale lo mismo que tor (y al revés con el izquierdo).
ART = {
    "quieto":     _art(3.0, 0, 0, (4, 6), (-2, 6), (14, 14), (3, 2), (-3, 2), (4, 4), (2, 0)),
    "guardia":    _art(2.66, 9, -24, (44, 4), (26, 10), (106, 124), (36, 8), (-24, 10), (36, 32), (0, 22)),
    "carrera":    _art(2.45, 50, 12, (-46, 16), (-58, 14), (24, 30), (58, 4), (-46, 4), (74, 34), (-38, -8)),
    "paso_i":     _art(2.92, 5, 14, (-24, 5), (26, 5), (22, 40), (28, 2), (-22, 2), (8, 34), (2, -12)),
    "paso_d":     _art(2.92, 5, -14, (26, 5), (-24, 5), (40, 22), (-22, 2), (28, 2), (34, 8), (2, 12)),
    "bloqueo":    _art(2.52, 2, -8, (74, -14), (66, -12), (98, 104), (34, 10), (-30, 12), (42, 36), (12, 6)),
    "encaja_cara":   _art(2.72, -24, -46, (22, 44), (6, 40), (46, 38), (34, 10), (-8, 10), (40, 14), (-34, -46)),
    "encaja_cara_i": _art(2.72, -24, 46, (6, 40), (22, 44), (38, 46), (34, 10), (-8, 10), (40, 14), (-34, 46)),
    "encaja_cuerpo": _art(2.42, 52, 6, (76, 18), (82, 16), (34, 28), (42, 8), (26, 8), (46, 40), (26, 0)),
    "encaja_arriba": _art(3.15, -40, 0, (34, 46), (40, 44), (30, 36), (26, 10), (4, 10), (34, 20), (-52, 0)),
    "lanzado":    _art(4, -72, 10, (74, 58), (98, 50), (26, 38), (40, 14), (8, 14), (46, 66), (-30, 0)),
    "tumbado":    _art(1.0, -88, 0, (40, 70), (24, 60), (20, 34), (14, 14), (4, 12), (26, 8), (-6, 20)),
    "rodilla":    _art(1.86, 20, -10, (34, 10), (4, 16), (40, 30), (84, 8), (-6, 8), (88, 96), (12, 6)),
    "flotar":     _art(4, -4, 0, (10, 30), (10, 30), (26, 26), (10, 6), (-14, 6), (22, 44), (4, 0)),
    "cargar":     _art(2.5, 10, 0, (18, 34), (18, 34), (92, 92), (26, 16), (-22, 16), (38, 38), (-8, 0)),
    "gritar":     _art(2.75, -16, 0, (-20, 52), (-20, 52), (64, 64), (18, 18), (-22, 18), (30, 34), (-32, 0)),
    "reunir":     _art(2.45, 14, -52, (64, 10), (-34, 16), (58, 96), (40, 10), (-34, 12), (46, 34), (-4, 48)),
    "palma":      _art(2.5, 16, 44, (-26, 30), (84, 44), (74, 2), (46, 10), (-44, 12), (44, 12), (-8, -40)),
    "desenvainar": _art(2.4, 26, -44, (40, 8), (46, -30), (60, 70), (52, 8), (-36, 10), (56, 24), (-14, 40)),
    "tajo":       _art(2.5, 16, 50, (-30, 24), (84, 82), (50, 8), (46, 8), (-40, 10), (42, 16), (-6, -44)),
}
# ataque = (preparación, contacto, extremidad, zona que busca). El motor corrige altura y distancia para que toque de verdad.
ATAQUES = {
    "directo":   (_art(2.62, 0, -52, (62, -20), (-44, 26), (70, 122), (22, 8), (-32, 10), (26, 48), (0, 48)), _art(2.50, 24, 50, (22, 10), (88, 50), (124, 2), (52, 8), (-48, 10), (44, 8), (-14, -46)), "abd", "cabeza"),
    "directo_i": (_art(2.62, 0, 44, (-40, 26), (54, -16), (122, 78), (-26, 10), (24, 8), (44, 26), (0, -40)), _art(2.50, 22, -50, (88, 50), (22, 10), (2, 124), (-46, 10), (50, 8), (8, 42), (-14, 46)), "abi", "cabeza"),
    "croche":    (_art(2.55, 4, -62, (50, 0), (58, 86), (96, 78), (30, 10), (-28, 12), (38, 42), (0, 56)), _art(2.52, 14, 62, (20, 12), (84, 34), (118, 74), (44, 10), (-40, 12), (44, 16), (-10, -54)), "abd", "cabeza"),
    "cuerpo":    (_art(2.25, 20, 46, (-26, 24), (44, 0), (112, 100), (-22, 12), (36, 10), (52, 54), (-10, -40)), _art(2.12, 34, -46, (72, 46), (20, 12), (22, 120), (-40, 12), (56, 10), (20, 60), (-26, 40)), "abi", "torso"),
    "gancho":    (_art(1.95, 30, -40, (42, 0), (-12, 20), (104, 88), (62, 10), (-10, 12), (84, 76), (-20, 34)), _art(3.25, -14, 44, (10, 24), (132, 34), (92, 46), (14, 8), (-30, 8), (10, 26), (-16, -30)), "abd", "cabeza"),
    "patada":    (_art(2.9, -6, -18, (40, 14), (20, 24), (92, 84), (-4, 6), (98, 6), (18, 118), (4, 14)), _art(2.95, -36, 34, (-16, 44), (26, 46), (52, 48), (-20, 6), (112, 4), (6, 2), (24, -26)), "ppd", "torso"),
    "rodillazo": (_art(2.8, 6, 20, (84, 10), (70, 10), (30, 34), (4, 6), (-44, 6), (12, 60), (0, -16)), _art(3.0, -30, -20, (30, 16), (26, 16), (64, 70), (-26, 6), (124, 2), (8, 118), (24, 14)), "pd", "torso"),
    "tajo_alto": (_art(2.9, -22, -20, (150, 30), (168, 4), (60, 58), (10, 8), (-30, 10), (24, 44), (-20, 20)), _art(2.25, 40, 22, (60, 30), (66, 14), (40, 14), (62, 8), (-44, 10), (66, 20), (-18, -20)), "abd", "torso"),
    "barrido":   (_art(2.5, 6, -66, (56, -30), (64, 92), (70, 60), (30, 10), (-28, 12), (40, 42), (0, 60)), _art(2.42, 18, 64, (10, 20), (84, 58), (90, 22), (48, 10), (-42, 12), (46, 16), (-10, -56)), "abd", "torso"),
    "martillo":  (_art(4, -26, 0, (176, -10), (176, -10), (52, 52), (-20, 8), (-36, 8), (50, 70), (-16, 0)), _art(4, 44, 0, (92, -12), (92, -12), (8, 8), (40, 8), (6, 8), (54, 40), (-24, 0)), "abd", "cabeza"),
}


def _rot(e, g): c, s = math.cos(math.radians(g)), math.sin(math.radians(g)); return [[1, 0, 0], [0, c, -s], [0, s, c]] if e == "x" else [[c, 0, s], [0, 1, 0], [-s, 0, c]] if e == "y" else [[c, -s, 0], [s, c, 0], [0, 0, 1]]
def _mm(a, b): return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
def _mv(a, v): return [sum(a[i][k] * v[k] for k in range(3)) for i in range(3)]


def punto(p, m):
    """Dónde queda una parte del cuerpo en una pose (mismo cálculo que marcos(), en Python puro)."""
    B = _mm(_rot("z", p["giro"]), _rot("y", p["incl"])); T_ = _mm(B, _rot("z", p["tor"])); o = list(p["pos"]); mas = lambda a, b: [x + y for x, y in zip(a, b)]; to = mas(mas(o, _mv(B, (0, 0, -.35))), _mv(T_, (0, 0, .35)))
    if m == "torso": return mas(to, _mv(T_, (0, 0, .25)))
    if m == "cabeza": R = _mm(_mm(T_, _rot("z", p["cab"][1])), _rot("y", p["cab"][0])); return mas(mas(to, _mv(T_, (0, 0, 1))), _mv(R, (0, 0, .6)))
    m_, arma = m, m in ("arma", "punta"); m = "abd" if arma else m; l = 0 if m[-1] == "i" else 1; sg = 1 - 2 * l; br = m[0] == "a" or m[0] == "b"; f, a = p[("b" if br else "p") + m[-1]]; M = _mm(_mm(T_ if br else B, _rot("y", -f)), _rot("x", a * sg)); c = mas(mas(to if br else o, _mv(T_ if br else B, (0, sg * (1.5 if br else .5), .5 if br else -1))), _mv(M, (0, 0, -.5 if br else -1)))
    if arma: return mas(c, _mv(_mm(M, _rot("y", -p["cod"][l])), mas((.05, 0, -1.0), _mv(_rot("y", 145), (0, 0, 5.4 if m_ == "punta" else 3.5)))))
    if m[:2] == "ab": return mas(c, _mv(_mm(M, _rot("y", -p["cod"][l])), (0, 0, -1.18)))
    if m[:2] == "pp": return mas(c, _mv(_mm(M, _rot("y", p["rod"][l])), (.2, 0, -.95)))
    return c


class _Pelea:
    """Dos rivales. ataca() monta el golpe entero: impulso, contacto exacto, recorrido, reacción, luz, temblor, pausa y sonido."""
    def __init__(s, a, b, lugar, armas=None):
        s.armas = armas or {}; s.id = (a, b); s.P = {k: PALETAS[LUCHADORES[k]["paleta"]] for k in (a, b)}; s.po = {a: [], b: []}; s.c, s.sa, s.pa = [], [], []; s.lu = LUGARES[lugar]
    def medio(s, t):
        """x del centro de la pelea en un instante: la cámara lo sigue para que nadie se salga."""
        def x(q):
            k = sorted(s.po[q], key=lambda k: k[0]); a = max((i for i, v in enumerate(k) if v[0] <= t), default=0); b = min(a + 1, len(k) - 1); u = 0 if a == b else (t - k[a][0]) / (k[b][0] - k[a][0]); return k[a][1]["pos"][0] * (1 - u) + k[b][1]["pos"][0] * u
        return (x(s.id[0]) + x(s.id[1])) / 2
    def plano(s, t0, t1, dx, y, z, alto, fov=40, dx1=None, y1=None, z1=None, alto1=None):
        """Plano que corta en t0 y acompaña a los dos hasta t1. dx, y, z = cámara respecto al centro."""
        n = max(1, round((t1 - t0) / .42)); L = []; v = lambda a, b, u: a + ((a if b is None else b) - a) * u
        for i in range(n + 1): u = i / n; t = t0 + (t1 - .012 - t0) * u; m = s.medio(t); L.append([round(t, 3), (m + v(dx, dx1, u), v(y, y1, u), v(z, z1, u)), (m, 0, v(alto, alto1, u)), fov, "corte" if i == 0 else ""])
        return L
    def cruza(s, t, n, antes=None, z=None, **k):
        """Las dos armas se cortan en el centro en el instante t. Devuelve la altura del cruce."""
        for q, sg in zip(s.id, (1, -1)):
            C = {**ART[n], **{a: list(v) if isinstance(v, tuple) else v for a, v in k.items()}, "giro": 0 if sg > 0 else 180}; C["pos"] = (0, 0, z or C["pos"][2]); F0 = punto(C, "arma"); s._corta(q, t); s._pon(q, t, {**C, "pos": (-F0[0], -F0[1], C["pos"][2])})
        return F0[2]
    def apoya_armas(s, clavadas=()):
        """Ningún arma atraviesa el suelo: el brazo sube o se echa atrás hasta que la punta lo roza."""
        for q in s.id:
            for t, p in s.po[q] if s.armas.get(q) else []:
                fondo = -.55 if any(abs(t - c) < .02 for c in clavadas) else .04  # clavada: solo se hunde la cabeza
                p["bd"] = list(p["bd"]); p["cod"] = list(p["cod"]); paso = -3 if p["bd"][0] < 10 else 3
                for _ in range(45):
                    if punto(p, "punta")[2] >= fondo: break
                    p["bd"][0] += paso
    def otro(s, q): return s.id[1] if q == s.id[0] else s.id[0]
    def _pon(s, q, t, p, auto=False):
        """auto = recuperación automática: desaparece si otra acción empieza antes de que llegue."""
        s.po[q] = [k for k in s.po[q] if abs(k[0] - t) > .004] + [[t, p]]; s.auto = getattr(s, "auto", {a: set() for a in s.id}); s.auto[q].discard(round(t, 4)); auto and s.auto[q].add(round(t, 4))
    def _corta(s, q, t):
        """Quita las recuperaciones de q que caerían desde poco antes de t en adelante."""
        A = getattr(s, "auto", {q: set()})[q]; s.po[q] = [k for k in s.po[q] if not (round(k[0], 4) in A and k[0] > t - .10)]
    def pose(s, q, t, n, x, z=None, giro=0, **k): b = ART[n]; s._corta(q, t); s._pon(q, t, {**b, "pos": (x, k.pop("y", 0), b["pos"][2] if z is None else z), "giro": giro, **{a: list(v) if isinstance(v, tuple) else v for a, v in k.items()}})
    def capa(s, q, tipo, **k): s.c.append(dict(tipo=tipo, paleta=s.P[q], **k))
    def ultima(s, q, t): return max((k for k in s.po[q] if k[0] <= t + .004), key=lambda k: k[0])[1]
    def golpe(s, t, q, pos, f=.5, marco=False, **k):
        pos = (pos[0], pos[2] if len(pos) > 2 else -.7, pos[1]); s.capa(q, "destello", t=t, pos=pos, fuerza=f, dura=.30 + .35 * f, **k); s.capa(q, "chispas", t=t, pos=pos, n=int(60 + 190 * f), vel=11 + 14 * f, vida=.30 + .5 * f); s.capa(q, "onda", t=t, pos=(pos[0], .3, pos[2]), radio=1.4 + 4.0 * f, dura=.22 + .22 * f, vertical="frente", ancho=.55, vol=.6); s.sa.append([t, .20 + .55 * f, .20 + .32 * f]); s.pa.append([t + .008, .055 + .075 * min(1.2, f)])
        if f >= .7: s.capa(q, "lineas", t=t, pos=pos, dura=.30, fuerza=min(1.2, f))
        if marco: s.capa(q, "marco", t=t + .010, pos=pos, dura=.012)
    def ataca(s, t, q, tipo, f=.6, bloquea=False, empuje=None, reaccion=None, marco=False, z=None, sigue=True, prepara=.20, y=0):
        """q golpea en el instante t a su rival, esté donde esté. Devuelve la x en la que acaba el rival."""
        v = s.otro(q); s._corta(q, t - prepara); s._corta(v, t); P = s.ultima(v, t); pre, con, miembro, zona = ATAQUES[tipo]; miembro = "arma" if s.armas.get(q) and tipo in ("barrido", "tajo_alto") else miembro; ant = s.ultima(q, t); sg = 1 if P["pos"][0] >= ant["pos"][0] else -1; gi = 0 if sg > 0 else 180; aire = P["pos"][2] > 4.2
        if bloquea: P = {**ART["bloqueo"], "pos": P["pos"], "giro": P["giro"]}; s._pon(v, t - .06, P)
        s._pon(v, t, P); ob = punto(P, zona) if not bloquea else [(a + b_) / 2 for a, b_ in zip(punto(P, "abi"), punto(P, "abd"))]; ob[0] -= sg * (.40 if bloquea else .62 if zona == "cabeza" else .56); C = {k: (list(w) if isinstance(w, list) else w) for k, w in con.items()}; C["giro"] = gi; h = C["pos"][2] if not aire else P["pos"][2] + (.3 if tipo != "martillo" else 1.5); C["pos"] = (0, y, h); eje = "bd" if miembro == "arma" else ("b" if miembro[0] == "a" else "p") + miembro[-1]
        for _ in range(14):  # apunta: sube o baja el brazo (y un poco el cuerpo) hasta la altura del blanco
            e = ob[2] - punto(C, miembro)[2]; C[eje][0] = max(20, min(172, C[eje][0] + e * 13)); C["pos"] = (0, y, C["pos"][2] + e * (.10 if not aire else .5))
        F0 = punto(C, miembro); x = ob[0] - F0[0] + sg * (-.16 if tipo == "rodillazo" else .10); y = y + max(-1.6, min(1.6, ob[1] - F0[1])); C["pos"] = (x, y, C["pos"][2]); A = {**{k: (list(w) if isinstance(w, list) else w) for k, w in pre.items()}, "giro": gi}; A["pos"] = (x - sg * (1.25 + .4 * f), y, pre["pos"][2] if not aire else C["pos"][2] + (.2 if tipo != "gancho" else -1.2)); s._pon(q, t - .085, A)
        if t - prepara > max(k[0] for k in s.po[q] if k[0] < t - .09) + .03: s._pon(q, t - prepara, {**A, "tor": A["tor"] * .55, "pos": (A["pos"][0] - sg * .1, y, A["pos"][2])})
        s._pon(q, t, C); D = {**C, "tor": C["tor"] * 1.22, "incl": C["incl"] + (7 if tipo != "gancho" else -8), "pos": (x + sg * (.06 if tipo == "rodillazo" else .38), y, C["pos"][2] + (.45 if tipo == "gancho" else 1.0 if tipo == "martillo" else 0))}; s._pon(q, t + .055, D)
        if sigue: s._pon(q, t + .26, {**ART["guardia"], "giro": gi, "pos": (x + sg * .1, y * .5, 2.66 if not aire else C["pos"][2])}, True)
        empuje = empuje if empuje is not None else (.5 if bloquea else .9 + 1.9 * f); n = reaccion or ("bloqueo" if bloquea else "encaja_cuerpo" if zona == "torso" else "encaja_arriba" if tipo == "gancho" else "encaja_cara_i" if tipo == "directo_i" else "encaja_cara"); R = ART[n]; px, py, pz = P["pos"]; hz = R["pos"][2] if not aire else pz
        s._pon(v, t + .042, {**R, "giro": P["giro"], "pos": (px + sg * (.62 if tipo == "rodillazo" else .32), py, hz)}); reaccion == "lanzado" or s._pon(v, t + .20, {**R, "giro": P["giro"], "incl": R["incl"] * .8, "pos": (px + sg * empuje, py, hz)}, True)
        if sigue: s._pon(v, t + .40, {**ART["guardia"], "giro": P["giro"], "pos": (px + sg * (empuje + .15), py, 2.66 if not aire else pz)}, True)
        K = punto(C, miembro); s.golpe(t, q, (K[0] + sg * .1, K[2], K[1] - .55), f, marco); s.capa(q, "rastro", t=[t - .10, t + .07], de=[q, dict(arma="abd").get(miembro, miembro)], ancho=.42 + .25 * f, **(dict(punto=[2.057, 0, -3.867]) if miembro == "arma" else {}))
        if not aire and empuje > 1.2 and not bloquea: s.capa(v, "humo", t=t + .05, pos=(px + sg * .5, 0, 0), radio=2.2, n=9, dura=.8, color=s.lu["humo"], vol=.3)
        return px + sg * (empuje + (.15 if sigue else 0))
    def suelo(s, t, q, x, f=1.0): s.golpe(t, q, (x, .6), f, True, sin_contacto=True); s.capa(q, "suelo_roto", t=t, pos=(x, 0, 0), radio=8 * f, fin=t + 3.2); s.capa(q, "escombros", t=t, pos=(x, 0, 0), n=int(44 * f), vel=15 * f); s.capa(q, "onda", t=t, pos=(x, 0, .15), radio=20 * f, dura=.8); s.capa(q, "humo", t=t, pos=(x, 0, 0), radio=8 * f, n=int(34 * f), dura=1.9, color=s.lu["humo"])
    def fin(s, d, cam, final="ninguno", t=None):
        for q in s.id: s.capa(q, "aura", t=[.25, d - .7], pos=(0, 0, 0), sigue=q, escala=.70, alfa=.26, vol=.7)
        if final != "ninguno": s.c.append(dict(tipo="fondo", clase=final, t=t or [d * .45, d * .75]))
        s.c.append(dict(tipo="polvo", t=[0, d], n=120)); s.c.append(dict(tipo="niebla", t=[-2, d + 2], n=30, zona=[44, 16], alto=1.3, densidad=.55, pos=[0, 16, 0], color=s.lu["humo"])); return dict(duracion=d, estilo="anime", lugar=s.lu, actores=[dict(id=q, arma=s.armas.get(q, False), aspecto=LUCHADORES[q]["aspecto"], poses=sorted(s.po[q], key=lambda k: k[0])) for q in s.id], capas=s.c, camara=cam, sacudidas=s.sa, pausas=s.pa)


def duelo_salar(p, final):
    """Jara contra Ónix al atardecer: choque, intercambio a puñetazos, lanzamiento, pulso de rayos y estallido."""
    A, B = "jara", "onix"; d = _Pelea(A, B, "salar"); a, b = lambda t, n, x, z=None, **k: d.pose(A, t, n, x, z, k.pop("giro", 0), **k), lambda t, n, x, z=None, **k: d.pose(B, t, n, x, z, k.pop("giro", 180), **k)
    for f, sg in ((a, -1), (b, 1)): f(0, "guardia", sg * 9); f(.55, "guardia", sg * 9, 2.56); f(.80, "rodilla", sg * 9.3, 2.1); f(1.02, "carrera", sg * 4.8)
    for q in (A, B): d.capa(q, "estela", t=[.82, 1.18], sigue=q, vol=.8)
    # los dos lanzan el mismo directo: puño contra puño
    for q, sg in ((A, 1), (B, -1)): pre, con, *_ = ATAQUES["directo"]; g_ = 0 if sg > 0 else 180; C = {**con, "giro": g_, "pos": (0, 0, con["pos"][2])}; F0 = punto(C, "abd"); x, y_ = -F0[0] - sg * .30, -F0[1]; d._pon(q, 1.13, {**pre, "giro": g_, "pos": (x - sg * 1.9, y_, 2.6)}); d._pon(q, 1.22, {**C, "pos": (x, y_, con["pos"][2])}); d._pon(q, 1.40, {**C, "incl": 29, "pos": (x + sg * .06, y_, 2.44)}); d._pon(q, 1.58, {**ART["guardia"], "giro": g_, "pos": (x - sg * .5, 0, 2.66)}); d.capa(q, "rastro", t=[1.10, 1.28], de=[q, "abd"], ancho=.7)
    d.golpe(1.22, A, (0, F0[2]), 1.0, True); d.capa(B, "onda", t=1.24, pos=(0, 0, .15), radio=15, dura=.7); d.capa(B, "humo", t=1.24, pos=(0, 0, 0), radio=6, n=20, dura=1.3, color=d.lu["humo"])
    d.ataca(1.86, A, "directo_i", .45); d.ataca(2.16, A, "directo", .7, empuje=1.5)
    d.ataca(2.62, B, "croche", .7, empuje=1.4); d.ataca(2.96, B, "cuerpo", .6, empuje=1.0); d.ataca(3.30, B, "directo", .5, bloquea=True)
    d.ataca(3.70, A, "patada", .75, empuje=1.7); xb = d.ataca(4.16, A, "gancho", 1.05, empuje=.8, marco=True, sigue=False)
    b(4.52, "lanzado", xb + 2.2, 12.4); b(4.76, "lanzado", xb + 2.8, 13.0, incl=-84); d.capa(A, "estela", t=[4.18, 4.6], sigue=B, vol=.6); a(4.36, "rodilla", xb - 2.0, 2.1); a(4.66, "flotar", xb + .4, 14.0, bi=(150, 10), bd=(150, 10)); d.capa(A, "estela", t=[4.40, 4.9], sigue=A)
    d.ataca(4.94, A, "martillo", 1.0, empuje=.5, reaccion="lanzado", sigue=False, marco=True); xs = xb + 5.6; b(5.12, "tumbado", xs, 1.0, giro=180); d.suelo(5.12, B, xs, 1.15); b(5.6, "tumbado", xs + .3, 1.0); a(5.3, "flotar", xb - 2.0, 11.0); a(5.66, "rodilla", -7.8); a(6.1, "guardia", -8)
    b(6.02, "rodilla", xs); b(6.24, "gritar", xs, 2.9); d.capa(B, "destello", t=6.24, pos=(xs, -1, 3), fuerza=.75, dura=.6, sin_contacto=True); d.capa(B, "onda", t=6.24, pos=(xs, 0, .15), radio=14, dura=.8); d.capa(B, "levitar", t=[6.0, 9.0], pos=(xs, 0, 0), n=16, radio=5); b(6.62, "guardia", 8.2)
    a(6.95, "reunir", -8.1); b(6.95, "reunir", 8.3)
    for q, sg in ((A, -1), (B, 1)): d.capa(q, "esfera", t=[6.45, 7.12], pos=(sg * 9.2, -1.7, 2.5), radio=.85); d.capa(q, "absorber", t=[6.40, 7.05], pos=(sg * 9.2, -1.7, 2.5), n=220, vol=.7)
    T, F = 7.16, 8.96; m = [[T, 0], [7.7, .6], [8.1, 2.6], [8.5, -2.4], [8.8, -.4], [F, 0]]
    for f, sg in ((a, -1), (b, 1)): f(T - .06, "reunir", sg * 8.4, 2.4); f(T, "palma", sg * 7.6); f(8.1, "palma", sg * (7.6 + .5 * sg), incl=16 - 8 * sg); f(8.5, "palma", sg * (7.6 - .5 * sg), incl=16 + 8 * sg); f(F, "palma", sg * 7.8)
    d.capa(A, "haz", t=[T, F], pos=(-4.9, 0, 3.35), radio=.72, largo=[[t, 4.9 + x] for t, x in m]); d.capa(B, "haz", t=[T, F], pos=(4.9, 0, 3.35), radio=.72, largo=[[t, 4.9 - x] for t, x in m], sentido=-1); d.golpe(T + .05, A, (0, 3.4), .8, sin_contacto=True); d.c.append(dict(tipo="mundo", t=[6.3, 7.2, 9.7, 10.8]))
    d.capa(A, "esfera", t=[T + .05, F + .02], pos=(0, -.2, 3.35), radio=2.5, mueve=m); d.capa(B, "rayos", t=[T + .1, F], pos=(0, 0, 3.35), n=5, largo=6); d.capa(B, "foco", t=[T, F + .5], pos=(0, -3, 4), fuerza=3.5); d.capa(A, "chispas", t=7.7, pos=(0, -.4, 3.4), n=160, vel=16, vida=.9); d.capa(B, "chispas", t=8.3, pos=(0, -.4, 3.4), n=160, vel=16, vida=.9); d.sa.append([T, .16, 3.4])
    d.suelo(F, A, 0, 1.7); d.capa(B, "columna", t=[F, F + 1.1], pos=(0, 0, 0), radio=2.3, alto=60); d.capa(A, "copos", t=[F, F + 1.5], pos=(0, 0, 1), n=900, radio=9, sube=3)
    for f, sg in ((a, -1), (b, 1)): f(9.22, "lanzado", sg * 12.0, 4.4, incl=-56); f(9.62, "rodilla", sg * 14.2); f(10.2, "rodilla", sg * 14.4, 1.82); f(10.9, "guardia", sg * 14.2)
    C = [[0, (-3, -26, 1.7), (-1, 0, 4.0), 34, "corte"], [.8, (0, -22, 1.4), (0, 0, 3.6), 34, ""], [1.21, (0, -13, 1.9), (0, 0, 3.1), 40, ""], [1.215, (0, -6.6, 3.0), (0, 0, 3.3), 40, "corte"], [1.44, (.2, -7.4, 3.0), (0, 0, 3.2), 40, ""]]
    C += d.plano(1.45, 2.40, -2.6, -9.4, 1.9, 3.1, 42, dx1=1.4) + d.plano(2.41, 3.12, 5.6, -8.0, 3.6, 2.9, 42, dx1=4.2) + d.plano(3.13, 3.92, -1.0, -10.2, 1.0, 3.2, 42, dx1=1.0) + d.plano(3.93, 4.34, .6, -7.6, .9, 3.6, 46, alto1=4.6)
    C += [[4.35, (xb - 1.0, -15.0, 3.4), (xb, 0, 8.6), 48, "corte"], [4.80, (xb + 1.2, -13.5, 11.6), (xb + 1.4, 0, 13.2), 46, ""], [4.98, (xb + 2.4, -13.0, 11.8), (xb + 2.4, 0, 13.0), 46, ""], [5.05, (xs + .4, -7.5, 19.0), (xs, 0, .6), 48, "corte"], [5.62, (xs + 1.4, -9.0, 22.0), (xs, 0, .6), 50, ""], [5.63, (xs + 5.0, -11.5, 1.6), (xs - 1.6, 0, 3.0), 42, "corte"], [6.40, (xs + 4.0, -10.6, 1.5), (xs - 1.0, 0, 3.0), 41, ""],
        [6.41, (-15.0, -7.4, 3.0), (0, .5, 3.2), 40, "corte"], [7.10, (-13.2, -6.8, 2.3), (0, .5, 3.1), 38, ""], [7.11, (0, -23, 3.4), (0, 0, 3.9), 42, "corte"], [8.05, (-2.4, -18.5, 2.2), (0, 0, 3.7), 42, ""], [8.06, (6.0, -9.5, 2.6), (1.0, 0, 3.3), 44, "corte"], [8.90, (4.0, -9.0, 2.2), (0, 0, 3.4), 44, ""], [8.93, (.4, -26, 4.0), (0, 0, 6.0), 50, "corte"], [9.5, (.4, -34, 5.4), (0, 0, 7.4), 50, ""], [11.5, (0, -30, 2.6), (0, 0, 4.6), 44, ""]]
    return d.fin(11.5, C, final)


def duelo_geoda(p, final):
    """Ónix con maza de geoda contra Sable con espadón en una cantera de cuarzo: metal contra metal, vetas que brotan y un corte final."""
    A, B = "onix", "sable"; d = _Pelea(A, B, "cantera", {"onix": "maza", "sable": "espadon"}); H = PALETAS["ambar"]; a, b = lambda t, n, x, z=None, **k: d.pose(A, t, n, x, z, k.pop("giro", 0), **k), lambda t, n, x, z=None, **k: d.pose(B, t, n, x, z, k.pop("giro", 180), **k); veta = lambda tipo, **k: d.c.append(dict(tipo=tipo, paleta=H, **k)); arr = dict(bd=(-34, 16), cod=(30, 6))
    # se acercan en círculo, arrastrando las armas por la piedra
    for f, sg, y in ((a, -1, -1.4), (b, 1, 1.4)): f(0, "paso_i", sg * 8.2, y=y, **arr); f(.44, "paso_d", sg * 6.8, y=y * .8, **arr); f(.88, "paso_i", sg * 5.4, y=y * .5, **arr); f(1.24, "rodilla", sg * 4.7, 2.2, y=0, bd=(-52, 26), cod=(60, 20))
    for q, x in ((A, -7.4), (B, 7.4)): d.capa(q, "chispas", t=.30, pos=(x, -.2, .2), n=34, vel=6, vida=.6); d.capa(q, "chispas", t=.86, pos=(x * .78, -.2, .2), n=34, vel=6, vida=.6)
    # metal contra metal, dos veces, y pulso de fuerza
    for f, sg in ((a, -1), (b, 1)): f(1.40, "tajo", sg * 4.6, tor=-60, bd=(60, 92), cod=(60, 50))
    z1 = d.cruza(1.50, "tajo", tor=40, bd=(86, 34), cod=(30, 8)); d.cruza(1.60, "tajo", tor=44, bd=(88, 34), cod=(30, 6), incl=20)
    for f, sg in ((a, -1), (b, 1)): f(1.84, "tajo", sg * 5.0, tor=-40, bd=(120, 30), cod=(60, 70), incl=-6)
    z2 = d.cruza(1.98, "tajo", tor=26, bd=(92, 22), cod=(40, 6), incl=24); d.cruza(2.50, "tajo", z=2.35, tor=30, bd=(94, 24), cod=(40, 12), incl=30)
    d.golpe(1.50, A, (0, z1), .9, True, sin_contacto=True); d.golpe(1.98, B, (0, z2), .8, sin_contacto=True); d.capa(B, "chispas", t=2.2, pos=(0, -.5, z2), n=120, vel=10, vida=.6); d.sa.append([2.0, .12, .7])
    d.ataca(2.86, A, "patada", .7, empuje=2.4, sigue=True); d.ataca(3.40, A, "barrido", .85, empuje=1.6); d.ataca(3.92, B, "tajo_alto", .8, bloquea=True)
    # clava la maza: las vetas corren por el suelo hacia el rival
    x = d.ultima(B, 4.3)["pos"][0]; xa = d.ultima(A, 4.3)["pos"][0]; a(4.44, "tajo_alto" if "tajo_alto" in ART else "gritar", xa - 1.2, 3.0, bd=(170, 6), bi=(150, 24), cod=(60, 50), incl=-18); a(4.60, "palma", xa - .8, 2.1, incl=46, tor=10, bd=(58, 10), bi=(66, 20), cod=(20, 4), rod=(80, 60)); d.golpe(4.60, A, (xa + 1.6, .5), .85, sin_contacto=True); veta("suelo_roto", t=4.60, pos=(xa + 1.6, 0, 0), radio=8, fin=7.4)
    n_ = 4; [veta("cristales", t=4.66 + .09 * i, pos=(xa + 2.6 + (x - xa - 1.6) * i / (n_ - 1), .5 - .3 * (i % 2), 0), radio=1.3 + .55 * i, n=10 + 4 * i, alto=2.2 + 1.5 * i, rompe=5.86, sentido=.35) for i in range(n_)]
    b(4.86, "guardia", x + .2); b(4.98, "flotar", x + 1.8, 5.4, incl=-20); b(5.30, "flotar", x + 1.2, 7.6, y=-1.2, bd=(150, 40), bi=(120, 30), cod=(40, 40), tor=-40); a(5.2, "guardia", xa - .8); b(5.70, "flotar", x - .8, 6.2, y=-1.4, tor=-66, bd=(70, 90), cod=(50, 40)); b(5.86, "tajo", x - 1.8, 3.4, y=-1.0, tor=64, bd=(84, 34), cod=(30, 6), incl=30); d.capa(B, "estela", t=[5.5, 5.9], sigue=B); d.capa(B, "tajo", t=5.80, pos=(x - 2.4, -1.4, 3.2), radio=5.0, angulo=84, dura=.5)
    K = punto(d.ultima(B, 5.86), "arma"); d.golpe(5.86, B, (K[0], max(1.2, K[2]), K[1] - .4), 1.0, True, sin_contacto=True); veta("chispas", t=5.86, pos=(x - 1, 0, 3), n=320, vel=24, vida=1.1); b(6.16, "guardia", x - 2.6); a(5.9, "bloqueo", xa - .8); a(6.1, "bloqueo", xa - 2.0)
    d.ataca(6.52, B, "cuerpo", .7, empuje=.8); d.ataca(6.98, B, "barrido", 1.25, empuje=3.6, reaccion="encaja_cuerpo", marco=True, sigue=False); m = d.ultima(A, 7.3)["pos"][0]
    d.suelo(7.02, B, m + 2.0, 1.3); d.capa(B, "escombros", t=7.02, pos=(m + 2, 0, 0), n=16, vel=18, tam=4.4); a(7.7, "rodilla", m - .5); b(7.5, "tajo", m + 5.6, tor=30, bd=(36, 60), cod=(20, 10)); b(8.2, "quieto", m + 5.8, bd=(-30, 14)); a(8.7, "rodilla", m - .6, 1.8)
    C = [[0, (-9.4, -7.0, .9), (-3.2, 0, 2.2), 46, "corte"], [.62, (-8.4, -7.2, .9), (-2.0, 0, 2.4), 46, ""], [.63, (0, -13.5, 1.4), (0, 0, 2.8), 44, "corte"], [1.44, (0, -10.6, 1.8), (0, 0, 3.0), 44, ""], [1.45, (.6, -6.8, 3.6), (0, 0, 3.4), 46, "corte"], [1.90, (-.4, -7.2, 3.4), (0, 0, 3.4), 46, ""], [1.91, (-5.4, -7.0, 2.0), (.2, 0, 3.4), 44, "corte"], [2.62, (-4.4, -6.6, 2.0), (.2, 0, 3.3), 42, ""]] + d.plano(2.63, 3.16, 2.4, -9.4, 1.4, 3.0, 44) + d.plano(3.17, 3.74, -2.0, -10.4, 2.6, 2.9, 45) + d.plano(3.75, 4.22, 3.2, -9.8, 1.2, 3.2, 45)
    C += [[4.23, (xa - 5.0, -6.4, 1.1), (xa + 2.0, 0, 2.8), 46, "corte"], [4.66, (xa - 4.4, -6.8, 1.2), (xa + 3.0, 0, 2.6), 47, ""], [4.67, ((xa + x) / 2, -14.5, 2.0), ((xa + x) / 2 + 1.0, 0, 4.2), 48, "corte"], [5.40, ((xa + x) / 2 + .6, -14.0, 3.0), ((xa + x) / 2 + 1.6, 0, 5.2), 48, ""], [5.41, (x + 5.0, -9.4, 7.2), (x - 1.4, 0, 4.6), 50, "corte"], [5.90, (x + 3.4, -9.4, 4.8), (x - 2.4, 0, 3.2), 48, ""], [6.26, (x + 2.0, -10.4, 3.2), (x - 3.6, 0, 3.0), 46, ""]] + d.plano(6.27, 6.80, 2.4, -8.8, 1.6, 2.9, 43) + d.plano(6.81, 7.10, -1.4, -9.0, 1.0, 3.0, 47)
    C += [[7.11, (m + 2.6, -8.5, 17.0), (m + 2.0, 0, .5), 50, "corte"], [7.62, (m + 3.0, -10.0, 19.5), (m + 2.2, 0, .5), 52, ""], [7.63, (m + 8.6, -9.0, 1.8), (m + 1.8, 0, 2.8), 44, "corte"], [9.0, (m + 8.0, -10.5, 1.7), (m + 2.2, 0, 2.9), 44, ""]]; d.c.append(dict(tipo="caen", t=[0, 9.2], textura="estrella", n=70, tam=.16, cae=-.5, viento=.5, brilla=1.0, zona=[18, 8, 10], pos=[(xa + x) / 2 - 2, -1, 0], color=[1, .72, .35])); d.apoya_armas(clavadas=(4.60,)); return d.fin(9.0, C, "ninguno")


def duelo_marea(p, final):
    """Coral contra Sable de noche: ráfagas rápidas, combate en el aire, contraataque con cortes y último cruce."""
    A, B = "coral", "sable"; d = _Pelea(A, B, "marea"); a, b = lambda t, n, x, z=None, **k: d.pose(A, t, n, x, z, k.pop("giro", 0), **k), lambda t, n, x, z=None, **k: d.pose(B, t, n, x, z, k.pop("giro", 180), **k)
    b(0, "quieto", 3.4); a(0, "paso_i", -7.6); a(.36, "paso_d", -6.0); a(.72, "paso_i", -4.4); b(.80, "quieto", 3.4, cab=(10, 0)); a(.96, "carrera", -1.8); d.capa(A, "estela", t=[.80, 1.2], sigue=A, n=6); b(1.08, "guardia", 3.5)
    d.ataca(1.22, A, "directo", .7, bloquea=True, marco=True); d.ataca(1.58, A, "directo_i", .4, bloquea=True); d.ataca(1.90, B, "rodillazo", .65, empuje=.7); d.ataca(2.24, B, "croche", .7, empuje=1.0); xa = d.ataca(2.62, B, "gancho", .95, empuje=1.0, marco=True, sigue=False)
    # sube tras él y lo encadena en el aire
    a(2.92, "lanzado", xa - 1.4, 9.4, incl=-50); b(2.80, "rodilla", xa + 2.6, 2.1); b(3.04, "carrera", xa + 1.4, 9.0, incl=20); d.capa(B, "estela", t=[2.82, 3.2], sigue=B, n=6); a(3.10, "flotar", xa - 1.6, 10.6, incl=-20)
    d.ataca(3.26, B, "directo", .6, empuje=1.4, z=1); d.ataca(3.62, B, "directo_i", .6, empuje=1.4); d.ataca(4.02, A, "croche", .75, empuje=1.2); d.ataca(4.40, A, "patada", .8, empuje=1.4); u = d.ultima(A, 4.8)["pos"]
    b(4.66, "encaja_cuerpo", u[0] + 3.6, u[2] + .4); a(4.72, "flotar", u[0] + 1.5, u[2] + 2.6, bi=(150, 10), bd=(150, 10)); d.ataca(5.00, A, "martillo", 1.05, empuje=.4, reaccion="lanzado", sigue=False, marco=True); xs = u[0] + 6.4; b(5.18, "tumbado", xs, 1.0); d.suelo(5.18, A, xs, 1.15); d.capa(A, "estela", t=[5.01, 5.2], sigue=B)
    b(5.6, "tumbado", xs + .5, 1.0); a(5.34, "flotar", u[0] + 1.6, u[2] + 1.0); a(5.78, "rodilla", -5.6); a(6.05, "guardia", -5.8); b(5.96, "rodilla", xs + .3); b(6.16, "desenvainar", xs + .3)
    for i, (t, g_) in enumerate(((6.30, 24), (6.52, -40), (6.74, 66))): b(t, "tajo", xs - .2, tor=50 if i % 2 == 0 else -50, bd=(84, 82 if i % 2 == 0 else -30)); d.capa(B, "tajo", t=t, pos=(xs - 2.2, -.8, 3.4), radio=2.8, angulo=g_, dura=.6, viaja=(-15, .4))
    a(6.40, "rodilla", -5.4, 1.9); a(6.58, "carrera", -2.4, 2.3, y=-1.6); a(6.78, "carrera", .6, 5.6, y=-1.0); a(6.92, "flotar", xs - 5.0, 6.6); d.capa(A, "estela", t=[6.44, 7.1], sigue=A, n=6); b(6.96, "guardia", xs)
    a(7.02, "carrera", xs - 3.6, 3.4); d.ataca(7.18, A, "cuerpo", .8, empuje=.8); d.ataca(7.48, A, "directo", .7, empuje=.8); x2 = d.ataca(7.84, A, "gancho", 1.2, empuje=1.2, marco=True, sigue=False); d.capa(A, "rayos", t=[7.84, 8.5], pos=(0, 0, 5), n=5, largo=5, sigue=A); d.capa(A, "columna", t=[7.84, 8.6], pos=(x2 - 1, .6, 0), radio=1.1, alto=50)
    b(8.24, "lanzado", x2 + 3.0, 9.4); b(8.66, "tumbado", x2 + 6.5, 1.0); d.capa(B, "humo", t=8.64, pos=(x2 + 6.5, 0, 0), radio=5, n=22, dura=1.6, color=d.lu["humo"]); d.sa.append([8.66, .3, .4]); a(8.2, "gancho" if "gancho" in ART else "flotar", x2 - 1.4, 5.2); a(8.62, "rodilla", x2 - 3.0); a(9.1, "guardia", x2 - 4.6)
    b(9.2, "rodilla", x2 + 6.4); b(9.55, "guardia", x2 + 6.2); a(9.55, "guardia", x2 - 4.8); c = x2 + .7
    for q, x, sg in ((A, x2 - 4.8, 1), (B, x2 + 6.2, -1)):
        d.capa(q, "destello", t=9.5, pos=(x, -1, 3), fuerza=.45, dura=.6, sin_contacto=True); d.capa(q, "onda", t=9.5, pos=(x, 0, .15), radio=9, dura=.7); g_ = 0 if sg > 0 else 180; pre, con, *_ = ATAQUES["directo"]; C = {**con, "giro": g_, "pos": (0, 0, con["pos"][2])}; F0 = punto(C, "abd"); x0, y_ = c - F0[0] - sg * .30, -F0[1]; d._pon(q, 9.86, {**ART["rodilla"], "giro": g_, "pos": (x - sg * .5, 0, 2.1)}); d._pon(q, 10.06, {**pre, "giro": g_, "pos": (x0 - sg * 2.4, y_, 2.6)}); d._pon(q, 10.16, {**C, "pos": (x0, y_, con["pos"][2])}); d._pon(q, 10.6, {**C, "incl": 29, "pos": (x0 + sg * .06, y_, 2.45)}); d.capa(q, "estela", t=[9.88, 10.18], sigue=q, n=6); d.capa(q, "rastro", t=[10.02, 10.22], de=[q, "abd"], ancho=.7)
    d.golpe(10.16, B, (c, F0[2]), 1.5, True); d.capa(A, "columna", t=[10.16, 11.1], pos=(c, 0, 0), radio=1.8, alto=60); d.capa(B, "onda", t=10.18, pos=(c, 0, .15), radio=30, dura=1.0); d.capa(A, "escombros", t=10.16, pos=(c, 0, 0), n=40, vel=16)
    C = [[0, (-8.5, -13.0, 1.6), (-1.6, 0, 3.0), 40, "corte"], [.95, (-1.0, -12.0, 1.6), (.6, 0, 2.9), 40, ""], [1.16, (3.0, -7.6, 2.8), (2.4, 0, 3.1), 42, "corte"], [1.44, (3.4, -8.2, 2.8), (2.6, 0, 3.1), 42, ""]] + d.plano(1.45, 2.10, -3.0, -9.0, 1.5, 3.0, 42, dx1=-1.2) + d.plano(2.11, 2.52, 4.4, -8.2, 3.4, 3.0, 42) + d.plano(2.53, 2.84, -.8, -8.0, .9, 3.8, 46)
    C += [[2.85, (xa + 1.0, -16.0, 3.0), (xa, 0, 7.6), 48, "corte"], [3.18, (xa, -13.5, 8.4), (xa - .6, 0, 10.2), 44, ""]] + [[t, (d.medio(t) + a_, y, u[2] + z), (d.medio(t), 0, u[2] + .3), 44, k] for t, a_, y, z, k in ((3.19, 2.6, -9.6, 1.6, "corte"), (3.60, 1.6, -9.2, .6, ""), (3.88, .6, -9.4, 0, ""), (3.89, -3.4, -8.6, -1.6, "corte"), (4.36, -2.0, -9.2, -.8, ""), (4.78, -1.0, -10.5, .2, ""))]
    C += [[4.79, (u[0] + 5.6, -11.0, u[2] - 2.0), (u[0] + 2.8, 0, u[2] + 1.2), 46, "corte"], [5.08, (u[0] + 5.0, -11.5, u[2] - 1.6), (u[0] + 3.2, 0, u[2] + .4), 46, ""], [5.10, (xs + .3, -7.0, 18.0), (xs, 0, .6), 48, "corte"], [5.60, (xs + 1.2, -8.6, 21.0), (xs, 0, .6), 50, ""], [5.61, (xs - 9.0, -14.0, 2.0), (xs - 6.0, 0, 3.0), 44, "corte"], [6.20, (xs - 7.0, -15.5, 2.0), (xs - 5.4, 0, 3.2), 46, ""],
        [6.21, (xs + 3.4, -9.0, 2.6), (xs - 2.6, 0, 3.2), 44, "corte"], [6.70, (xs + 2.8, -9.6, 2.6), (xs - 3.0, 0, 3.6), 45, ""], [6.71, (xs - 8.0, -10.5, 2.0), (xs - 3.4, 0, 4.4), 46, "corte"], [7.10, (xs - 3.8, -10.0, 1.8), (xs - 1.4, 0, 3.4), 44, ""]] + d.plano(7.11, 7.70, 3.6, -8.4, 2.4, 3.0, 42, dx1=2.0) + d.plano(7.71, 8.02, -1.0, -8.0, .8, 3.9, 47) + [[8.03, (x2 - 1.0, -17.0, 2.6), (x2 + .8, 0, 5.6), 48, "corte"], [8.70, (x2 + 3.0, -17.0, 2.6), (x2 + 2.6, 0, 4.4), 48, ""],
        [8.71, (c - 9.5, -8.0, 2.6), (c + 2.0, 0, 3.0), 42, "corte"], [9.5, (c - 8.6, -7.6, 2.2), (c + 2.0, 0, 3.0), 42, ""], [9.51, (c, -21.0, 1.7), (c, 0, 4.4), 44, "corte"], [10.02, (c, -16.0, 1.7), (c, 0, 3.6), 44, ""], [10.10, (c, -7.4, 3.0), (c, 0, 3.3), 42, "corte"], [10.24, (c, -7.8, 3.0), (c, 0, 3.3), 42, ""], [10.25, (c, -20, 2.6), (c, 0, 5.4), 50, "corte"], [11.2, (c, -26, 3.2), (c, 0, 6.8), 50, ""]]
    return d.fin(11.2, C, final if final != "anillado" else "eclipse", [5.6, 8.0])


def invocacion(p, final):
    """Abre un astrolabio a su espalda: suelo que gira, cintas en órbita, glifos y un pulso al cerrarse."""
    F = 6.6
    return dict(duracion=8.4, actores=[dict(id="atacante", poses=[
        [0, _pose("quieto", giro=-90)], [.45, _pose("quieto", giro=-90)], [.80, _pose("agachado", giro=-90, incl=20, pos=(0, 0, 2.6), bi=[-20, 6], bd=[-20, 6], pi=[34, 6], pd=[-14, 6])],
        [1.15, _pose("gritar", giro=-90, pos=(0, 0, 3.7), bi=[30, 82], bd=[30, 82])], [2.2, _pose("flotar", giro=-90, pos=(0, 0, 4.6), bi=[12, 48], bd=[12, 48])], [4.4, _pose("flotar", giro=-96, pos=(0, 0, 5.0), bi=[18, 60], bd=[18, 60])],
        [5.9, _pose("flotar", giro=-86, pos=(0, 0, 4.8), bi=[14, 50], bd=[14, 50])], [6.35, _pose("gritar", giro=-90, pos=(0, 0, 4.9), bi=[150, 40], bd=[150, 40])], [F, _pose("cargar", giro=-90, pos=(0, 0, 2.7), bi=[62, -18], bd=[62, -18])], [7.6, _pose("quieto", giro=-90)]])],
        capas=[
            dict(tipo="polvo", t=[0, 8.4], n=110), dict(tipo="absorber", t=[.4, 1.1], pos=(0, 0, 3), n=260),
            dict(tipo="destello", t=1.15, pos=(0, -.6, 3.4), fuerza=.9, dura=.8), dict(tipo="onda", t=1.15, pos=(0, 0, .15), radio=15, dura=.9),
            dict(tipo="remolino", t=[1.1, 7.0], pos=(0, 0, .05), radio=7.4), dict(tipo="sello", t=[1.35, F], pos=(0, 3.4, 7.4), radio=6.4), dict(tipo="sello", t=[1.2, F], pos=(0, 0, .12), radio=4.6, suelo=True),
            dict(tipo="cintas", t=[1.5, F + .1], pos=(0, 0, 0), radio=6.4, n=3, alto=4.2), dict(tipo="glifos", t=[1.7, F], pos=(0, 1.0, 1.2), radio=6.8, n=30, alto=5.6), dict(tipo="destellos4", t=[1.5, F], pos=(0, 3.3, 7.4), radio=6.4, n=30, cintas=3, alto=4.2, orbita=6.4),
            dict(tipo="foco", t=[1.1, 7.4], pos=(0, -3.4, 4.6), fuerza=2.2), dict(tipo="copos", t=[1.3, 6.8], pos=(0, 0, .4), n=1100, radio=6, sube=2.4, viento=.2),
            dict(tipo="destello", t=F, pos=(0, -1.2, 3.2), fuerza=1.5, dura=.9), dict(tipo="columna", t=[F, F + .9], pos=(0, .4, 0), radio=1.5, alto=34), dict(tipo="onda", t=F, pos=(0, 0, .15), radio=26, dura=1.0), dict(tipo="onda", t=F + .06, pos=(0, .6, 4.6), radio=13, dura=.7, vertical="frente"),
            dict(tipo="chispas", t=F, pos=(0, 0, 3.0), n=420, vel=22, vida=1.2), dict(tipo="fondo", clase=final, t=[1.6, 5.4]), dict(tipo="mundo", t=[.6, 2.2])],
        camara=[[0, (-3.2, -12.5, 2.2), (0, 0, 3.0), 40, "corte"], [1.1, (-2.2, -10.0, 1.7), (0, 0, 3.3), 40, ""], [2.2, (-1.0, -17.5, 2.6), (0, 0, 5.6), 46, ""], [4.6, (6.4, -17.0, 3.4), (0, .6, 6.0), 46, ""], [6.4, (2.4, -15.0, 2.0), (0, 0, 5.2), 46, ""], [6.9, (1.6, -19.0, 2.6), (0, 0, 5.0), 48, ""], [8.4, (.6, -17.0, 2.8), (0, 0, 4.0), 44, ""]],
        sacudidas=[[1.15, .25, .4], [F, .7, .8]], pausas=[[F + .03, .10]])


def curacion(p, final):
    """Recibe la energía agachado y se levanta curado: sello en el suelo, cintas que suben y luz suave."""
    T = 2.6
    return dict(duracion=7.0, actores=[dict(id="atacante", poses=[
        [0, _pose("quieto")], [.5, _pose("quieto")], [1.2, _pose("rodilla", cab=[18, 0])], [2.3, _pose("rodilla", cab=[22, 0])],
        [T + .5, _pose("quieto", pos=(0, 0, 3.5), bi=[8, 48], bd=[8, 48], cab=[-24, 0])], [4.8, _pose("flotar", pos=(0, 0, 4.2), cab=[-18, 0])], [6.2, _pose("quieto")]])],
        capas=[
            dict(tipo="polvo", t=[0, 7], n=90),
            dict(tipo="sello", t=[.6, 5.8], pos=(0, 0, .12), radio=4.4, suelo=True),
            dict(tipo="remolino", t=[1.0, 5.4], pos=(0, 0, .05), radio=4.0),
            dict(tipo="absorber", t=[.8, 2.4], pos=(0, 0, 2.4), n=320),
            dict(tipo="cintas", t=[1.8, 5.6], pos=(0, 0, 0), radio=3.0, n=3, alto=4.6),
            dict(tipo="destello", t=T, pos=(0, -1.2, 3), fuerza=.55, dura=1.0),
            dict(tipo="columna", t=[T, T + 2.2], pos=(0, .9, 0), radio=1.0, alto=16),
            dict(tipo="onda", t=T, pos=(0, 0, .15), radio=12, dura=1.2),
            dict(tipo="destellos4", t=[T, 6.0], pos=(0, -.4, 3.6), radio=2.6, n=26, cintas=3, alto=3.6, orbita=2.8),
            dict(tipo="copos", t=[1.4, 5.8], pos=(0, 0, .3), n=900, radio=3.2, sube=2.0),
            dict(tipo="foco", t=[.8, 6.2], pos=(0, -2.0, 3.2), fuerza=1.1),
            dict(tipo="fondo", clase=final, t=[T, T + 2]), dict(tipo="mundo", t=[.6, 2.0])],
        camara=[[0, (4.5, -12.5, 2.6), (0, 0, 2.7), 40, "corte"], [2.4, (2.4, -10.5, 2.0), (0, 0, 2.6), 40, ""],
                [4.2, (-2.0, -14.0, 2.8), (0, 0, 4.0), 44, ""], [7.0, (-4.5, -15.0, 3.0), (0, 0, 3.6), 42, ""]],
        sacudidas=[[T, .12, .5]], pausas=[])


def escudo(p, final):
    """Levanta una cúpula, aguanta tres disparos y la revienta hacia fuera."""
    T = 4.7; R = 6.0; H = ((2.0, 0), (2.9, 24), (3.6, -20))
    pt = lambda g: (math.cos(math.radians(g)) * R * .86, math.sin(math.radians(g)) * R * .86, R * .5)
    capas = [dict(tipo="polvo", t=[0, 7.2], n=90), dict(tipo="absorber", t=[.4, 1.0], pos=(0, 0, 3), n=220),
             dict(tipo="escudo", t=[1.0, T + .12], pos=(0, 0, 0), radio=R, opacidad=.45, golpes=[list(h) for h in H]),
             dict(tipo="onda", t=1.0, pos=(0, 0, .15), radio=8, dura=.6),
             dict(tipo="foco", t=[1.0, 5.6], pos=(0, -2.4, 3.2), fuerza=1.0)]
    for i, (s, g) in enumerate(H):
        x, y, z = pt(g)
        capas += [dict(tipo="haz", t=[s - .36, s + .12], pos=(x + 18, y * 1.6, z), radio=.34, largo=[[s - .36, 1], [s, 18]], sentido=-1),
                  dict(tipo="chispas", t=s, pos=(x, y, z), n=110, vel=13, vida=.7)]
    capas += [dict(tipo="destello", t=H[0][0], pos=pt(H[0][1]), fuerza=.7, dura=.6),
              dict(tipo="destello", t=T, pos=(0, -1.4, 3.4), fuerza=1.5, dura=1.0),
              dict(tipo="onda", t=T, pos=(0, 0, .15), radio=24, dura=1.1), dict(tipo="onda", t=T + .06, pos=(0, 0, 3), radio=12, dura=.7, vertical="frente"),
              dict(tipo="chispas", t=T, pos=(0, 0, 3), n=420, vel=22, vida=1.2), dict(tipo="escombros", t=T, pos=(0, 0, 0), n=26, vel=12),
              dict(tipo="fondo", clase=final, t=[1.4, 3.4]), dict(tipo="mundo", t=[.5, 1.4])]
    return dict(duracion=7.2, actores=[dict(id="atacante", poses=[
        [0, _pose("quieto")], [.55, _pose("agachado", incl=18, pos=(0, 0, 2.6))], [1.0, _pose("bloqueo")], [1.95, _pose("bloqueo")],
        [2.08, _pose("bloqueo", pos=(-.3, 0, 2.55), incl=-4)], [2.6, _pose("bloqueo")], [2.98, _pose("bloqueo", pos=(-.3, 0, 2.55), incl=-4)],
        [3.4, _pose("bloqueo")], [3.68, _pose("bloqueo", pos=(-.4, 0, 2.5), incl=-6)], [4.45, _pose("cargar", pos=(0, 0, 2.5), incl=16)],
        [T, _pose("gritar")], [5.7, _pose("gritar")], [6.6, _pose("quieto")]])],
        capas=capas,
        camara=[[0, (-3.0, -13, 2.6), (0, 0, 2.8), 40, "corte"], [1.2, (-7.0, -17, 4.0), (1.5, 0, 2.8), 46, ""],
                [3.9, (-4.0, -18, 3.6), (2.0, 0, 2.8), 46, ""], [T + .4, (1.0, -22, 3.2), (0, 0, 3.6), 50, ""], [7.2, (3.0, -17, 3.0), (0, 0, 3.2), 44, ""]],
        sacudidas=[[s, .28, .35] for s, _ in H] + [[T, .75, .8]], pausas=[[T + .02, .07]])


def teletransporte(p, final):
    """Desaparece en un fogonazo, reaparece lejos y vuelve al centro: estela, rayos y restos donde estaba."""
    A, B = 1.6, 3.6
    P0, P1, P2 = (-7, 0, 2.1), (7, 0, 2.1), (0, 0, 2.1)
    capas = [dict(tipo="polvo", t=[0, 6.6], n=90), dict(tipo="mundo", t=[.5, 1.5]), dict(tipo="fondo", clase=final, t=[1.6, 3.8]),
             dict(tipo="absorber", t=[.6, A], pos=(-7, 0, 2.6), n=300), dict(tipo="foco", t=[.8, 5.6], pos=(0, -3.0, 3.2), fuerza=1.3)]
    for s, a, b, fuerza in ((A, P0, P1, .9), (B, P1, P2, 1.2)):
        capas += [dict(tipo="estela", t=[s - .04, s + .34], sigue="atacante", n=6),
                  dict(tipo="destello", t=s, pos=(a[0], -.6, 3), fuerza=fuerza * .6, dura=.6),
                  dict(tipo="onda", t=s, pos=(a[0], 0, 3), radio=4.5, dura=.5, vertical="frente"),
                  dict(tipo="copos", t=[s, s + .9], pos=(a[0], 0, 1.0), n=600, radio=1.8, sube=2.4),
                  dict(tipo="rayos", t=[s, s + .7], pos=(a[0], 0, 3), n=5, largo=4),
                  dict(tipo="onda", t=s + .12, pos=(b[0], 0, .15), radio=11, dura=.8),
                  dict(tipo="chispas", t=s + .12, pos=(b[0], 0, 1.6), n=220, vel=17, vida=.8),
                  dict(tipo="rayos", t=[s + .12, s + .9], pos=(b[0], 0, 2.4), n=6, largo=5),
                  dict(tipo="suelo_roto", t=s + .12, pos=(b[0], 0, 0), radio=4.5, fin=s + 2.4)]
    return dict(duracion=6.6, actores=[dict(id="atacante", poses=[
        [0, _pose("quieto", pos=(-7, 0, 3))], [.5, _pose("quieto", pos=(-7, 0, 3))], [1.1, _pose("agachado", pos=P0)], [A, _pose("agachado", pos=P0, incl=46)],
        [A + .12, _pose("golpe", pos=(7, 0, 1.75))], [2.4, _pose("agachado", pos=P1)], [3.0, _pose("cargar", pos=(7, 0, 2.7), giro=180)], [B, _pose("agachado", pos=P1, giro=180)],
        [B + .12, _pose("golpe", pos=(0, 0, 1.75), giro=180)], [4.5, _pose("agachado", pos=P2, giro=180)], [5.4, _pose("quieto", giro=-90)]])],
        capas=capas,
        camara=[[0, (-7.5, -12, 2.6), (-6.5, 0, 2.8), 40, "corte"], [1.45, (-6.0, -12.5, 2.4), (-5.5, 0, 2.7), 40, ""],
                [A + .1, (0, -22, 4.0), (0, 0, 2.8), 46, ""], [B + .4, (1.0, -19, 3.4), (.5, 0, 2.8), 44, ""], [6.6, (2.5, -13, 2.8), (0, 0, 2.8), 40, ""]],
        sacudidas=[[A + .12, .35, .4], [B + .12, .55, .6]], pausas=[[B + .14, .06]])


def tormenta(p, final):
    """Alza el brazo, se abre un sello en el cielo y caen rayos sobre la zona hasta el golpe grande."""
    T = 4.8
    capas = [dict(tipo="polvo", t=[0, 7.6], n=110), dict(tipo="mundo", t=[.6, 1.8]),
             dict(tipo="absorber", t=[.5, 1.4], pos=(-5.5, 0, 5.0), n=260),
             dict(tipo="sello", t=[1.0, T + .6], pos=(5, 0, 15), radio=8, suelo=True),
             dict(tipo="rayos", t=[1.2, T], pos=(-5.6, -.4, 5.4), n=4, largo=2.4),
             dict(tipo="foco", t=[1.6, 6.8], pos=(4, -3.0, 4), fuerza=1.3)]
    for s, x, y in ((2.0, 2.0, 1.0), (2.55, 8.0, -1.5), (3.05, 4.5, 3.0), (3.5, 10.0, 1.5), (3.9, 2.8, -2.0)):
        capas += [dict(tipo="columna", t=[s, s + .42], pos=(x, y, 0), radio=.62, alto=15),
                  dict(tipo="onda", t=s, pos=(x, y, .15), radio=6, dura=.6), dict(tipo="chispas", t=s, pos=(x, y, .4), n=110, vel=12, vida=.6),
                  dict(tipo="rayos", t=[s, s + .5], pos=(x, y, 1.0), n=4, largo=3.5), dict(tipo="suelo_roto", t=s, pos=(x, y, 0), radio=3.2, fin=6.8)]
    capas += [dict(tipo="destello", t=2.0, pos=(2, 1, .5), fuerza=.6, dura=.6),
              dict(tipo="destello", t=T, pos=(5.5, 0, 1.0), fuerza=1.7, dura=1.1),
              dict(tipo="columna", t=[T, T + 1.2], pos=(5.5, 0, 0), radio=2.0, alto=30), dict(tipo="onda", t=T, pos=(5.5, 0, .15), radio=24, dura=1.1),
              dict(tipo="suelo_roto", t=T, pos=(5.5, 0, 0), radio=10, fin=7.2), dict(tipo="escombros", t=T, pos=(5.5, 0, 0), n=56, vel=15),
              dict(tipo="chispas", t=T, pos=(5.5, 0, .5), n=420, vel=22, vida=1.3), dict(tipo="rayos", t=[T, T + 1.3], pos=(5.5, 0, 1.0), n=8, largo=8),
              dict(tipo="fondo", clase=final, t=[1.8, 4.0])]
    return dict(duracion=7.6, actores=[dict(id="atacante", poses=[
        [0, _pose("quieto", pos=(-6, 0, 3))], [.5, _pose("quieto", pos=(-6, 0, 3))], [1.2, _pose("quieto", pos=(-6, 0, 3.0), bd=[168, 8], cab=[-20, 0])],
        [4.3, _pose("quieto", pos=(-6, 0, 3.0), bd=[176, 6], cab=[-24, 0])], [T, _pose("directo", pos=(-5.6, 0, 2.6))], [5.8, _pose("directo", pos=(-5.7, 0, 2.6))], [6.8, _pose("quieto", pos=(-6, 0, 3))]])],
        capas=capas,
        camara=[[0, (-10, -10, 2.6), (-5.5, 0, 3.2), 40, "corte"], [1.5, (-9.0, -12, 2.4), (-3.5, 0, 4.5), 44, ""],
                [2.0, (-3.0, -24, 4.0), (2.5, 0, 6.0), 52, "corte"], [T, (-1.0, -23, 3.4), (3.0, 0, 5.0), 52, ""], [7.6, (2.0, -20, 4.0), (2.0, 0, 3.8), 48, ""]],
        sacudidas=[[2.0, .25, .3], [2.55, .2, .25], [3.05, .2, .25], [3.5, .25, .25], [3.9, .2, .25], [T, .85, .9]], pausas=[[T + .03, .10]])


import pelea_patio, personajes, movimientos, escenas, monte_partido
RECETAS = dict(monte_partido=monte_partido.monte_partido, brasero=escenas.brasero, ficha=personajes.ficha, movimiento=movimientos.movimiento, pelea_patio=pelea_patio.pelea_patio, duelo_geoda=duelo_geoda, duelo_salar=duelo_salar, duelo_marea=duelo_marea, invocacion=invocacion, ejecucion=ejecucion, impacto=impacto, transformacion=transformacion, haz=haz, tajo=tajo, curacion=curacion, escudo=escudo, teletransporte=teletransporte, tormenta=tormenta)
FINALES = ("anillado", "planeta", "luna", "eclipse", "sol", "ninguno")


def articular(p):
    """Pasa una pose de miembros rígidos al cuerpo con codos, rodillas y cintura, sin cambiar lo que se lee en ella."""
    q = {**p, "tor": 0}; bi, bd, pi, pd = p["bi"][0], p["bd"][0], p["pi"][0], p["pd"][0]
    codo = lambda f, a: 6 if 55 < f < 130 and a < 40 else 22 if f > 130 else 30 if abs(a) > 45 else 16 + .35 * abs(f); q["cod"] = [codo(*p["bi"]), codo(*p["bd"])]; rod = lambda f: min(100, 6 + (.95 * f if f > 12 else .55 * -f if f < -8 else 0)); q["rod"] = [rod(pi), rod(pd)]
    if p["pos"][2] < 3.2:  # al doblar las rodillas los pies suben: baja el cuerpo para que sigan pisando
        s = min(punto(q, "ppi")[2], punto(q, "ppd")[2]); q["pos"] = (p["pos"][0], p["pos"][1], p["pos"][2] - max(-.6, min(.9, s - .04)))
    return q


def montar(spec):
    """Rellena todo lo que falte de un efecto y aplica los cambios concretos encima."""
    r, pal = spec.get("receta", "ejecucion"), spec.get("paleta", "oro")
    fin = spec.get("final", "anillado")
    if r not in RECETAS: raise SystemExit(f"Receta desconocida: {r}. Hay: {', '.join(RECETAS)}")
    if not isinstance(pal, dict) and pal not in PALETAS: raise SystemExit(f"Paleta desconocida: {pal}. Hay: {', '.join(PALETAS)}")
    if fin not in FINALES: raise SystemExit(f"Final desconocido: {fin}. Hay: {', '.join(FINALES)}")
    P = {**PALETAS["oro"], **pal} if isinstance(pal, dict) else PALETAS[pal]
    e = RECETAS[r](P, fin, spec.get("cual", "jab")) if r == "movimiento" else RECETAS[r](P, fin)
    e.update(nombre=spec.get("nombre", f"{r}_{pal if isinstance(pal, str) else 'propia'}"), receta=r, paleta=P,
             semilla=spec.get("semilla", 7), estrellas=spec.get("estrellas", True)); [e.update({k: spec[k]}) for k in ("estilo", "lugar") if k in spec]
    e["capas"] = [c for c in e["capas"] if c["tipo"] not in spec.get("quitar", [])] + spec.get("anadir", [])
    for tipo, cambios in spec.get("ajustar", {}).items():
        for c in e["capas"]:
            if c["tipo"] == tipo: c.update(cambios)
    e.setdefault("pausas", [])
    for k in ("camara", "sacudidas", "actores", "duracion", "pausas"):
        if k in spec: e[k] = spec[k]
    if spec.get("articulado", True):  # quien se deshace en trozos conserva el cuerpo simple: su piel se calcula sobre él
        for a in e["actores"]:
            if "celdas" not in a and "cod" not in a["poses"][0][1]: a["poses"] = [[t, articular(q)] for t, q in a["poses"]]
    personajes.vestir(e, spec)  # fichas de personaje y cuerpo R6
    vel = spec.get("velocidad", 1.0)
    if vel != 1.0: _acelerar(e, 1 / vel)
    return e


def _acelerar(e, k):
    esc = lambda v: [x * k for x in v] if isinstance(v, (list, tuple)) else v * k
    e["duracion"] *= k
    for a in e["actores"]:
        a["poses"] = [[t * k, q] for t, q in a["poses"]]
        if "tinte" in a: a["tinte"] = esc(a["tinte"])
        if "vaiven" in a: a["vaiven"] = [a["vaiven"][0] * k, a["vaiven"][1] * k, a["vaiven"][2]]
        if "celdas" in a:
            c = a["celdas"]; c.update(contacto=c["contacto"] * k, retardo=c["retardo"] * k, fin=esc(c["fin"]), vel_grieta=c["vel_grieta"] / k)
    for c in e["capas"]:
        if c.get("golpes"): c["golpes"] = [[q[0] * k, *q[1:]] for q in c["golpes"]]
        for n in ("t", "dura", "fin", "pico", "rompe"):
            if c.get(n) is not None: c[n] = esc(c[n])
        for n in ("largo", "mueve"):
            if isinstance(c.get(n), (list, tuple)): c[n] = [[q[0] * k, q[1]] for q in c[n]]
    e["camara"] = [[c[0] * k, *c[1:]] for c in e["camara"]]
    e["pausas"] = [[t * k, d] for t, d in e["pausas"]]
    e["sacudidas"] = [[t * k, f, d * k] for t, f, d in e["sacudidas"]]


def reloj(e, r):
    """Tiempo real -> tiempo de escena. Cada pausa casi congela el golpe un instante: es lo que le da peso sin hacerlo lento."""
    for t, d in sorted(e["pausas"]):
        if r <= t: break
        r = t + (r - t) * .06 if r < t + d else r - d * .94
    return r


def duracion_real(e): return e["duracion"] + sum(d * .94 for _, d in e["pausas"])
