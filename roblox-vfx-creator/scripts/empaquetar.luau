-- lune run empaquetar.luau EXPORTADO [EXPORTADO2 ...] SALIDA.rbxl
-- Crea una place lista para abrir en Roblox Studio y darle a Play. No hace falta que Studio esté abierto ni conectado.
local fs, process, roblox = require("@lune/fs"), require("@lune/process"), require("@lune/roblox")
local salida = process.args[#process.args]
assert(#process.args >= 2 and salida:match("%.rbxlx?$"), "uso: empaquetar.luau EXPORTADO [...] SALIDA.rbxl")
local aqui = debug.info(1, "s"):gsub('^%[string "', ""):gsub('"%]$', ""):gsub("[^/]*$", "")
local I, V3 = roblox.Instance, roblox.Vector3
local game = I.new("DataModel")
local function nuevo(clase, nombre, padre, props)
	local x = I.new(clase)
	x.Name = nombre
	for k, v in props or {} do x[k] = v end
	x.Parent = padre
	return x
end
local ws, RS, SSS = game:GetService("Workspace"), game:GetService("ReplicatedStorage"), game:GetService("ServerScriptService")
local SPS = nuevo("StarterPlayerScripts", "StarterPlayerScripts", game:GetService("StarterPlayer"))
nuevo("Part", "Suelo", ws, { Size = V3.new(512, 4, 512), CFrame = roblox.CFrame.new(0, -2, 0), Anchored = true, Color = roblox.Color3.fromRGB(110, 112, 118) })
nuevo("SpawnLocation", "Salida", ws, { Size = V3.new(8, 1, 8), CFrame = roblox.CFrame.new(0, 0.5, 40), Anchored = true, Neutral = true })
nuevo("ModuleScript", "Efecto", RS, { Source = fs.readFile(aqui .. "../roblox/Efecto.luau") })
local datos, mallas, nombres = nuevo("Folder", "Efectos", RS), nuevo("Script", "PrepararMallas", SSS), {}
for i = 1, #process.args - 1 do
	local d = process.args[i]
	local texto = fs.readFile(d .. "/Datos.luau")
	local n = assert(texto:match('nombre = "([^"]+)"'), "Datos sin nombre: " .. d)
	table.insert(nombres, n)
	nuevo("ModuleScript", n, datos, { Source = texto })
	local casa = nuevo("Folder", n, mallas)
	for _, f in fs.readDir(d .. "/Mallas") do nuevo("ModuleScript", (f:gsub("%.luau$", "")), casa, { Source = fs.readFile(d .. "/Mallas/" .. f) }) end
end
mallas.Source = [[-- El servidor monta la geometría de Blender una vez; cada jugador la recibe hecha.
local RS = game:GetService("ReplicatedStorage")
local Efecto = require(RS:WaitForChild("Efecto"))
for _, casa in script:GetChildren() do
	task.spawn(function() Efecto.preparar(require(RS.Efectos:WaitForChild(casa.Name)), casa) end)
end
]]
nuevo("LocalScript", "Muestra", SPS, { Source = [[-- Con una escena, la reproduce sola; con varias, pone un botón para cada una. En tu juego, llama a Efecto.reproducir donde lo necesites.
local RS, Players = game:GetService("ReplicatedStorage"), game:GetService("Players")
local Efecto, casa = require(RS:WaitForChild("Efecto")), RS:WaitForChild("Efectos")
if #casa:GetChildren() == 1 then -- una sola escena: empieza sola y se repite, sin botones
	local D = require(casa:GetChildren()[1])
	while true do
		local fin = false
		Efecto.reproducir(D, { origen = CFrame.new(0, 0.05, 0), calidad = "Alto", ocultarJugadores = true, alMarcar = function(q) if q == "fin" then fin = true end end })
		repeat task.wait() until fin
		task.wait(3)
	end
end
local gui = Instance.new("ScreenGui")
gui.Name, gui.ResetOnSpawn, gui.Parent = "MuestraEfectos", false, Players.LocalPlayer:WaitForChild("PlayerGui")
local lista = Instance.new("Frame")
lista.AnchorPoint, lista.Position, lista.Size, lista.BackgroundTransparency, lista.Parent = Vector2.new(0.5, 1), UDim2.new(0.5, 0, 1, -24), UDim2.fromOffset(640, 48), 1, gui
local orden = Instance.new("UIListLayout")
orden.FillDirection, orden.HorizontalAlignment, orden.Padding, orden.Parent = Enum.FillDirection.Horizontal, Enum.HorizontalAlignment.Center, UDim.new(0, 12), lista
local ocupado = false
local function boton(texto, D, dentro)
	local b = Instance.new("TextButton")
	b.Size, b.Text, b.TextSize, b.FontFace = UDim2.fromOffset(200, 48), texto, 18, Font.fromEnum(Enum.Font.GothamMedium)
	b.BackgroundColor3, b.TextColor3, b.Parent = Color3.fromRGB(28, 30, 36), Color3.new(1, 1, 1), lista
	Instance.new("UICorner").Parent = b
	b.Activated:Connect(function()
		if ocupado then return end
		ocupado, lista.Visible = true, false
		Efecto.reproducir(D, { origen = CFrame.new(0, 0.05, 0), calidad = "Alto", camara = not dentro, ocultarJugadores = not dentro,
			alMarcar = function(q) if q == "fin" then ocupado, lista.Visible = false, true end end })
	end)
end
for _, m in casa:GetChildren() do
	local D = require(m)
	task.spawn(Efecto.cargar, D)
	boton("Ver " .. m.Name, D, false)
	if not next(D.actores) then boton("Estar dentro", D, true) end
end
]] })
fs.writeFile(salida, roblox.serializePlace(game, salida:match("%.rbxlx$") ~= nil))
print("PLACE " .. salida .. " con " .. table.concat(nombres, ", "))
