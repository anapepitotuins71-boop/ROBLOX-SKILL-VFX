# El guion (`efecto.json`)

Unidades: studs. Z arriba. El protagonista mira a **+X** y la cámara lo ve desde **−Y**. Un personaje R6 mide 5 studs; el centro de su torso está en z = 3. `exportar.py` convierte a los ejes de Roblox.

| Campo | Qué hace |
|---|---|
| `receta`, `paleta`, `final`, `nombre` | Lo básico |
| `semilla` | Otra rotura, otros rayos, otras rocas |
| `velocidad` | 1.3 = 30 % más rápido, conservando el ritmo |
| `quitar` | `["polvo", "columna"]` elimina esas capas |
| `ajustar` | `{"onda": {"radio": 18}, "destello": {"fuerza": 1.3}}` cambia todas las capas de ese tipo |
| `anadir` | Lista de capas nuevas (tabla de abajo) |
| `camara` | `[[t, [x,y,z], [objetivo], fov, "corte" o ""], …]`. FOV vertical, igual que en Roblox |
| `sacudidas` | `[[t, fuerza, duración], …]`; 0.15 es sutil y 0.85 brutal |
| `pausas` | `[[t, segundos], …]` casi congela el golpe ese instante; 0.06-0.12 da peso sin volverlo lento |
| `actores` | Poses por tiempo (abajo) |
| `estrellas` | `false` para quitarlas |

Paleta propia, en color lineal 0-1:
`{"base": [.3,.02,.2], "brillo": [1,.2,.6], "luz": [1,.4,.7], "cielo": [.03,.005,.03], "halo": [1,.2,.7], "metal": .5}`
`base` = superficie transformada · `brillo` = grietas y energía, siempre saturado · `luz` = lo que ilumina · `halo` = resplandor del astro · `metal` = 0 mate, 1 metal.

## Capas

| tipo | Campos | Uso |
|---|---|---|
| `destello` | t, pos, fuerza, dura | Fogonazo del golpe. Uno por golpe |
| `foco` | t [a,b], pos, fuerza | Luz del efecto sobre los personajes. Ponla entre el efecto y la cámara |
| `onda` | t, pos, radio, dura, vertical (`true` = plano cruzado a X, `"frente"` = de cara a cámara) | Onda expansiva |
| `columna` / `haz` | t [a,b], pos, radio, alto / largo | Energía vertical / hacia +X |
| `aura` | t, pos, sigue, escala, pico | Llamas alrededor de un actor |
| `rayos` | t, pos, n, largo, sigue | Descargas |
| `esfera` | t, pos, radio | Bola que crece |
| `tajo` | t, pos, radio, angulo, dura | Media luna de corte |
| `absorber` | t, pos, n | Energía que entra: anticipación |
| `chispas` | t, pos, n, vel, vida | Estallido corto |
| `copos` | t [a,b], pos, n, radio, sube, viento | Restos que flotan |
| `polvo` | t [a,b], n | Motas de ambiente |
| `suelo_roto` | t, pos, radio, fin | Grietas de luz en el suelo |
| `escombros` / `levitar` | t, pos, n, vel / radio | Rocas que saltan / que flotan |
| `fondo` | clase, t [aparece, llega] | Astro tras el horizonte |
| `mundo` | t [a,b] | El entorno pasa a noche del color de la paleta |

| `sello` | t [a,b], pos, radio, suelo (`true` = tumbado) | Círculo mágico de cuatro discos que giran distinto |
| `remolino` | t [a,b], pos, radio | Disco de energía en el suelo |
| `cintas` | t [a,b], pos, radio, n, alto | Haces de hilos en órbita |
| `glifos` / `destellos4` | t [a,b], pos, radio, n | Letras inventadas flotando / brillos de cuatro puntas |
| `estela` | t [a,b], sigue, n | Fantasmas del personaje al moverse rápido |
| `humo` | t, pos, radio, n, dura, color | Polvareda |
| `lineas` | t, pos, dura, fuerza | Líneas de velocidad en pantalla |
| `marco` | t, dura | Fotograma de impacto en dos tintas (0.012 basta: la pausa lo alarga) |

| `niebla` | t [a,b], n, zona [x, y], alto, densidad, color, viento | Bancos rasos que derivan; se abren junto a la cámara |
| `caen` | t [a,b], textura, n, tam, cae, viento | Pétalos, plumas, ceniza o copos flotando |
| `escudo` | t [a,b], pos, radio, golpes [[t, ángulo], …], opacidad (1 de serie; 0.45 deja ver dentro) | Cúpula de hexágonos que se enciende donde la golpean |
| `imagen` | t [a,b], archivo, pos, alto, brillo, entra (`rebote fundido barrido`) | Pega una imagen o un vídeo del usuario |

Texturas para `caen` y para capas nuevas: `fuego plasma rayo escudo nebulosa tinta escarcha petalo pluma ceniza caustica anillo_choque bruma estrella glifos remolino`.

| `rastro` | t [a,b], de [actor, miembro], ancho | Estela que dibuja el recorrido del puño o el pie |
| `cristales` | t, pos, radio, n, alto, rompe, sentido | Agujas de cristal que brotan y estallan en `rompe` |

`escombros` admite `tam` (4 = rocas enormes). Un actor puede llevar `arma`: `maza`, `espadon` o `guadana`; con ella, usa `ataca` con `barrido` o `tajo_alto`.

Extras: cualquier capa admite `paleta` propia. `haz` admite `sentido: -1` y `largo: [[t, studs], …]` para un choque de rayos; `esfera` sigue ese punto con `mueve`. `tajo` viaja con `viaja: [x, z]`. `aura` se aclara con `alfa`. `mundo` puede volver: `t: [entra, llega, sale, acaba]`.

## Peleas

`_Pelea` (en `recetas.py`) monta un duelo: `pose(quién, t, nombre, x, z)`, `golpe(t, quién, (x, z), fuerza, marco)` y `suelo(t, quién, x, fuerza)`. Cada golpe pone solo su luz, chispas, onda, líneas, temblor, pausa y sonido. Copia `duelo_salar` y cambia la coreografía.
- Los personajes van en `LUCHADORES` (colores por miembro y piezas: `caja cono aro luna tela`) y los escenarios en `LUGARES`. **Diseña personajes originales** con fichas (`personajes.md`).
- **Usa `ataca(t, quién, golpe, fuerza)`** para cada golpe: `directo directo_i croche cuerpo gancho patada rodillazo martillo`. Pone el impulso, apunta el puño para que toque de verdad, sigue el recorrido y hace reaccionar al rival. `bloquea=True` si lo para; `marco=True` solo en los dos o tres grandes.
- Los luchadores tienen el cuerpo articulado (`ART` en `recetas.py`): `tor` gira los hombros, `cod` y `rod` doblan codos y rodillas. Un golpe sin giro de hombros ni brazo atrás parece una caricia.
- Entre golpe y golpe, 0,30-0,45 s: con menos no se lee, con más se cae el ritmo.
- **Un plano nuevo cada segundo y medio como mucho**: general, cerrado siguiendo a los dos (`plano`), bajo, cenital para una caída y muy cerca para un choque.
- Distancia entre torsos en un puñetazo: unos 2,5 studs. Al cruzarse, da a uno `y` distinto de 0.
- Alterna quién gana, cambia de sitio cada 3 s y reserva `fuerza` por encima de 1 para el final.
- En el juego, si pasas `atacante`/`victima` con los nombres de los actores (`jara`, `onix`…) se usa el avatar del jugador; si no, el personaje de la skill. El escenario (`lugar`) también viaja a Roblox; `lugar = false` lo quita.

## Actores

```json
{"id": "atacante", "arma": false, "tinte": [4.6, 4.9], "poses": [[0, {"pos":[0,0,3],"giro":0,"incl":0,"bi":[4,4],"bd":[-4,4],"pi":[3,1],"pd":[-3,1],"cab":[4,0]}], …]}
```

`giro` = hacia dónde mira en grados · `incl` = inclinación al frente · `bi`/`bd` brazos y `pi`/`pd` piernas izquierda y derecha = [al frente, hacia fuera]; 90 al frente es horizontal · `cab` = [abajo, a un lado]. Hay poses hechas en `POSES` (`scripts/recetas.py`); cópialas y retócalas. Un tramo de menos de 0,3 s se interpreta como golpe y llega acelerando. `vaiven`: `[desde, hasta, grados]` balancea un cuerpo colgado.

Las poses se escriben con codos y rodillas y pasan solas a R6: manos y pies van al mismo sitio y cada golpe sigue tocando. `"cuerpo": "articulado"` conserva las articulaciones (R15 en Roblox). Quien lleva `celdas` conserva el cuerpo simple, porque su piel se calcula sobre él.

La víctima lleva además `celdas`: `{"contacto": 2.6, "desde": "cabeza", "vel_grieta": 2.3, "retardo": 0.75, "modo": "desintegrar" | "estallar", "fin": [6, 13]}`.

Una receta nueva es una función en `scripts/recetas.py` registrada en `RECETAS`. Una capa nueva es una clase con `poner(t)` en `scripts/motor.py` **y** su función `Capa.nombre` en `roblox/Efecto.luau`; si falta la segunda, no se verá en el juego.

## Fluidez: que no se vea pesado ni robótico

El motor ya une las poses con una curva continua, retrasa un poco cabeza y brazo libre y añade un rebote al llegar. Para que se note:
- **Pon poses intermedias que vayan de paso**, sin repetir la misma: la curva no frena en ellas. Repetir una pose = detenerse; hazlo solo cuando quieras una pausa.
- **Prepara el gesto contrario** 0,15-0,25 s antes del golpe (echar el brazo atrás, agacharse).
- **Golpe en 0,1-0,25 s**, y luego 0,3 s o más de recuperación.
- Nadie aparece ya colocado: que entre andando (`paso_i`, `paso_d`), saltando o girando.
- Una idea nueva cada segundo y medio. Si nada cambia durante dos segundos, recorta.
- Entrega el vídeo a 30 fps. A 15 cualquier efecto parece pesado. Los golpes llevan desenfoque de movimiento solos.

## Destrucción a lo grande

`monte_partido.py` trae piezas reutilizables: `edificio(x, y, ancho, fondo, pisos, t0, lado, nivel)` revienta en una planta y desploma las de arriba; `monte_i`/`monte_d` son dos mitades de montaña que se abren con `claves` y `gira_en`. En `solidos`, un color con cuarto valor da luz propia (ventanas). Lanza los cascotes hacia +Y: hacia −Y tapan la cámara. Cada trozo suelto son dos mallas en Roblox; no pases de unos 250 trozos.
