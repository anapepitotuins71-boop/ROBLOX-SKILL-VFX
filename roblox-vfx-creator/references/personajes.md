# Fichas de personaje (R6)

Una ficha es un JSON. Sirve para un personaje original, para uno que la persona ha creado (su dibujo, su mascota, su avatar) o para figuras lisas.
Si piden uno de un anime, un juego o una película, no lo recrees ni lo dejes en «casi igual»: propón uno propio con otro nombre, otra silueta y otros colores, dilo una vez y ponte con ello.

```json
{ "nombre": "Nara",
  "cuerpo": { "cabeza": "#B9764F", "torso": "#1F8C8A", "brazos": "#1F8C8A", "pierna_i": "#E9DDC3", "pierna_d": "#E9DDC3" },
  "cara": { "iris": "#2E6B4F", "cejas": "#7A2F16", "boca": "#6B3122", "enfado": 12 },
  "piezas": [ ["cabeza", "pua", [0.30, 0.22, 0.52], [0.42, 0.40, 0.62, 0.55], [-14, 62, 0], "#C2552A"],
              ["brazos", "caja", [0, 0, -0.56], [1.10, 1.10, 0.86], [0, 0, 0], "#EE6C5A"] ] }
```

- **Miembros:** `torso cabeza brazo_i brazo_d pierna_i pierna_d`, o `brazos` y `piernas` para la pareja en espejo.
- **Pieza:** `[miembro, forma, [x, y, z], tamaño, [giro x, y, z], color, luz]`. +X al frente, +Y a su izquierda, +Z arriba, desde el centro del miembro. `luz` de 0 a 1.
- **Medidas:** torso 1×2×2; brazos y piernas 1×1×2; cabeza de 1,2. La ropa sobresale entre 0,05 y 0,2.
- **Formas:** `caja` y `bulto` (ancho, fondo, alto) · `bola` `cilindro` `cuna` igual · `cono` (radio abajo, radio arriba, alto) · `aro` `luna` (radio, grosor) · `pua` (ancho, fondo, largo, curva), para mechones · `tela` (ancho, largo, caída), para capas y bufandas.
- **Cara:** `ojos iris pupila cejas boca`, con `separacion`, `altura`, `ojo` [ancho, alto], `enfado` y `mueca` en grados. Sin `cara`, la cabeza queda lisa.
- **Colores de una imagen suya:** `python3 S/scripts/personajes.py color IMAGEN x,y x,y` da el `#RRGGBB` medido.

Revísalo por los cuatro lados antes de animarlo:
```json
{ "nombre": "ver", "receta": "ficha", "personajes": { "modelo": "ficha.json" } }
```
`vfx.py -- ver.json --salida DIR --tiempos 0.5,1.5,2.5,3.5 --columnas 4`. Comprueba que la silueta se reconozca en negro, que los dos rivales se distingan de lejos y que ninguna pieza tape la cara.
