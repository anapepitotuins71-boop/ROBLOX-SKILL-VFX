---
name: roblox-vfx-creator
description: Crea efectos visuales y ejecuciones cinematográficas para Roblox usando solo Blender (gratis, sin servicios de pago), con acabado profesional aunque el prompt sea pobre, y también replica un efecto a partir de un vídeo o una imagen de referencia. Úsala siempre que se pida un VFX, efecto, habilidad, ataque, finisher, ejecución, KO, aura, transformación, explosión, haz, rayo, tajo, impacto, magia o cinemática de Roblox, o "hazlo como en este vídeo", aunque no se diga la palabra VFX. Si el encargo es pobre, pregunta el diseño (R6 o R15, estilo, tipo de momento y uso) y enseña una demo antes del final. Todo se hace en Blender y sale siempre jugable en Roblox: geometría, animación, cámara, luz y personajes en R6 o R15, en una place lista para darle a Play.
---

# Creador de VFX para Roblox (solo Blender)

Un único guion (`efecto.json`) se renderiza en Blender y se reproduce en Roblox. Lo que apruebes en Blender es lo que se mueve en el juego: mismas poses, tiempos, cámara y piezas.

`S` es la carpeta de esta skill. Hacen falta `blender` 5.x, `python3` con numpy y Pillow, `ffmpeg` y, para la prueba final, `lune`.

**Carpeta de trabajo:** dentro del proyecto o del directorio personal, nunca `/tmp`. Blender en Flatpak tiene su propio `/tmp` y no vería los archivos.

## Regla principal: de Blender a Roblox, siempre

La persona quiere **verlo y jugarlo en Roblox**. Un vídeo o una lámina de Blender no es una entrega: es tu borrador.
1. Todo se crea en Blender por código: personajes, poses, escenario, cielo y cámara.
2. `exportar.py` saca esa misma geometría (`Mallas/`) y esos movimientos (`Datos.luau`).
3. `empaquetar.luau` crea la place lista para abrir. Entrégala **en todos los encargos**.
4. Con Studio conectado, `studio.py comparar` pone el mismo instante de Blender y de Roblox uno encima del otro. Míralo y corrige lo que no coincida. `studio.py fluidez` tiene que dar cerca de 60 fps y ningún tirón en la segunda vuelta.
5. No hagas el vídeo completo (`video.sh`) si no lo piden.

Si algo se ve en Blender y no en Roblox, no está terminado. Si Studio no está conectado, dilo: «falta verlo en Roblox».

## Personajes: R6 o R15

Pregunta cuál usa su juego. El de serie es **R6** (seis bloques); **R15** es `"cuerpo": "articulado"`, con codos y rodillas, en Blender y en Roblox. Si no lo dicen y no hay que preguntar, usa R6. Los personajes se describen en una ficha (`references/personajes.md`) y se ponen con `"personajes": {"jara": "ficha.json"}`. Revísalos con la receta `ficha` antes de animarlos. Hay cuatro hechos en `personajes/`: `gris_claro`, `gris_medio`, `nara` y `tizon`.

## Reglas para no perder calidad, uses el agente que uses

Valen igual para Claude, Codex y Antigravity:
- **Usa los scripts tal cual están.** No los reescribas de memoria ni hagas una «versión simplificada»: ahí es donde se pierden materiales, biseles y detalle. Si falta algo, amplíalos.
- **Lee el archivo de `references/` que toque antes de cambiar nada**, entero.
- **No sustituyas Blender** por piezas sueltas de Roblox, imágenes de internet ni generadores de pago.
- **Si tu zona protegida bloquea Blender** (en Codex sale «Sistema de ficheros de sólo lectura» u `open(O_TMPFILE)`), pide permiso para ejecutar ese comando fuera de ella. No sigas sin render.
- Haz como mínimo dos vueltas de mirar y corregir, y enseña los renders.

## 0. Encargo pobre: preguntar, demo y final

Lee `references/preguntas.md`.

1. **Ronda 1:** pregunta R6 o R15, el estilo, el tipo de momento y el uso en el juego. Solo lo que no hayan dicho.
2. **Demo, sin pedir permiso:** di «Ok, te haré la demo y dime qué cambios quieres. Es una demo básica, no es el original» y hazla en el mismo turno.
3. **Ronda 2:** recoge los cambios y ofrece afinar color, fondo, fuerza, cámara y lo demás.
4. **Final:** cuando le guste, constrúyelo y entrega la place.

Si dicen «decide tú» o «hazlo ya», no preguntes: decide y constrúyelo.

## 1. Dirigir: del encargo al guion

Con las respuestas (o con «decide tú»), elige y di en una línea qué elegiste.

| Si suena a… | receta |
|---|---|
| ejecución, finisher, KO, remate, tocar, convertir en…, desintegrar | `ejecucion` |
| golpe, puñetazo, salto, terremoto, explosión, meteorito, aterrizaje | `impacto` |
| aura, transformación, despertar, subir de nivel, modo, ultra | `transformacion` |
| haz, láser, rayo de energía, disparo, proyectil, bola de energía | `haz` |
| espada, katana, corte, dash, ninja, garra | `tajo` |
| círculo mágico, invocar, portal, ritual, hechizo, sello | `invocacion` |
| curar, sanar, revivir, recuperar vida, bendición | `curacion` |
| escudo, barrera, bloquear, defensa, cúpula | `escudo` |
| teletransporte, parpadeo, desaparecer, salto instantáneo | `teletransporte` |
| tormenta, lluvia de rayos, juicio del cielo, ataque de área | `tormenta` |
| pelea, anime, duelo, dos rivales, combate aéreo | `duelo_salar` (puños, atardecer), `duelo_marea` (noche, en el aire) o `duelo_geoda` (armas pesadas y cristales) |
| escena sin personajes, ruinas, ritual del lugar | `brasero` |
| pelea larga, ciudad, edificios que caen, montaña, mucha destrucción | `monte_partido` (23 s, de noche) |
| nada claro | `ejecucion` si hay dos personajes; si no, `transformacion` |

- **paleta**: `patina astral jade coral oro fuego hielo rayo vacio sangre veneno sagrado agua naturaleza`, o una propia (abajo). Si no dicen color, dedúcelo del tema: demonio → `sangre`, ángel → `sagrado`, sombra → `vacio`.
- **final** (lo que aparece detrás): `anillado planeta luna eclipse sol ninguno`. Es lo que hace memorable el plano; quítalo solo en habilidades cortas de juego.

- **estilo** (opcional): `anime manga comic tinta acuarela neon retro`. Vale para cualquier receta: `"estilo": "neon"`. Es un acabado del vídeo; en Roblox solo se conserva el contorno y el color.

```json
{ "nombre": "golpe_dorado", "receta": "ejecucion", "paleta": "oro", "final": "planeta" }
```

Con esas líneas ya sale completo. Para afinar, `references/guion.md` explica cada campo: `ajustar`, `anadir`, `quitar`, `velocidad`, `camara`, `actores`, paletas propias y todas las capas.

**Lo que separa un efecto profesional de uno de principiante** (las recetas ya lo cumplen; no lo rompas al cambiarlas):
1. Anticipación → golpe → consecuencia → calma. Sin la pausa previa, el golpe no pesa.
2. Un solo protagonista por instante. Si todo brilla, nada brilla.
3. Tres tamaños a la vez: forma grande, detalle medio y partícula fina.
4. Dos colores: el de la energía y un entorno frío y oscuro que lo deje respirar. El blanco, solo en el núcleo y por un instante.
5. La luz del efecto tiñe a los personajes y al suelo. Si no, parece pegado encima.
6. La cámara corta o viaja con intención, y tiembla solo en el golpe.
7. Movimiento fluido: impulso, golpe rápido y rebote. Lee «Fluidez» en `references/guion.md` antes de tocar poses.

## 2. Mirar antes de dar nada por bueno

```bash
blender -b --python-exit-code 1 -P S/scripts/vfx.py -- efecto.json --salida DIR --hoja 9 --ancho 480
```

**Abre la imagen `DIR/hoja.png` y mírala de verdad.** Después amplía los momentos clave con `--tiempos 2.6,3.4,5.2 --columnas 2`. Si no puedes ver imágenes, dilo y pide a la persona que la revise: no afirmes que se ve bien.

Repasa esta lista y corrige lo que falle, al menos dos vueltas:
- ¿Se entiende la acción en cada fotograma? ¿Sale alguien cortado o tapado por un brazo?
- ¿El color de la paleta se reconoce o se ha quemado a blanco? Baja `fuerza` del `destello` o el `radio` de la `columna`.
- ¿Los materiales tienen vetas, relieve y borde incandescente, o parecen plástico liso?
- ¿La energía ilumina lo que toca?
- ¿Hay momentos muertos? Recorta con `velocidad` o moviendo tiempos.
- ¿Se siente pesado? Mira 6 fotogramas seguidos de un golpe (`--tiempos 1.40,1.45,1.50,…`): tiene que haber impulso, estirón y rebote.

Antes del vídeo, pasa el **revisor automático**. Encuentra en segundos lo que el ojo se salta: pies bajo el suelo, cuerpos que se atraviesan, golpes que no llegan, personajes fuera de cuadro, tiempos muertos y demasiados destellos (riesgo para personas fotosensibles):

```bash
blender -b --python-exit-code 1 -P S/scripts/revisar.py -- efecto.json
```

Tiene que decir `REVISIÓN sin fallos`. Un primer plano corto que corta a alguien puede ser una decisión; lo demás se arregla.

Vídeo completo con sonido, **solo si lo piden** (tarda minutos: lánzalo en segundo plano):

```bash
S/scripts/video.sh efecto.json DIR 30 720
```

### Sonido
`video.sh` añade solo el sonido: `scripts/sonido.py` lee el guion, da a cada capa su sonido sintetizado (sin grabaciones ajenas) en su instante y su lado, y **mide** volumen, pico y sincronía. Mira la línea `MEDIDO`: −14 LUFS, pico por debajo de −1 dB y ningún golpe fuera de fotograma. Tú no puedes oírlo: di que lo has medido, no que suena bien, y pide a la persona que lo escuche. `golpes.json` lista los instantes para enganchar sonidos propios en Roblox. En una capa, `vol` (0-1) y `tono` ajustan el suyo.

## 3. Partir de una imagen o un vídeo

Si la persona pega o adjunta algo, o dice «lo he copiado», empieza por aquí:

```bash
python3 S/scripts/pegar.py --salida DIR            # lo que haya en el portapapeles
python3 S/scripts/pegar.py ARCHIVO --salida DIR    # un archivo que te ha dado
```

Lee el portapapeles **solo cuando te lo pidan**: puede tener cosas privadas. Saca las hojas de fotogramas y un `borrador.json` con la paleta, la duración, los golpes y los cortes medidos. Abre las hojas, elige receta y diseña encima.

Para que una imagen o un vídeo **suyos** (un logo, un dibujo, una grabación) salgan dentro del efecto, usa la capa `imagen` con `archivo`. No metas así material de otros creadores.

### Replicar con detalle

Sigue `references/replica.md`: inventario de detalles, reconstrucción, comparación medida y otra vuelta. No prometas el 100 %: entrega la medida y la lista de lo que no coincide.

Si la referencia es obra de otra persona (el efecto de otro creador, un anime, un juego), aprende su **técnica** —capas, ritmo, luz, cámara, sonido— y haz una pieza **original**: otro diseño, otros personajes, otra puesta en escena, otros colores y texturas generadas aquí. Dilo al principio. No calques personajes conocidos ni copies texturas ajenas.

## 4. Sombreado y materiales

Lee `references/materiales.md` antes de tocar materiales, luz o etalonado, o si algo «se ve de plástico».

## 5. Llevarlo a Roblox

```bash
blender -b --python-exit-code 1 -P S/scripts/exportar.py -- efecto.json --salida DIR/roblox
lune run S/scripts/probar.luau DIR/roblox
lune run S/scripts/empaquetar.luau DIR/roblox DIR/place.rbxl      # se abre y se juega; admite varios efectos
python3 S/scripts/studio.py comparar efecto.json DIR/roblox --tiempos 1.9,4.1 --salida DIR   # con Studio abierto
python3 S/scripts/studio.py fluidez DIR/roblox
```

`probar.luau` recorre el efecto entero con las clases reales de Roblox, compara el movimiento con el de Blender y comprueba que no quede nada suelto. Tiene que acabar en `BIEN`. No juzga el aspecto.

Para meterlo en un juego que ya existe hacen falta `Efecto.luau` (de `S/roblox/`), `Datos.luau` y la carpeta `Mallas/`:

```lua
-- Servidor, una vez al arrancar. Mallas va en ServerScriptService: solo la usa el servidor.
require(RS.Efecto).preparar(require(RS.Datos), script.Mallas)

-- Cliente, al entrar: trae las mallas por adelantado.
task.spawn(Efecto.cargar, Datos)

-- Cliente, cuando toque:
Efecto.reproducir(Datos, {
	origen = CFrame.new(posicionDelSuelo) * CFrame.Angles(0, giro, 0), -- el atacante mira a +X
	jara = modeloDelJugador, -- opcional: el avatar en lugar del personaje de la ficha
	calidad = "Medio", reducir = false,
	lugar = true, -- false: sin escenario ni cielo, para usarlo dentro de tu mapa
	camara = true, -- false: el jugador sigue moviéndose y lo ve desde dentro
	alMarcar = function(nombre) end, -- "golpe" y "fin": engancha ahí sonidos y daño visual
})
```

- **Las mallas las hace el servidor, nunca el cliente.** El dispositivo del jugador tiene muy poca memoria para mallas editables (medido en un Studio: cero). Si falta `preparar()`, el efecto sale con cajas de repuesto y pierde todo su aspecto.
- La línea de tinta va en una malla aparte sin sombra. Dentro de la misma, oscurece la pieza entera.
- El neón de Roblox satura: un naranja sale amarillo. Usa `neon()` en `Efecto.luau`.
- Antes de comparar, que no haya otro script reproduciendo un efecto. La herramienta avisa.
- **El servidor decide** el KO y el daño, y avisa a los clientes con un RemoteEvent. El módulo solo dibuja.
- **No hay que subir mallas.** En un juego publicado hay que activar «Allow Mesh / Image APIs» en Experience Settings → Security.
- Las texturas mejoran mucho el resultado pero hay que subirlas a la cuenta: **pide permiso antes**, porque quedan como recursos permanentes. Se pasan en `texturas = { copo = "rbxassetid://…", chispa = …, destello = …, humo = …, llama = …, vetas = …, astro = … }`. Sin ellas usa las que trae Roblox.
- Respeta las normas del proyecto (`AGENTS.md`, `CLAUDE.md`) sobre quién puede tocar Studio y qué carpetas.
- Si hay conexión con Studio y permiso, pruébalo ahí y captura los mismos instantes que en Blender. Si no, di claramente que falta verlo en Roblox.

## Al entregar

Da la place lista para abrir, di qué receta, paleta y final elegiste, enseña la comparación Blender/Roblox, y separa lo comprobado (Blender, prueba con Lune) de lo que no (Studio, móvil, varios jugadores).
