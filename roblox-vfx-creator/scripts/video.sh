#!/bin/bash
# video.sh efecto.json DIR [fps=30] [ancho=640]   Renderiza por partes en paralelo (según memoria libre) y monta DIR/<nombre>.mp4
set -e
aqui="$(cd "$(dirname "$0")" && pwd)"; spec="$(realpath "$1")"; mkdir -p "$2/fotogramas"; sal="$(realpath "$2")"; fps=${3:-30}; ancho=${4:-640}
read -r n nombre < <(python3 -c "
import sys,json;sys.path.insert(0,'$aqui');import recetas
e=recetas.montar(json.load(open('$spec')));print(int(recetas.duracion_real(e)*$fps)+1,e['nombre'])")
libre=$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo); p=$(( (libre-1)/1 )); [ $p -gt 2 ] && p=2; [ $p -lt 1 ] && p=1
rm -f "$sal"/fotogramas/f_*.png; paso=$(( (n+p-1)/p )); ids=()
for ((i=0;i<p;i++)); do blender -b --python-exit-code 1 -P "$aqui/vfx.py" -- "$spec" --salida "$sal/fotogramas" --tramo $((i*paso)) $(( (i+1)*paso<n ? (i+1)*paso : n )) --fps $fps --ancho $ancho --muestras 14 --nombre p$i > "$sal/render_$i.log" 2>&1 & ids+=($!); done
for x in "${ids[@]}"; do wait $x || { echo "Falló un tramo:"; grep -hE "Error|line" "$sal"/render_*.log | tail; exit 1; }; done
ffmpeg -v error -y -framerate $fps -i "$sal/fotogramas/f_%04d.png" -vf 'crop=trunc(iw/2)*2:trunc(ih/2)*2' -c:v libx264 -crf 17 -pix_fmt yuv420p -movflags +faststart "$sal/$nombre.mp4"; python3 "$aqui/sonido.py" "$spec" --salida "$sal" --video "$sal/$nombre.mp4"; echo "VÍDEO $sal/$nombre.mp4 ($n fotogramas, $p procesos)"
