---
name: roblox-vfx-creator
description: Crea efectos visuales y ejecuciones cinematográficas para Roblox usando solo Blender (gratis, sin servicios de pago), con acabado profesional aunque el prompt sea pobre, y también replica un efecto a partir de un vídeo o una imagen de referencia. Úsala siempre que se pida un VFX, efecto, habilidad, ataque, finisher, ejecución, KO, aura, transformación, explosión, haz, rayo, tajo, impacto, magia o cinemática de Roblox, o "hazlo como en este vídeo", aunque no se diga la palabra VFX. Entrega vídeo de prueba, texturas propias y el módulo Luau que lo reproduce en el juego.
---

# Creador de VFX para Roblox (solo Blender)

Un único guion (`efecto.json`) se renderiza en Blender y se reproduce en Roblox. Lo que apruebes en Blender es lo que se mueve en el juego: mismas poses, tiempos, cámara y piezas.

`S` es la carpeta de esta skill. Hacen falta `blender` 5.x, `python3` con numpy y Pillow, `ffmpeg` y, para la prueba final, `lune`.

**Carpeta de trabajo:** dentro del proyecto o del directorio personal, nunca `/tmp`. Blender en Flatpak tiene su propio `/tmp` y no vería los archivos.

## Reglas para no perder calidad, uses el agente que uses

Valen igual para Claude, Codex y Antigravity:
- **Usa los scripts tal cual están.** No los reescribas de memoria ni hagas una «versión simplificada»: ahí es donde se pierden materiales, biseles y detalle. Si falta algo, amplíalos.
- **Lee el archivo de `references/` que toque antes de cambiar nada**, entero.
- **No sustituyas Blender** por piezas sueltas de Roblox, imágenes de internet ni generadores de pago.
- **Si tu zona protegida bloquea Blender** (en Codex sale «Sistema de ficheros de sólo lectura» u `open(O_TMPFILE)`), pide permiso para ejecutar ese comando fuera de ella. No sigas sin render.
- Haz como mínimo dos vueltas de mirar y corregir, y enseña los renders.

## 1. Dirigir: convertir un prompt pobre en un guion

Quien pide «hazme un ataque guapo» espera que decidas tú. No devuelvas preguntas de estilo: decide, hazlo y di en una línea qué elegiste.

| Si suena a… | receta |
|---|---|
| ejecución, finisher, KO, remate, tocar, convertir en…, desintegrar | `ejecucion` |
| golpe, puñetazo, salto, terremoto, explosión, meteorito, aterrizaje | `impacto` |
| aura, transformación, despertar, subir de nivel, modo, ultra | `transformacion` |
| haz, láser, rayo de energía, disparo, proyectil, bola de energía | `haz` |
| espada, katana, corte, dash, ninja, garra | `tajo` |
| círculo mágico, invocar, portal, ritual, hechizo, sello | `invocacion` |
| pelea, anime, duelo, dos rivales, combate aéreo | `duelo_salar` (puños, atardecer), `duelo_marea` (noche, en el aire) o `duelo_geoda` (armas pesadas y cristales) |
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

Vídeo completo con sonido (por partes en paralelo; tarda minutos: lánzalo en segundo plano):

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

Si la referencia es obra de otra persona (el efecto de otro creador, un anime, un juego), aprende su **técnica** —capas, ritmo, luz, cámara, sonido— y haz una pieza **original**: otro diseño, otros personajes, otros colores y texturas generadas aquí. Dilo al principio. No calques personajes conocidos ni copies texturas ajenas.

## 4. Sombreado y materiales

Lee `references/materiales.md` antes de tocar materiales, luz o etalonado, o si algo «se ve de plástico».

## 5. Llevarlo a Roblox

```bash
blender -b --python-exit-code 1 -P S/scripts/exportar.py -- efecto.json --salida DIR/roblox
lune run S/scripts/probar.luau DIR/roblox
```

`probar.luau` recorre el efecto entero con las clases reales de Roblox, compara el movimiento con el de Blender y comprueba que no quede nada suelto. Tiene que acabar en `BIEN`. No juzga el aspecto.

Entrega `Efecto.luau` (de `S/roblox/`), `Datos.luau` y `texturas/`. Se usa así, en el cliente:

```lua
local Efecto = require(script.Efecto)
Efecto.reproducir(require(script.Datos), {
	origen = CFrame.new(posicionDelSuelo) * CFrame.Angles(0, giro, 0), -- el atacante mira a +X
	atacante = modeloAtacante, victima = modeloVictima, -- cualquier avatar, R6 o R15
	calidad = "Medio", reducir = false,
	alMarcar = function(nombre) end, -- "golpe" y "fin": engancha ahí sonidos y daño visual
})
```

- **El servidor decide** el KO y el daño, y avisa a los clientes con un RemoteEvent. El módulo solo dibuja.
- Las piezas rotas se crean con `EditableMesh`: **no hay que subir mallas**. En un juego publicado hay que activar «Allow Mesh / Image APIs» en Experience Settings → Security. Si está apagado, usa cajas.
- Las texturas mejoran mucho el resultado pero hay que subirlas a la cuenta: **pide permiso antes**, porque quedan como recursos permanentes. Se pasan en `texturas = { copo = "rbxassetid://…", chispa = …, destello = …, humo = …, llama = …, vetas = …, astro = … }`. Sin ellas usa las que trae Roblox.
- Respeta las normas del proyecto (`AGENTS.md`, `CLAUDE.md`) sobre quién puede tocar Studio y qué carpetas.
- Si hay conexión con Studio y permiso, pruébalo ahí y captura los mismos instantes que en Blender. Si no, di claramente que falta verlo en Roblox.

## Al entregar

Di qué receta, paleta y final elegiste, enseña el vídeo o la lámina, y separa lo comprobado (Blender, prueba con Lune) de lo que no (Studio, móvil, varios jugadores).
