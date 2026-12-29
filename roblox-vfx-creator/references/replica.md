# Replicar un vídeo o una imagen

Objetivo: que no se pierdan los detalles pequeños. Se consigue con una lista y una medida, no con buena intención.

## 1. Conseguir la referencia
Lo mejor es el archivo de vídeo o imagen que dé la persona. Si solo hay un enlace, ábrelo en el navegador y captura los fotogramas, o pídele el archivo. No descargues vídeos sin su permiso. Imita el lenguaje visual (tiempos, luz, formas); no copies logotipos, marcas ni personajes protegidos para publicarlos como propios.

## 2. Analizar
```bash
python3 S/scripts/referencia.py analizar REF.mp4 --salida DIR/ref
```
Da los cortes de plano, los destellos con su segundo exacto, la curva de luz y movimiento, la paleta de cada fotograma, hojas de fotogramas (`hoja_*.jpg`) y **zonas ampliadas** (`zonas_*.jpg`). Abre todas las imágenes: los detalles pequeños solo se ven en las ampliadas.

## 3. Inventario
Rellena `DIR/ref/detalles.md` zona a zona, de lo grande a lo mínimo. Apunta forma, tamaño relativo, color, movimiento y **en qué segundo**. Mira en especial: juntas y biseles, borde de las grietas, qué refleja el metal, color de las sombras, tamaño y caída de las partículas sueltas, niebla, grano, viñeta, temblor, desenfoque, qué se mueve en segundo plano y texto en pantalla. Menos de 20 filas suele significar que falta mirar.

## 4. Reconstruir en este orden
Cámara y encuadre → tiempos → siluetas y poses → luz → materiales → partículas → retoque. Comparar materiales con la cámara mal puesta no sirve de nada.
En los VFX, copia los cortes a `camara` y los destellos a los `t` de las capas. En los mapas, ajusta primero `--camara x,y,z,ox,oy,oz,fov` hasta que cuadren el horizonte y las líneas de fuga.

Una receta o composición genérica con otra cámara **no es una réplica**: sirve de base, pero hay que recolocar cada objeto que se ve en la imagen. En los mapas, escribe una composición propia: mide en la imagen la posición y altura de cada pieza respecto al personaje (5 studs) y ponlas una a una con `m.pon`; crea en `kit.py` las que no existan. En los VFX, escribe tus `actores`, `camara` y capas en vez de usar los de la receta.

## 5. Comparar, fotograma a fotograma
```bash
python3 S/scripts/referencia.py fotograma REF.mp4 3.4 DIR/ref/a.png
python3 S/scripts/referencia.py comparar DIR/ref/a.png DIR/hoja.png --salida DIR/comp --nombre t3_4
```
(para un solo instante, renderiza con `--tiempos 3.4 --columnas 1`)

Mira la lámina: original, render, mapa de diferencias y las cuatro peores zonas ampliadas. Las notas orientan:
- `estructura`: encuadre y formas. Arréglala primero.
- `color`: luz, exposición y paleta.
- `detalle` y `cantidad_detalle`: por debajo de 100 en la segunda falta detalle fino; muy por encima, sobra ruido.

Son útiles para saber si una vuelta mejora la anterior, no como porcentaje de «copia perfecta». Dos imágenes muy parecidas a la vista pueden dar 70 si la cámara está algo movida.

## 6. Repetir
Arregla la peor zona y vuelve a comparar los mismos instantes. Para cuando dos vueltas seguidas no mejoren o cuando todo el inventario esté en `igual`, `parecido` o `imposible`. Mínimo tres vueltas.

## 7. Pasarlo a Roblox
La réplica se compara también en el juego: `studio.py comparar` con los mismos instantes. Lo que cuadra en Blender y no en Roblox se arregla en `Efecto.luau` o `mallas.py`, no se deja anotado.

## 8. Entregar con honradez
Enseña la lámina de comparación, las notas del primer y del último intento y las filas que quedaron en `parecido` o `imposible`, con el motivo. Suele ser imposible en Roblox: simulación real de fluidos o telas, volumetría densa, reflejos exactos y millones de partículas.
