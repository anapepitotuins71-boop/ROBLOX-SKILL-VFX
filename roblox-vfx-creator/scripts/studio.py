"""Lleva el efecto a Roblox Studio y lo compara con Blender. Es el paso que decide si algo está terminado.

  python3 studio.py montar   EXPORTADO              deja el efecto listo en la place abierta: se ve al darle a Play
  python3 studio.py comparar efecto.json EXPORTADO --tiempos 1.9,4.1 --salida DIR   mismo instante en Blender (arriba) y en Roblox (abajo)
  python3 studio.py fluidez  EXPORTADO              fps, peor fotograma y tirones durante el efecto entero

Necesita Studio abierto con «Enable Studio as MCP server». El programa puente se busca solo; si no aparece, ponlo en ROBLOX_MCP.
Por seguridad solo escribe en una place sin publicar, salvo que se pase --place NOMBRE."""
import argparse, base64, glob, json, os, queue, shlex, subprocess, sys, threading, time

AQUI = os.path.dirname(os.path.abspath(__file__)); q = lambda t: "[==[\n" + t + "]==]"


class Puente:
    def __init__(s):
        c = os.environ.get("ROBLOX_MCP") or next((r for r in (os.path.expanduser("~/.local/bin/roblox-studio-mcp"),) if os.path.exists(r)), None)
        if not c: raise SystemExit("No encuentro el puente MCP de Roblox Studio. Pon su orden en la variable ROBLOX_MCP.")
        s.p = subprocess.Popen(shlex.split(c), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8", bufsize=1); s.q = queue.Queue(); s.n = 0
        threading.Thread(target=lambda: [s.q.put(l) for l in s.p.stdout], daemon=True).start()
        s.pide("initialize", dict(protocolVersion="2025-06-18", capabilities={}, clientInfo=dict(name="vfx", version="1"))); s.p.stdin.write(json.dumps(dict(jsonrpc="2.0", method="notifications/initialized", params={})) + "\n"); s.p.stdin.flush()
    def pide(s, m, p=None, espera=60):
        s.n += 1; s.p.stdin.write(json.dumps(dict(jsonrpc="2.0", id=s.n, method=m, params=p or {})) + "\n"); s.p.stdin.flush(); fin = time.time() + espera
        while True:
            try: l = s.q.get(timeout=max(.1, fin - time.time())).strip()
            except queue.Empty: raise SystemExit("Studio no contesta. ¿Está abierto y con el servidor MCP activado?")
            if l.startswith("{"):
                r = json.loads(l)
                if r.get("id") == s.n and "method" not in r: return r.get("result", r.get("error"))
    def usa(s, h, espera=60, **a): return s.pide("tools/call", dict(name=h, arguments=a), espera)
    def texto(s, h, espera=60, **a): r = s.usa(h, espera, **a); return "\n".join(c.get("text", "") for c in r.get("content", [])) if "content" in r else json.dumps(r)
    def elige(s, place):
        L = json.loads(s.texto("list_roblox_studios"))["studios"]; L = [x for x in L if (x["name"] == place if place else not x.get("persistedToCloud", False))]
        if not L: raise SystemExit("No hay ninguna place de prueba abierta (sin publicar). Abre una nueva o indica --place NOMBRE.")
        s.id = L[0]["id"]; return L[0]["name"]
    def lua(s, c, dm="Edit", espera=60): return s.texto("execute_luau", espera, studio_id=s.id, datamodel_type=dm, code=c)
    def juega(s, v): return s.texto("start_stop_play", 60, studio_id=s.id, is_start=v)
    def cierra(s): s.p.stdin.close(); s.p.terminate()


class Turno:
    """Studio es de uno en uno: quien entra deja una marca y la quita al salir."""
    def __enter__(s):
        for _ in range(20):
            try: os.mkdir("/tmp/studio.lock"); return s
            except FileExistsError: time.sleep(1)
        raise SystemExit("Otro agente está usando Studio (/tmp/studio.lock).")
    def __exit__(s, *_): os.rmdir("/tmp/studio.lock")


SERVIDOR = '''-- Prepara las mallas de Blender para todos los jugadores. Generado por la skill roblox-vfx-creator.
local RS = game:GetService("ReplicatedStorage")
local E = RS:WaitForChild("%(n)s")
require(E.Efecto).preparar(require(E.Datos), script:WaitForChild("Mallas"))
'''
CLIENTE = '''-- Reproduce el efecto en bucle para verlo. En tu juego, llama a Efecto.reproducir donde lo necesites.
local E = game:GetService("ReplicatedStorage"):WaitForChild("%(n)s")
local Efecto, D = require(E:WaitForChild("Efecto")), require(E:WaitForChild("Datos"))
game:GetService("ReplicatedStorage"):WaitForChild("EfectoMallas_" .. D.nombre, 20)
while script:GetAttribute("Parar") ~= true do
	local listo, n, peor, tirones, t0, seg = false, 0, 0, 0, nil, 0
	local c = game:GetService("RunService").PreRender:Connect(function(dt)
		if not t0 then t0 = os.clock() + 0.5 return end
		if os.clock() < t0 then return end
		n += 1; seg += dt; peor = math.max(peor, dt); if dt > 1 / 30 then tirones += 1 end
	end)
	Efecto.reproducir(D, { origen = CFrame.new(0, %(alto)s, 0), calidad = "Alto", ocultarJugadores = true, alMarcar = function(q) if q == "fin" then listo = true end end })
	repeat task.wait() until listo
	c:Disconnect()
	print(string.format("[VFX] %%.1f fps, peor fotograma %%.0f ms, %%d de %%d por encima de 33 ms", n / seg, peor * 1000, tirones, n))
	task.wait(2)
end
'''


def montar(p, d, muestra=True):
    """Un paquete en ReplicatedStorage (Efecto y Datos), las mallas solo en el servidor y un script de muestra."""
    import re
    datos = open(os.path.join(d, "Datos.luau")).read(); n = "VFX_" + re.search(r'nombre = "([^"]+)"', datos).group(1); M = sorted(glob.glob(os.path.join(d, "Mallas", "M*.luau"))); r = dict(n=n, alto=.5)
    p.lua(f'''for _, s in {{ game.ReplicatedStorage, game.ServerScriptService, game.StarterPlayer.StarterPlayerScripts }} do for _, x in s:GetChildren() do if x:GetAttribute("VFX") then x:Destroy() end end end
local f = Instance.new("Folder") f.Name = "{n}" f:SetAttribute("VFX", true)
for k, t in {{ Efecto = {q(open(os.path.join(AQUI, "..", "roblox", "Efecto.luau")).read())}, Datos = {q(datos)} }} do local m = Instance.new("ModuleScript") m.Name = k m.Source = t m.Parent = f end f.Parent = game.ReplicatedStorage
local s = Instance.new("Script") s.Name = "{n}_Mallas" s:SetAttribute("VFX", true) s.Source = {q(SERVIDOR % r)} local c = Instance.new("Folder") c.Name = "Mallas" c.Parent = s s.Parent = game.ServerScriptService
local l = Instance.new("LocalScript") l.Enabled = {str(muestra).lower()} l.Name = "{n}_Muestra" l:SetAttribute("VFX", true) l.Source = {q(CLIENTE % r)} l.Parent = game.StarterPlayer.StarterPlayerScripts return "ok"''')
    for m in M: p.lua(f'local m = Instance.new("ModuleScript") m.Name = "{os.path.basename(m)[:-5]}" m.Source = {q(open(m).read())} m.Parent = game.ServerScriptService["{n}_Mallas"].Mallas return "ok"')
    v = p.lua(f'local a, b = game.ReplicatedStorage:FindFirstChild("{n}"), game.ServerScriptService:FindFirstChild("{n}_Mallas") return a and b and (#a.Efecto.Source .. " " .. #a.Datos.Source .. " " .. #b.Mallas:GetChildren()) or "falta"')
    if v.split()[-1:] != [str(len(M))]: raise SystemExit("No se montó bien en Studio: " + v)
    return n


def consola(p): return [l for l in p.texto("get_console_output", 60, studio_id=p.id).splitlines() if any(k in l for k in ("[VFX]", "[Efecto]", "VFX_", "memory budget"))]


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("orden", choices=("montar", "comparar", "fluidez")); a.add_argument("rutas", nargs="+"); a.add_argument("--tiempos", default="1,2,3,4"); a.add_argument("--salida", default="."); a.add_argument("--place"); a.add_argument("--ancho", type=int, default=640); a.add_argument("--sin_blender", action="store_true"); o = a.parse_args(); exp = o.rutas[-1]
    ts = [float(t) for t in o.tiempos.split(",")]; os.makedirs(o.salida, exist_ok=True); bl = None
    if o.orden == "comparar" and not o.sin_blender: bl = subprocess.Popen(["blender", "-b", "--python-exit-code", "1", "-P", os.path.join(AQUI, "vfx.py"), "--", os.path.abspath(o.rutas[0]), "--salida", os.path.abspath(o.salida), "--tiempos", o.tiempos, "--columnas", str(len(ts)), "--ancho", str(o.ancho), "--nombre", "blender", "--muestras", "10"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    with Turno():
        p = Puente()
        try:
            print("place:", p.elige(o.place)); n = montar(p, exp, o.orden != "comparar"); print("montado:", n)
            if o.orden == "montar": return
            try:
                p.juega(True); time.sleep(2)
                if o.orden == "fluidez":
                    fin = time.time() + 75; L = []
                    while time.time() < fin and sum("[VFX]" in l for l in L) < 2: time.sleep(3); L = consola(p)
                    print("\n".join(L[-12:])); return
                print(p.lua('''for _, x in workspace:GetChildren() do if x.Name:match("^Efecto_") then return "AVISO: otro script ya está reproduciendo " .. x.Name .. "; desactívalo o la comparación no vale" end end return "sin otros efectos en marcha"''', "Client"))
                print(p.lua(f'''for _, x in game.Lighting:GetChildren() do if x:IsA("PostEffect") or x:IsA("Atmosphere") or x:IsA("Sky") then x:Destroy() end end
local ch = game.Players.LocalPlayer.Character for _, x in ch and ch:GetDescendants() or {{}} do if x:IsA("BasePart") or x:IsA("Decal") then x.Transparency = 1 end end
local R = game.ReplicatedStorage local E, D = require(R["{n}"].Efecto), require(R["{n}"].Datos) local casa = R:WaitForChild("EfectoMallas_" .. D.nombre, 10)
local t = os.clock() while casa and not casa:GetAttribute("Lista") and os.clock() - t < 25 do task.wait() end t = os.clock() E.cargar(D, 4) local pre = os.clock() - t
t = os.clock() _G.E, _G.D, _G.e = E, D, E.crear(D, {{ origen = CFrame.new(0, .5, 0), calidad = "Alto" }}) local m, k = 0, 0
for _, x in workspace["Efecto_" .. D.nombre]:GetDescendants() do if x:IsA("MeshPart") then m += 1 elseif x:IsA("BasePart") then k += 1 end end
return string.format("mallas listas %s (%s, fallos %s); en escena %d mallas y %d piezas; montar %.0f ms; precarga %.2f s", tostring(casa and casa:GetAttribute("Lista")), tostring(casa and casa:GetAttribute("Total")), tostring(casa and casa:GetAttribute("Fallos")), m, k, (os.clock() - t) * 1000, pre)''', "Client", 70)); ant = 0.0; fotos = []
                for i, real in enumerate(ts):
                    r = p.lua(f'''local D, e = _G.D, _G.e local ini = os.clock() for r = {ant}, {real}, 1 / 60 do e.paso(_G.E.reloj(D, r)) end local ms = (os.clock() - ini) * 1000 / math.max(1, ({real} - {ant}) * 60)
local cf, f = e.paso(_G.E.reloj(D, {real})) local c = workspace.CurrentCamera if _G.con then _G.con:Disconnect() end
_G.con = game:GetService("RunService").PreRender:Connect(function() c.CameraType = Enum.CameraType.Scriptable c.CFrame = cf c.FieldOfView = f end) task.wait({.4 if i == 0 else .1}) return string.format("%.2f ms por paso", ms)''', "Client"); print(real, "s:", r[:200]); ant = real
                    for c in p.usa("screen_capture", studio_id=p.id, datamodel_type="Client", capture_id=f"ScreenCapture_{i + 1}").get("content", []):
                        if c["type"] == "image": f = os.path.join(o.salida, f"roblox_{i:02d}.jpg"); open(f, "wb").write(base64.b64decode(c["data"])); fotos.append(f)
                print("\n".join(consola(p)[-8:]))
            finally:
                p.juega(False)
                if o.orden == "comparar": time.sleep(1); p.lua(f'game.StarterPlayer.StarterPlayerScripts["{n}_Muestra"].Enabled = true return "ok"')  # queda listo para darle a Play
        finally: p.cierra()
    from PIL import Image
    w, h = o.ancho, round(o.ancho * 9 / 32) * 2; tira = Image.new("RGB", (w * len(ts), h * (2 if bl else 1)))
    for i, f in enumerate(fotos):
        im = Image.open(f).convert("RGB"); k = max(w / im.width, h / im.height); im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); x, y = (im.width - w) // 2, (im.height - h) // 2; tira.paste(im.crop((x, y, x + w, y + h)), (w * i, h if bl else 0))
    if bl:
        s = bl.communicate()[0]; f = os.path.join(o.salida, "blender.png")
        if bl.returncode: print(s[-800:]); raise SystemExit("Blender falló")
        tira.paste(Image.open(f).convert("RGB").resize((w * len(ts), h)), (0, 0))
    r = os.path.join(o.salida, "comparacion.png"); tira.save(r); print("COMPARACIÓN", r, "(arriba Blender, abajo Roblox)" if bl else "")


if __name__ == "__main__": main()
