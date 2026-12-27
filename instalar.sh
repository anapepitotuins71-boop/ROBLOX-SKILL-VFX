#!/bin/bash
# Enlaza la skill en Claude Code, Codex y Antigravity. No borra ni sobrescribe nada.
s="$(cd "$(dirname "$0")" && pwd)/roblox-vfx-creator"
for d in "$HOME/.claude/skills" "$HOME/.agents/skills" "$HOME/.gemini/config/skills"; do
	mkdir -p "$d"
	if [ -e "$d/roblox-vfx-creator" ] || [ -L "$d/roblox-vfx-creator" ]; then echo "ya existe, no lo toco: $d/roblox-vfx-creator"; else ln -s "$s" "$d/roblox-vfx-creator" && echo "instalada en $d"; fi
done
