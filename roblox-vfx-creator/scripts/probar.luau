-- lune run probar.luau DIR   (DIR contiene Datos.luau)
-- Recorre el efecto entero sin Studio: usa las clases y propiedades reales de Roblox y comprueba que no quede nada suelto.
-- No comprueba el aspecto: eso se mira en Blender y, con permiso, en Studio.
local fs, luau, process, roblox, task = require("@lune/fs"), require("@lune/luau"), require("@lune/process"), require("@lune/roblox"), require("@lune/task")
local dir = process.args[1] or error("Falta la carpeta exportada")
local aqui = debug.info(1, "s"):gsub('^%[string "', ""):gsub('"%]$', ""):gsub("[^/]*$", "")
local V3 = roblox.Vector3
local game = roblox.Instance.new("DataModel")
local workspace = game:GetService("Workspace")
local emitidas, movidas, sinMallas, vivas = 0, 0, false, 0
roblox.implementMethod("ParticleEmitter", "Emit", function(_, n) assert(n >= 1 and n == math.floor(n), "Emit con " .. tostring(n)); emitidas += n end)
roblox.implementMethod("WorldRoot", "BulkMoveTo", function(_, l, c) assert(#l == #c, "BulkMoveTo: listas distintas"); for i, p in l do assert(c[i].Position.Magnitude < 1e5, "posición disparada"); p.CFrame = c[i] end; movidas += #l end)
roblox.implementMethod("AssetService", "CreateEditableMesh", function()
	if sinMallas then return nil end
	local m = { v = {}, t = 0, uv = 0 }
	vivas += 1
	function m:Destroy() vivas -= 1 end
	function m:AddVertex(p) table.insert(self.v, p); return #self.v end
	function m:AddUV() self.uv += 1; return self.uv end
	function m:AddTriangle(a, b, c) assert(self.v[a] and self.v[b] and self.v[c], "triángulo con vértice inexistente"); assert(a ~= b and b ~= c and a ~= c, "triángulo degenerado"); self.t += 1; return self.t end
	function m:SetFaceUVs(_, l) assert(#l == 3) end
	function m:AddColor(c, alfa)
		assert(alfa == 1 and c.R >= 0 and c.R <= 1)
		self.colores = (self.colores or 0) + 1
		return self.colores
	end
	function m:SetFaceColors(f, l)
		assert(f <= self.t and #l == 3)
		for _, id in l do assert(id >= 1 and id <= self.colores) end
	end
	return m
end)
local mallas, triangulos = 0, 0
roblox.implementMethod("AssetService", "CreateDataModelContentAsync", function(_, m) return "Success", m end)
roblox.implementMethod("AssetService", "CreateMeshPartAsync", function(_, m)
	assert(m.t > 0 and m.t <= 20000, "malla con " .. m.t .. " triángulos")
	mallas += 1; triangulos += m.t
	local lo, hi = V3.new(1e9, 1e9, 1e9), V3.new(-1e9, -1e9, -1e9)
	for _, p in m.v do lo, hi = lo:Min(p), hi:Max(p) end
	local p = roblox.Instance.new("MeshPart"); p.Size = hi - lo; return p
end)
local Azar = {}
Azar.__index = Azar
function Azar.new(s) return setmetatable({ s = s % 2147483647 }, Azar) end
function Azar:NextNumber(a, b) self.s = (self.s * 48271 + 11) % 2147483647; local x = self.s / 2147483647; return (a or 0) + ((b or 1) - (a or 0)) * x end
function Azar:NextInteger(a, b) return math.floor(self:NextNumber(a, b + 0.999)) end
function Azar:NextUnitVector() return V3.new(self:NextNumber(-1, 1), self:NextNumber(-1, 1), self:NextNumber(-1, 1) + 0.001).Unit end
local ent = { game = game, workspace = workspace, Random = Azar, Content = { fromObject = function(o) return o end }, warn = warn, task = task }
for _, k in { "Instance", "Vector3", "Vector2", "CFrame", "Color3", "ColorSequence", "ColorSequenceKeypoint", "NumberSequence", "NumberSequenceKeypoint", "NumberRange", "UDim2" } do ent[k] = roblox[k] end
ent.Enum = setmetatable({ CreateContentResult = { Success = "Success" } }, { __index = function(_, k) return roblox.Enum[k] end })
local function carga(r) return luau.load(fs.readFile(r), { debugName = r, environment = ent })() end
local Efecto, D = carga(aqui .. "../roblox/Efecto.luau"), carga(dir .. "/Datos.luau")
local peor, comparados = 0, 0
for id, A in D.actores do
	local instantes = {}
	for _, m in A.muestras do
		local t, miembro = m[1], m[2]
		if not instantes[t] then
			instantes[t] = Efecto._marcos(A, t)
			local cuenta = 0
			for _ in instantes[t] do cuenta += 1 end
			assert(cuenta == (A.articulado and 11 or 6), id .. " incompleto")
		end
		local cf = assert(instantes[t][miembro], id .. "." .. miembro .. " ausente o repetido")
		instantes[t][miembro] = nil
		comparados += 1
		local b = roblox.CFrame.new(m[3], m[4], m[5], m[6], m[7], m[8], m[9])
		local d = (cf.Position - b.Position).Magnitude + (cf.LookVector - b.LookVector).Magnitude + (cf.UpVector - b.UpVector).Magnitude
		peor = math.max(peor, d)
		assert(d < 0.02, string.format("%s.%s no coincide con Blender en %.2f s (error %.3f)", id, m[2], m[1], d))
	end
	assert(next(instantes), id .. " sin muestras")
	for t, pendientes in instantes do
		assert(not next(pendientes), string.format("faltan muestras de %s en %.4f", id, t))
	end
end
for _, m in D.muestrasCamara do
	local p, o, f = Efecto._encuadre(D, m[1])
	local d = (p - V3.new(m[2], m[3], m[4])).Magnitude + (o - V3.new(m[5], m[6], m[7])).Magnitude + math.abs(f - m[8])
	assert(d < 0.02, string.format("la cámara no coincide con Blender en %.2f s (error %.3f)", m[1], d))
	peor = math.max(peor, d)
end
do -- la pausa del golpe no puede dar saltos ni ir hacia atrás
	local antes = 0
	for i = 0, math.floor(Efecto.duracion(D) * 240) do local t = Efecto.reloj(D, i / 240); assert(t >= antes and t - antes < 0.0065, "el reloj salta"); antes = t end
	assert(math.abs(antes - D.duracion) < 0.01, "el reloj no llega al final")
end
print(string.format("%d marcos comparados con Blender (error máximo %.4f)", comparados, peor))
local Lighting = game:GetService("Lighting")
Lighting.ClockTime, Lighting.Brightness = 14, 2
local function llevaArma(actor)
	local piezas = actor.aspecto and actor.aspecto.piezas
	local luz = piezas and piezas[#piezas]
	return luz and luz[1] == (actor.articulado and "abd" or "bd") and luz[13] == 1 and luz[14] ~= nil
end
for _, calidad in { "Bajo", "Alto" } do
	emitidas, movidas, mallas, triangulos = 0, 0, 0, 0
	local gui = roblox.Instance.new("Folder")
	local ids = {}
	if calidad == "Alto" then for _, k in { "sello0", "sello1", "sello2", "remolino", "glifos", "estrella", "vetas", "astro" } do ids[k] = "rbxassetid://1" end end
	local e = Efecto.crear(D, { interfaz = gui, texturas = ids, calidad = calidad, origen = roblox.CFrame.new(100, 20, -50) * roblox.CFrame.Angles(0, 1, 0), reducir = calidad == "Bajo" })
	local raiz = workspace:FindFirstChild("Efecto_" .. D.nombre)
	local partes, luces, t0 = 0, 0, os.clock()
	for _, d in raiz:GetDescendants() do if d:IsA("BasePart") then partes += 1 elseif d:IsA("Light") then luces += 1 end end
	do
		local agujas, armas = 0, 0
		local esperadas, armados = 0, 0
		for _, actor in D.actores do if llevaArma(actor) then armados += 1 end end
		for _, c in D.capas do
			if c.tipo == "cristales" and (c.n or 26) > 0 then
				esperadas += math.max(1, math.round((c.n or 26) * (calidad == "Alto" and 1 or 0.375)))
			end
		end
		for _, p in raiz:GetDescendants() do
			if p.Name == "Cristal" then assert(p:IsA("MeshPart")); agujas += 1 end
			if p.Name:match("^Arma_") then armas += 1 end
		end
		assert(armas == 4 * armados and agujas == esperadas, "faltan armas o cristales")
	end
	for i = 0, math.floor(D.duracion * 30) do
		local cf, f = e.paso(i / 30)
		assert(cf.Position.Magnitude < 1e4 and f > 5 and f < 120, "cámara fuera de rango en " .. i / 30)
	end
	local ms = (os.clock() - t0) / (D.duracion * 30) * 1000
	e.destruir()
	assert(not workspace:FindFirstChild("Efecto_" .. D.nombre), "queda la carpeta del efecto")
	assert(#gui:GetChildren() == 0, "queda interfaz en pantalla")
	assert(#Lighting:GetChildren() == 0, "quedan efectos en Lighting")
	assert(Lighting.ClockTime == 14 and math.abs(Lighting.Brightness - 2) < 1e-6, "no restaura la luz del juego")
	print(string.format("%s: %d piezas, %d mallas (%d triángulos), %d luces, %d partículas en total, %.1f ms por paso en Lune", calidad, partes, mallas, triangulos, luces, emitidas, ms))
end
-- Un modelo R15 de prueba permite comprobar centros, manos, pies y rastro sin Studio.
for id, actor in D.actores do
	if not actor.articulado then continue end
	local modelo, datos = roblox.Instance.new("Model"), table.clone(D)
	for _, nombre in { "Head", "UpperTorso", "LowerTorso", "LeftUpperArm", "LeftLowerArm", "LeftHand",
		"RightUpperArm", "RightLowerArm", "RightHand", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
		"RightUpperLeg", "RightLowerLeg", "RightFoot" } do
		local p = roblox.Instance.new("Part")
		p.Name, p.Parent = nombre, modelo
	end
	datos.nombre, datos.actores = "avatar", { [id] = actor }
	datos.capas = { { tipo = "rastro", t = { 0.1, 0.3 }, de = { id, "abi" } } }
	local e = Efecto.crear(datos, { [id] = modelo })
	-- Con línea de contorno, cada actor va dentro de su propio modelo.
	local function casa() return workspace.Efecto_avatar:FindFirstChild("Actor_" .. id) or workspace.Efecto_avatar end
	local copia = casa():FindFirstChildOfClass("Model")
	assert(copia, "no se clonó el modelo R15")
	local rastro = copia.LeftLowerArm:FindFirstChildOfClass("Trail")
	e.paso(0.2)
	local f = Efecto._marcos(actor, 0.2)
	local function coincide(p, m, y, z)
		assert((p.CFrame.Position - f[m] * V3.new(0, y, z or 0)).Magnitude < 0.001, p.Name)
	end
	coincide(copia.UpperTorso, "torso", 0.32)
	coincide(copia.LowerTorso, "cadera", -0.64)
	coincide(copia.LeftHand, "abi", -0.98, -0.02)
	coincide(copia.RightFoot, "ppd", -0.8, -0.2)
	local centro = (rastro.Attachment0.Position + rastro.Attachment1.Position) / 2
	assert(rastro.Enabled and (copia.LeftLowerArm.CFrame * centro - f.abi * V3.new(0, -1.18, 0)).Magnitude < 0.001, "rastro fuera del puño")
	e.paso(0.4)
	assert(not rastro.Enabled, "rastro fuera del intervalo")
	local conArma = llevaArma(actor)
	for _, t in { 1.5, 3.4, 6.98 } do
		e.paso(t)
		local abd = Efecto._marcos(actor, t).abd
		local n = 0
		for _, p in casa():GetChildren() do
			if not p:IsA("BasePart") then continue end
			if p.Name == "Filo" then -- espada sencilla: tiene que ir en la mano
				assert(actor.arma, "espada que nadie ha pedido")
				local mano = p.CFrame:PointToObjectSpace(abd * V3.new(0, -1.05, 0))
				assert(math.abs(mano.X) < 0.4 and math.abs(mano.Z) < 0.4 and math.abs(mano.Y) < 2.6, "la espada no está en la mano")
				continue
			end
			n += 1
			local i = tonumber(p.Name:match("^Arma_(%d)$"))
			assert(i and conArma and p:IsA("MeshPart") and p.Transparency == 0, "pieza ajena al avatar")
			local piezas = actor.aspecto.piezas
			local q = piezas[#piezas - 4 + i]
			local cf = abd * roblox.CFrame.new(q[2], q[3], q[4], q[8], q[9], q[10], q[11])
			assert((cf.Position - p.CFrame.Position).Magnitude + (cf.UpVector - p.CFrame.UpVector).Magnitude < 0.001, "arma descolgada de " .. id)
			assert((p.Size - V3.new(q[5], q[6], q[7])).Magnitude < 0.001)
		end
		assert(n == (conArma and 4 or 0), "cantidad de piezas de arma en " .. id)
	end
	e.destruir()
	if conArma then
		sinMallas = true
		e = Efecto.crear(datos, { [id] = modelo })
		e.paso(1.5)
		local mango = casa().Arma_1
		assert(mango:IsA("Part") and mango.Size.Z < 0.3 and mango.Size.Y > 1.5, "mango de repuesto")
		local mano = Efecto._marcos(actor, 1.5).abd * V3.new(0, -1, -0.05)
		local agarre = mango.CFrame:PointToObjectSpace(mano)
		assert(math.abs(agarre.Z) < 0.01 and math.abs(agarre.Y) < mango.Size.Y / 2, "agarre de repuesto")
		e.destruir()
		sinMallas = false
	end
	modelo:Destroy()
end
-- Dos brotes comparten un prisma. El segundo permanece en pie tras la rotura del primero.
for _, repuesto in { false, true } do
	sinMallas = repuesto
	local datos, antes = table.clone(D), mallas
	datos.nombre, datos.actores = "agujas", {}
	datos.lugar = nil
	datos.capas = {
		{ tipo = "cristales", t = 0, pos = { 0, 0, 0 }, n = 1, rompe = 1 },
		{ tipo = "cristales", t = 0.6, pos = { 20, 0, 0 }, n = 1 },
	}
	local e = Efecto.crear(datos, { calidad = "Alto" })
	local p, b = table.unpack(workspace.Efecto_agujas:GetChildren())
	assert(p:IsA(repuesto and "WedgePart" or "MeshPart") and p.ClassName == b.ClassName)
	assert(mallas - antes == (repuesto and 0 or 1), "se duplicó la malla de cristal")
	e.paso(0)
	assert(p.Transparency == 1 and b.Transparency == 1)
	e.paso(0.15)
	if p.Transparency == 1 then p, b = b, p end
	local rebote = p.Size.Y
	e.paso(0.5)
	assert(p.Transparency == 0 and b.Transparency == 1 and rebote > p.Size.Y, "brote sin rebote")
	e.paso(1)
	local tam, pos = p.Size.Y, p.CFrame.Position
	e.paso(1.3)
	assert(p.Transparency == 0 and p.Size.Y < tam * 0.55 and (p.CFrame.Position - pos).Magnitude > 0.5, "esquirla inmóvil")
	e.paso(2.51)
	assert(p.Transparency == 1 and b.Transparency == 0, "fin de esquirlas")
	e.paso(0.9)
	assert(p.Transparency == 0 and math.abs(p.Size.Y - tam) < 0.001, "vuelta al reposo")
	e.destruir()
	sinMallas = false
end
do
	local datos, normal = table.clone(D), {}
	datos.nombre, datos.actores, datos.duracion = "rocas", {}, 3
	datos.lugar = nil
	for _, escala in { 1, 4.4, 5 } do
		datos.capas = { { tipo = "escombros", t = 0, n = 6, pos = { 0, 0, 0 }, vel = 10, tam = escala } }
		local e = Efecto.crear(datos, { calidad = "Alto" })
		e.paso(1.5)
		for i, p in workspace.Efecto_rocas:GetChildren() do
			normal[i] = normal[i] or p.Size
			assert((p.Size - normal[i] * escala).Magnitude < 0.001, "tam de escombros")
			assert(math.abs(p.CFrame.Position.Y - p.Size.X * 0.22) < 0.001, "apoyo de escombros")
		end
		assert(#normal == 6)
		e.destruir()
	end
end
-- Prueba aislada de las capas opcionales sin cambiar el contrato exportado.
do
	local datos = table.clone(D)
	datos.nombre, datos.actores, datos.sacudidas = "capas", {}, { { 1, 1, 0.3 } }
	datos.capas = {
		{ tipo = "caen", t = { 0, 2 }, n = 3, textura = "petalo" },
		{ tipo = "imagen", t = { 0, 2 }, textura = "imagen_1", entra = "barrido", fps = 1 },
		{ tipo = "escudo", t = { 0, 2 }, radio = 4, pos = { 0, 0, 0 }, golpes = { { 1, 90 } } },
	}
	local ids = { imagen_1 = { "rbxassetid://1", "rbxassetid://2" }, escudo = "rbxassetid://3" }
	local e = Efecto.crear(datos, { texturas = ids, calidad = "Alto" })
	local raiz = workspace:FindFirstChild("Efecto_capas")
	local _, f = e.paso(1)
	local _, _, original = Efecto._encuadre(datos, 1)
	assert(math.abs(f - original + 7) < 1e-4, "zoom de impacto")
	local rayos, imagen, copos = 0, false, 0
	for _, p in raiz:GetDescendants() do
		if p:IsA("Beam") and p.Enabled then
			assert(p.Attachment0.Position.Z < -3, "impacto fuera del escudo")
			rayos += 1
		elseif p:IsA("BillboardGui") and p.Enabled then copos += 1
		elseif p:IsA("SurfaceGui") then imagen = p.Enabled and p.ImageLabel.Image == ids.imagen_1[2] end
	end
	assert(rayos > 0 and imagen and copos == 3, "faltan capas opcionales")
	e.paso(2)
	for _, p in raiz:GetDescendants() do
		if p:IsA("Beam") or p:IsA("BillboardGui") or p:IsA("SurfaceGui") then assert(not p.Enabled, "capa fuera de tiempo") end
	end
	e.destruir()
end
print("BIEN", D.nombre)
