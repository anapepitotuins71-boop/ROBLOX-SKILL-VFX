# ROBLOX SKILL VFX

Skill para Claude Code, Codex y Antigravity que crea efectos y peleas para Roblox **solo con Blender**, sin servicios de pago. Funciona aunque el prompt sea pobre: decide estilo, tiempos, cámara y luz.

![Duelo en el salar](imagenes/duelo_salar.jpg)

## Qué hace

- **Peleas de estilo anime** con cuerpos articulados: impulso, contacto exacto, reacción y planos cortos.
- **Efectos**: ejecuciones, impactos, transformaciones, haces, tajos, círculos mágicos, escudos y cristales.
- **Siete estilos**: `anime`, `manga`, `comic`, `tinta`, `acuarela`, `neon` y `retro`.
- **Sonido propio**, sintetizado y medido, con cada golpe en su fotograma.
- **Módulo Luau** que reproduce en Roblox el mismo movimiento y la misma cámara.
- **Revisor automático** que busca golpes que no llegan, cuerpos que se atraviesan, saltos de pose y personajes fuera de cuadro.

![Otros duelos](imagenes/duelos_geoda_y_marea.jpg)
![Círculo mágico](imagenes/astrolabio.jpg)

## Instalar

```bash
git clone https://github.com/anapepitotuins71-boop/ROBLOX-SKILL-VFX.git
cd ROBLOX-SKILL-VFX
./instalar.sh
```

Hace falta Blender 5.x, Python 3 con `numpy` y `Pillow`, `ffmpeg` y, para probar el código de Roblox, [`lune`](https://lune-org.github.io/docs).

## Usar

Pídelo con tus palabras: «hazme un ataque de hielo», «una pelea anime de 10 segundos», «un círculo mágico en estilo neón». En Codex, nombra la skill; si su zona protegida bloquea Blender, dale permiso cuando lo pida.

También puedes empezar pegando una imagen o un vídeo:

```bash
python3 roblox-vfx-creator/scripts/pegar.py --salida prueba
```

## Qué está comprobado

- Los renders, en Blender 5.3.
- El código Luau, fuera de Studio, con las clases reales de Roblox: `lune run roblox-vfx-creator/scripts/probar.luau pruebas/d1`.
- **Falta verlo dentro de Roblox Studio y en un móvil.** En Roblox se verá algo más simple que en Blender.

Los personajes, escenarios, símbolos, texturas y sonidos son originales y se generan con código. Hecha con Claude y Codex.

## Licencia

[MIT](LICENSE): puedes usarla, cambiarla y compartirla, también en proyectos comerciales, si conservas el aviso de licencia.
