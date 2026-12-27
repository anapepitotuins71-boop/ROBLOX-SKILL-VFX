# Sombreado, materiales y retoque

Un material creíble responde a la luz de forma distinta en cada punto. Comprueba estas capas en orden; lo que «parece de plástico» suele fallar en una:

1. **Variación de color** grande (manchas) y fina (poro), entre ±10 y ±25 %. Un color plano delata que es falso.
2. **Rugosidad desigual.** Es la que más se nota al moverse la cámara. Nunca un número fijo.
3. **Relieve** en dos escalas. Los cantos vivos llevan bisel: en la realidad no hay aristas perfectas y el bisel es lo que recoge el brillo.
4. **Oclusión** en juntas y encuentros: oscurece donde no entra la luz y asienta las piezas.
5. **Entorno que reflejar.** Un metal solo muestra lo que refleja; ante un cielo negro sale plano. `motor.py` da a los reflejos un plató con paneles que la cámara no ve.
6. **Energía con cuerpo.** Vetas que fluyen, borde que se desvanece y núcleo estrecho casi blanco dentro de una funda saturada. Una superficie lisa y opaca parece gelatina.
7. **Incandescencia.** Mucha energía tiende a blanco, poca a un tono oscuro y saturado. El calor se concentra en el borde de cada grieta (`borde`) y se enfría en un par de segundos.

En `scripts/motor.py`: `material_objeto` (cuerpos, roca, celdas), `material_luz` (energía; `tubo=True` para volúmenes) y `con_borde` (calor en aristas). El color de cada objeto va en `color` (alfa = emisión) y el calor en `pass_index` (0-100).

**Luz:** clave fría suave, contraluz fuerte que dibuja la silueta y relleno débil. La luz del efecto es la única cálida. Si el personaje se funde con el fondo, sube el contraluz, no el relleno.

**Retoque** (`etalonar` en `scripts/vfx.py`): nitidez, contraste de zona, sombras frías y luces del color del efecto, curva suave, aberración solo en golpes, viñeta y grano leve. Retoca al final y poco: si hay que forzarlo, el problema está en la luz o en el material.

**En Roblox** no hay nodos. Se conserva con: `Neon` para núcleos y grietas, `Metal` con el color de la base, luces puntuales con el color del efecto, `BloomEffect` y `ColorCorrectionEffect` durante el efecto (el módulo los pone y los quita) y las texturas propias en partículas y cintas. Un plano corto en Studio se verá algo más simple que en Blender: dilo.

**Piel que se agrieta** (`Piel` en `motor.py`): el patrón se calcula una vez en 3D (`texturas_vfx.piel`) y se guarda como textura; el material solo decide qué se ve en cada instante a partir de tres tiempos por vértice (se agrieta, muda, se va). Calcular el patrón dentro del material tardaba minutos por fotograma. En Roblox el cuerpo se rompe en piezas con `EditableMesh`: es algo más simple que esta piel.

**Anime** (`"estilo": "anime"`): tres tonos de sombra, borde de luz y contorno negro por casco invertido. Con cielo claro la energía se lava: oscurece el entorno durante el momento grande (`mundo`).

**Texturas de energía** (`texturas_vfx.py`): sellos, alfabeto inventado, remolino y destellos dibujados con fórmulas. Cambia `semilla` para otro diseño. `python3 texturas_vfx.py lamina.png 3` las enseña.

**Modelado con detalle** (`scripts/detalle.py`): se aplica solo a los luchadores y a los escenarios. Cuerpos con volumen y pliegues junto a las articulaciones, puños con dedos, botas con suela, placas con ranura y remaches, rocas con estratos, cordilleras, cantos, matas y suelo agrietado. Si añades una pieza de ropa o armadura en `LUCHADORES`, usa `caja`: con grosor mayor de 0,22 sale como placa y con menos, como correa. Para una pieza nueva, parte de `bloque(tamaño, n, exponente, perfil)`: exponente 7 es casi una caja y 3 casi una bola. Nunca dejes un cubo liso a la vista.

En Roblox viajan versiones simples de manos y botas, para que el juego vaya ligero.
