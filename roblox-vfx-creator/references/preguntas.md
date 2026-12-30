# Preguntas antes de crear

Para cuando el encargo es pobre («hazme un ataque guapo», «quiero un poder»). Lo que ya venga dicho no se pregunta. Si responden «decide tú» o «hazlo ya», decide y constrúyelo.

Con `AskUserQuestion` caben 4 preguntas de 4 opciones. En Codex y Antigravity, pregunta en texto, numeradas y con opciones.

## Ronda 1: siempre

| Pregunta | Opciones | Cómo se aplica |
|---|---|---|
| ¿R6 o R15? | R6 (6 bloques), R15 (con codos y rodillas), «no sé, el de mi juego» | R6 es el de serie; R15 es `"cuerpo": "articulado"`. Si no saben, pregunta cómo es el avatar de su juego o usa R6 |
| Estilo | anime, cómic, neón, realista (también manga, tinta, acuarela, retro) | `"estilo"`; realista va sin estilo. Avisa: en Roblox solo se conservan el contorno y el color |
| Tipo de momento | golpe o finisher, aura o transformación, rayo o proyectil, apoyo (curar, escudo, teletransporte). También tajo, invocación, tormenta o pelea | `"receta"` (tabla de `SKILL.md`) |
| Uso en el juego | habilidad corta que se juega, cinemática con cámara, finisher contra otro jugador, adorno de un lugar | abajo |

**Uso en el juego:**
- Habilidad corta: recórtala con `"velocidad": 1.4` y `quitar`, y en Roblox llámala con `camara = false, lugar = false`.
- Cinemática: la receta entera, con su cámara y su final.
- Finisher: receta `ejecucion`, pasando los avatares al reproducir.
- Adorno: capas en bucle sin actores.

## La demo: no se pregunta, se hace

Después de la ronda 1 di, con estas palabras o muy parecidas:

> Ok, te haré la demo y dime qué cambios quieres. Es una demo básica, no es el original.

Y hazla en el mismo turno: la receta elegida casi sin retoques y su hoja de 9 fotogramas (`vfx.py --hoja 9 --ancho 480`). No preguntes si quiere verla.

## Ronda 2: afinar, después de la demo

Solo las que cambien algo en este efecto. Cada una admite «decide tú».

- **Color**: fuego, hielo, rayo, sombra, sagrado u otra paleta.
- **Fondo final**: planeta, luna, eclipse, sol, anillos o ninguno.
- **Fuerza**: sutil, medio o brutal (`sacudidas`, `destello.fuerza`).
- **Duración y ritmo**: más corto, más lento en la carga, pausa en el golpe.
- **Cámara**: se mueve, fija o sin cámara.
- **Personajes**: el avatar del jugador, fichas propias (`personajes.md`), arma.
- **Suelo y restos**: grietas, escombros, partículas que flotan.
- **Sonido**: el sintetizado o sonidos suyos en los marcadores.
- **Móvil**: ¿se juega en móvil?, ¿cuántos a la vez?

Cuando diga que le gusta, construye la versión final y la place (`SKILL.md`, apartado 5). Si pide cambios, cambia la demo y vuelve a enseñarla.
