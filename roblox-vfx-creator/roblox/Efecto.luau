--!nonstrict
-- Reproductor de los efectos creados con la skill roblox-vfx-creator. Va en un ModuleScript del cliente.
-- Solo dibuja: el daño, los KO y la validación van en el servidor.
--
-- local Efecto = require(script.Efecto)
-- Efecto.reproducir(require(script.Datos), { origen = CFrame, atacante = Model?, victima = Model?, texturas = {copo = "rbxassetid://..."}?,
--     calidad = "Bajo" | "Medio" | "Alto", camara = true?, reducir = false?, alMarcar = function(nombre) end? })
local AssetService = game:GetService("AssetService")
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local Efecto = {}
local V3, CF, C3 = Vector3.new, CFrame.new, Color3.new
local TAU = math.pi * 2
local TAM = { torso = V3(2, 2, 1), cabeza = V3(1.2, 1.2, 1.2), bi = V3(1, 2, 1), bd = V3(1, 2, 1), pi = V3(1, 2, 1), pd = V3(1, 2, 1) }
local R6 = { torso = "Torso", cabeza = "Head", bi = "Left Arm", bd = "Right Arm", pi = "Left Leg", pd = "Right Leg" }
local R15 = {
	torso = "UpperTorso", cadera = "LowerTorso", cabeza = "Head",
	bi = "LeftUpperArm", bd = "RightUpperArm", abi = "LeftLowerArm", abd = "RightLowerArm",
	pi = "LeftUpperLeg", pd = "RightUpperLeg", ppi = "LeftLowerLeg", ppd = "RightLowerLeg",
}
-- ARTICULADO en los ejes locales de Roblox (derecha, arriba, atrás).
local ART = {
	torso = V3(2.04, 1.36, 1.02), cadera = V3(1.88, 0.74, 0.96), cabeza = TAM.cabeza,
	bi = V3(0.90, 1.06, 0.92), bd = V3(0.90, 1.06, 0.92),
	abi = V3(0.84, 0.92, 0.84), abd = V3(0.84, 0.92, 0.84),
	pi = V3(0.92, 1.08, 0.98), pd = V3(0.92, 1.08, 0.98),
	ppi = V3(0.86, 1.02, 0.88), ppd = V3(0.86, 1.02, 0.88),
}
local CENTRO = { torso = 0.32, cadera = -0.64, cabeza = 0, bi = 0.49, bd = 0.49, abi = -0.40, abd = -0.40, pi = 0.48, pd = 0.48, ppi = -0.49, ppd = -0.49 }
local EXTREMOS = { LeftHand = "abi", RightHand = "abd", LeftFoot = "ppi", RightFoot = "ppd" }
local function caja(f, m, art) return art and f * CF(0, CENTRO[m], 0) or f end
local BASE = "rbxasset://textures/particles/"
local PROPIAS = { copo = BASE .. "sparkles_main.dds", chispa = BASE .. "sparkles_main.dds", destello = BASE .. "sparkles_main.dds", humo = BASE .. "smoke_main.dds", llama = BASE .. "fire_main.dds" }
local CANTIDAD = { Bajo = 0.25, Medio = 0.6, Alto = 1 }

local function suave(x) x = math.clamp(x, 0, 1); return x * x * (3 - 2 * x) end
local function tramo(t, a, b) return suave((t - a) / math.max(1e-6, b - a)) end
local function salida(x) return 1 - (1 - math.clamp(x, 0, 1)) ^ 3 end
local function ventana(t, a, b, e, s) return tramo(t, a, a + (e or 0.25)) * (1 - tramo(t, b - (s or 0.5), b)) end
local function lerp(a, b, k) return a + (b - a) * k end
local function color(c) return C3(c[1], c[2], c[3]) end
local function claro(c, k) return c:Lerp(C3(1, 1, 1), k) end

local function pieza(clase, props)
	local p = Instance.new(clase)
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = true, false, false, false, false
	for k, v in props do p[k] = v end
	return p
end

-- Malla creada al vuelo: no hay que subir nada. Si las API de malla están apagadas devuelve nil y se usa una pieza simple.
local function malla(vertices, triangulos, uvs, tonos)
	local ok, r = pcall(function()
		local em = AssetService:CreateEditableMesh()
		local ids, us, colores = {}, {}, tonos and {}
		for i = 1, #vertices, 3 do table.insert(ids, em:AddVertex(V3(vertices[i], vertices[i + 1], vertices[i + 2]))) end
		if uvs then for i = 1, #uvs, 2 do table.insert(us, em:AddUV(Vector2.new(uvs[i], uvs[i + 1]))) end end
		for i = 1, #triangulos, 3 do
			local a, b, c = triangulos[i], triangulos[i + 1], triangulos[i + 2]
			local f = em:AddTriangle(ids[a], ids[b], ids[c])
			if uvs then em:SetFaceUVs(f, { us[a], us[b], us[c] }) end
			if tonos then
				local idsColor = {}
				for j = i, i + 2 do
					local k = tonos[j]
					colores[k] = colores[k] or em:AddColor(C3(k, k, k), 1)
					table.insert(idsColor, colores[k])
				end
				em:SetFaceColors(f, idsColor)
			end
		end
		return AssetService:CreateMeshPartAsync(Content.fromObject(em), { CollisionFidelity = Enum.CollisionFidelity.Box })
	end)
	if ok and r then
		r.Anchored, r.CanCollide, r.CanQuery, r.CanTouch, r.CastShadow = true, false, false, false, false
		return r
	end
	return nil
end

-- exportar.py añade al final las cuatro mallas de arma_bm (mango, dos metales
-- y luz). «arma» solo indica el filo antiguo. No copiar los guantes del personaje.
local function inicioArma(piezas, miembro)
	local inicio = #piezas - 3
	if inicio < 1 then return nil end
	for i = inicio, #piezas do
		local q = piezas[i]
		if q[1] ~= miembro or not q[14] or not q[15] or q[13] ~= (i == #piezas and 1 or 0) then return nil end
	end
	return inicio
end

-- El exportador ya giró los vértices 145° alrededor de -X. Medir la caja
-- en los ejes del arma evita convertir el mango oblicuo en un tablón.
local function cajaArma(vertices)
	local giro = CFrame.Angles(math.rad(-145), 0, 0)
	local lo, hi = V3(1e6, 1e6, 1e6), V3(-1e6, -1e6, -1e6)
	for i = 1, #vertices, 3 do
		local v = giro:VectorToObjectSpace(V3(vertices[i], vertices[i + 1], vertices[i + 2]))
		lo, hi = lo:Min(v), hi:Max(v)
	end
	return hi - lo, giro * CF((lo + hi) / 2)
end

-- Conserva el avatar en el esqueleto de la escena. Sin modelo usa el aspecto exportado.
local function cuerpo(modelo, raiz, aspecto, art)
	local rig, tam = art and R15 or R6, art and ART or TAM
	local partes, extra, visto = {}, {}, nil
	local telas = {}
	if modelo then
		local hum = modelo:FindFirstChildOfClass("Humanoid")
		local ok, copia = pcall(function()
			if modelo:FindFirstChild(rig.torso) then
				local antes = modelo.Archivable
				modelo.Archivable = true
				local clonado, c = pcall(modelo.Clone, modelo)
				modelo.Archivable = antes
				if not clonado then return nil end
				return c
			end
			return Players:CreateHumanoidModelFromDescriptionAsync(hum:GetAppliedDescription(), art and Enum.HumanoidRigType.R15 or Enum.HumanoidRigType.R6)
		end)
		if ok and copia then visto = copia end
	end
	for m, nombre in rig do
		local p = visto and visto:FindFirstChild(nombre)
		if not p then
			p = pieza("Part", { Parent = raiz, Size = tam[m], Color = C3(0.62, 0.63, 0.66), Material = Enum.Material.SmoothPlastic })
			if m == "cabeza" then local s = Instance.new("SpecialMesh"); s.MeshType = Enum.MeshType.Head; s.Scale = V3(1.25, 1.25, 1.25); s.Parent = p end
		end
		partes[m] = p
	end
	if visto then
		for _, d in visto:GetDescendants() do
			if d:IsA("BasePart") then
				d.Anchored, d.CanCollide, d.CanQuery, d.CanTouch = true, false, false, false
				if d.Name == "HumanoidRootPart" then d.Transparency = 1 end
			elseif d:IsA("LuaSourceContainer") or d:IsA("Humanoid") then
				d:Destroy()
			end
		end
		-- Medir los accesorios en la pose original antes de ajustar las longitudes.
		local anclas = {}
		for m, p in partes do anclas[p] = { m, caja(CF(), m, art) } end
		if art then
			for nombre, m in EXTREMOS do
				local p = visto:FindFirstChild(nombre)
				if p then
					local mano = m == "abi" or m == "abd"
					local centro = mano and CF(0, -0.98, -0.02) or CF(0, -0.80, -0.20)
					anclas[p] = { m, centro }
					table.insert(extra, { p, m, centro })
					p.Size = mano and V3(1.02, 0.66, 1.10) or V3(0.98, 0.42, 1.34)
				end
			end
		end
		for _, d in visto:GetDescendants() do
			if d:IsA("BasePart") and d.Parent:IsA("Accessory") then
				local mejor, dist
				for p in anclas do
					local x = (p.Position - d.Position).Magnitude
					if not dist or x < dist then mejor, dist = p, x end
				end
				local ancla = anclas[mejor]
				table.insert(extra, { d, ancla[1], ancla[2] * mejor.CFrame:ToObjectSpace(d.CFrame) })
			end
		end
		if art then for m, p in partes do p.Size = tam[m] end end
		visto.Parent = raiz
	end
	if aspecto then
		local inicio = inicioArma(aspecto.piezas, art and "abd" or "bd")
		for i, q in aspecto.piezas do
			local arma = inicio and i >= inicio
			if visto and not arma then continue end
			local x = q[14] and malla(q[14], q[15]) or pieza("Part", {})
			local tam = V3(q[5], q[6], q[7])
			local localCF = CF(q[2], q[3], q[4], q[8], q[9], q[10], q[11])
			if arma and x:IsA("Part") then
				local medida, ajuste = cajaArma(q[14])
				tam, localCF = medida, localCF * ajuste
			end
			x.Size, x.Color, x.Parent = tam, color(q[12]), raiz
			x.Material = q[13] > 0 and Enum.Material.Neon or (arma and i > inicio and Enum.Material.Metal or Enum.Material.SmoothPlastic)
			if arma then x.Name = "Arma_" .. (i - inicio + 1) end
			table.insert(extra, { x, q[1], localCF })
		end
		if not visto then
			for m, c in aspecto.colores do partes[m].Color = color(c) end
			for _, q in aspecto.telas do
				local n, l = 7, {}
				for i = 1, n do l[i] = pieza("Part", { Size = V3(q[5] * (1 - 0.35 * i / n), 0.06, q[6] / n + 0.05), Color = color(q[7]), Material = Enum.Material.Fabric, Parent = raiz }) end
				table.insert(telas, { m = q[1], p = V3(q[2], q[3], q[4]), paso = q[6] / n, cae = q[8], l = l, v = {} })
			end
		end
	end
	return partes, extra, telas
end

-- Mismo cálculo que en motor.py (canal, interpola_pose, marcos): curva continua en posición y velocidad, con rebote al llegar.
local GIRO = CFrame.Angles(0, -math.pi / 2, 0)
local PIVOTE = { bi = { V3(-1.5, 0.5, 0), -0.5, 1 }, bd = { V3(1.5, 0.5, 0), -0.5, -1 }, pi = { V3(-0.5, -1, 0), -1, 1 }, pd = { V3(0.5, -1, 0), -1, -1 } }
local RETRASO = { pos = 0, giro = 0, incl = 0, bd = 0, pi = 0.02, pd = 0.03, bi = 0.06, cab = 0.07 }
local function pendiente(ts, xs, k)
	return (xs[k + 1] - xs[k]) / math.max(1e-6, ts[k + 1] - ts[k])
end
local function canal(ts, xs, t, lim, g)
	local n = #ts
	if t <= ts[1] or n == 1 then return xs[1] end
	-- Solo la última clave puede seguir rebotando. Al llegar a la siguiente se apaga.
	local k, fin = 1, n
	while k < fin do
		local medio = math.ceil((k + fin) / 2)
		if ts[medio] <= t then k = medio else fin = medio - 1 end
	end
	local s, edad = 0, t - ts[k]
	local hu = k == n and 1.3 or math.min(1.3, ts[k + 1] - ts[k])
	local antes = k > 1 and pendiente(ts, xs, k - 1) or 0
	if edad > 0 and edad < hu and (k == n or antes * pendiente(ts, xs, k) <= 0) then
		s = math.clamp(g * antes, -lim, lim) * math.sin(14 * edad) * math.exp(-7 * edad) / 14 * (1 - edad / hu) ^ 2
	end
	if k == n then return xs[n] + s end
	local h = ts[k + 1] - ts[k]
	local u, v = edad / h, pendiente(ts, xs, k)
	local luego = k < n - 1 and pendiente(ts, xs, k + 1) or 0
	local m0 = antes * v > 0 and 2 * antes * v / (antes + v) or 0
	local m1 = v * luego > 0 and 2 * v * luego / (v + luego) or (h < 0.3 and 2 * v or math.clamp(g * v, -lim, lim))
	local u2, u3 = u * u, u * u * u
	return xs[k] * (2 * u3 - 3 * u2 + 1) + m0 * h * (u3 - 2 * u2 + u) + xs[k + 1] * (3 * u2 - 2 * u3) + m1 * h * (u3 - u2) + s
end
-- Reordena las claves una sola vez: { tiempos, { canal = { valores } } }
local function prepara(claves)
	local ts, c = {}, {}
	for i, k in claves do
		ts[i] = k[1]
		for n, v in k[2] do
			if type(v) == "number" then v = { v } end
			c[n] = c[n] or {}
			for e, x in v do c[n][e] = c[n][e] or {}; c[n][e][i] = x end
		end
	end
	return { ts = ts, c = c }
end
local function interpola(A, t, p)
	A._c = A._c or prepara(A.poses)
	p = p or {}
	for n, es in A._c.c do
		local lim, g = 300, 0.5
		if n == "pos" then lim, g = 5, 0.18 end
		local q = p[n] or {}
		for e, xs in es do q[e] = canal(A._c.ts, xs, t - (A.articulado and 0 or RETRASO[n] or 0), lim, g) end
		p[n] = q
	end
	local v = A.vaiven
	if v then -- cuerpo colgado: péndulo en cadena sujeto por la cabeza
		local w, f = v[3] * ventana(t, v[1], v[2], 1, 1), 2.7 * (t - v[1])
		local dl = w * math.sin(f)
		local i, q, g = math.rad(p.incl[1]), math.rad(dl), math.rad(p.giro[1])
		p.pos[1] -= math.cos(g) * 1.6 * math.cos(i) * q
		p.pos[3] += math.sin(g) * 1.6 * math.cos(i) * q
		p.pos[2] += 1.6 * math.sin(i) * q
		p.incl[1] += dl
		p.pi[1] += 1.7 * w * math.sin(f - 0.75)
		p.pd[1] += 2.0 * w * math.sin(f - 0.95)
		p.bi[1] += 1.9 * w * math.sin(f - 0.9)
		p.bd[1] += 1.5 * w * math.sin(f - 1.2)
	end
	return p
end
local function calcula(p, t, fase, O, f)
	local r, q, rad = math.sin(t * 1.9 + fase), math.sin(t * 1.13 + fase * 1.7), math.rad
	local art = p.cod ~= nil
	local brazo = (art and 0.5 or 1.4) * math.sin(t * 1.9 + fase - 0.6)
	local base = CF(p.pos[1], p.pos[2] + 0.03 * r, p.pos[3]) * CFrame.Angles(0, rad(p.giro[1] + 1.1 * q), 0) * GIRO * CFrame.Angles(-rad(p.incl[1] + 0.7 * r), 0, 0)
	local torso = art and base * CF(0, -0.35, 0) * CFrame.Angles(0, rad(p.tor[1]), 0) * CF(0, 0.35, 0) or base
	f = f or {}
	f.torso, f.cabeza = torso, torso * CF(0, 1, 0) * CFrame.Angles(0, rad(p.cab[2] + 1.5 * q), 0) * CFrame.Angles(-rad(p.cab[1] - 0.8 * r), 0, 0) * CF(0, 0.6, 0)
	for m, d in PIVOTE do
		local esBrazo = m == "bi" or m == "bd"
		f[m] = (esBrazo and torso or base) * CF(d[1]) * CFrame.Angles(rad(p[m][1] + (esBrazo and brazo or 0)), 0, 0) * CFrame.Angles(0, 0, -rad(p[m][2] * d[3])) * CF(0, d[2], 0)
	end
	if art then
		f.cadera = base
		f.abi = f.bi * CFrame.Angles(rad(p.cod[1]), 0, 0)
		f.abd = f.bd * CFrame.Angles(rad(p.cod[2]), 0, 0)
		f.ppi = f.pi * CFrame.Angles(-rad(p.rod[1]), 0, 0)
		f.ppd = f.pd * CFrame.Angles(-rad(p.rod[2]), 0, 0)
	end
	-- Ningún pie bajo el suelo: sube el cuerpo entero lo justo.
	local bajo = 0
	for m, c in f do
		local s = (art and ART or TAM)[m]
		local y = c.Position.Y + (art and CENTRO[m] * c.UpVector.Y or 0)
		bajo = math.min(bajo, y - (math.abs(c.RightVector.Y) * s.X + math.abs(c.UpVector.Y) * s.Y + math.abs(c.LookVector.Y) * s.Z) / 2)
	end
	if art then -- talón y puntera de la bota
		for _, m in { "ppi", "ppd" } do bajo = math.min(bajo, (f[m] * V3(0, -1.02, 0.50)).Y, (f[m] * V3(0, -1.02, -0.88)).Y) end
	end
	for m, c in f do f[m] = O * (bajo < 0 and c + V3(0, -bajo, 0) or c) end
	return f
end
-- Entre cortes, la cámara recorre una sola curva.
local function planos(K)
	local P = {}
	for _, k in K do
		if k[9] or #P == 0 then table.insert(P, { t = k[1], ts = {}, c = { {}, {}, {}, {}, {}, {}, {} } }) end
		local q = P[#P]
		table.insert(q.ts, k[1])
		for e = 1, 7 do table.insert(q.c[e], k[e + 1]) end
	end
	return P
end
local function encuadre(P, t, v)
	local q = P[1]
	for _, x in P do if x.t <= t then q = x end end
	v = v or {}
	for e = 1, 7 do v[e] = canal(q.ts, q.c[e], t, e == 7 and 20 or 2, 0.12) end
	return V3(v[1], v[2], v[3]), V3(v[4], v[5], v[6]), v[7]
end
Efecto._encuadre = function(D, t) return encuadre(planos(D.camara), t) end
-- Tiempo real -> tiempo de escena: cada pausa casi congela el golpe un instante.
local VACIO = {}
function Efecto.reloj(D, r)
	for _, p in D.pausas or VACIO do
		if r <= p[1] then break end
		r = r < p[1] + p[2] and p[1] + (r - p[1]) * 0.06 or r - p[2] * 0.94
	end
	return r
end
function Efecto.duracion(D)
	local d = D.duracion
	for _, p in D.pausas or VACIO do d += p[2] * 0.94 end
	return d
end
Efecto._marcos = function(A, t, O) return calcula(interpola(A, t), t, A.fase, O or CF()) end

function Efecto.crear(D, op)
	op = op or {}
	local P = { base = color(D.paleta.base), brillo = color(D.paleta.brillo), luz = color(D.paleta.luz), cielo = color(D.paleta.cielo), halo = color(D.paleta.halo), brillo2 = D.paleta.brillo2 and color(D.paleta.brillo2) or nil }
	local O = op.origen or CF()
	local cantidad = (CANTIDAD[op.calidad or "Medio"] or 0.6) * (op.reducir and 0.5 or 1)
	local azar = Random.new(D.semilla)
	local raiz = Instance.new("Folder")
	raiz.Name = "Efecto_" .. D.nombre
	raiz.Parent = workspace
	local pasos, cierres, actores = {}, {}, {}
	local tex = {}
	for k, v in PROPIAS do tex[k] = v end
	for k, v in op.texturas or {} do tex[k] = v end
	local function mundo(p) return O * V3(p[1], p[2], p[3]) end

	local function punto(pos)
		local p = pieza("Part", { Size = V3(0.1, 0.1, 0.1), Transparency = 1, CFrame = CF(pos) * O.Rotation, Parent = raiz })
		local a = Instance.new("Attachment")
		a.Parent = p
		return a, p
	end
	local function emisor(padre, props)
		local e = Instance.new("ParticleEmitter")
		e.Enabled, e.LightEmission, e.LightInfluence, e.Rate = false, 0.8, 0, 0
		e.Color = ColorSequence.new({ ColorSequenceKeypoint.new(0, claro(P.brillo, 0.35)), ColorSequenceKeypoint.new(0.35, P.brillo), ColorSequenceKeypoint.new(1, P.base:Lerp(P.brillo, 0.3)) })
		for k, v in props do e[k] = v end
		e.Parent = padre
		return e
	end
	local function encoge(a, b) return NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.06, a, b), NumberSequenceKeypoint.new(1, 0) }) end
	local function rafaga(e, n) e:Emit(math.max(1, math.round(n * cantidad))) end
	-- Emite n partículas repartidas en [a, b] sin depender de los fotogramas por segundo.
	local function chorro(e, n, a, b)
		local dadas = 0
		table.insert(pasos, function(t)
			local q = math.floor(n * cantidad * math.clamp((t - a) / math.max(0.01, b - a), 0, 1))
			if q > dadas then e:Emit(math.min(q - dadas, 60)); dadas = q end
		end)
	end

	---------------------------------------------------------------- actores
	for id, A in D.actores do
		local partes, extra, telas = cuerpo(op[id], raiz, A.aspecto, A.articulado)
		local est = { marcos = {}, partes = partes }
		actores[id] = est
		local lista, marcos = {}, {}
		local filo = A.arma and pieza("Part", { Name = "Filo", Size = V3(0.12, 4.6, 0.32), Color = C3(0.8, 0.82, 0.88), Material = Enum.Material.Metal, Reflectance = 0.25, Parent = raiz })
		local propios = {}
		for m, p in partes do propios[m] = p.Color end
		local celdas, nucleo = {}, {}
		if A.celdas then
			for i, c in A.celdas do
				local p = malla(c[9], c[10])
				if not p then -- sin mallas: una caja del tamaño de la celda
					local lo, hi = V3(9, 9, 9), V3(-9, -9, -9)
					for k = 1, #c[9], 3 do local v = V3(c[9][k], c[9][k + 1], c[9][k + 2]); lo, hi = lo:Min(v), hi:Max(v) end
					p = pieza("Part", { Size = (hi - lo) * 0.86 })
				end
				p.Transparency, p.Material, p.Parent = 1, Enum.Material.SmoothPlastic, raiz
				celdas[i] = { p = p, m = c[1], c = V3(c[2], c[3], c[4]), grieta = c[5], muda = c[6], va = c[7], r = c[8], tam = p.Size, eje = azar:NextUnitVector(), viva = true, color = propios[c[1]] }
			end
			for m, s in TAM do
				nucleo[m] = pieza("Part", { Size = s * 0.93, Color = claro(P.brillo, 0.15), Material = Enum.Material.Neon, Transparency = 1, Parent = raiz })
			end
		end
		local viene = A.celdas and emisor(select(1, punto(O.Position)), { Texture = tex.copo, Size = encoge(0.10, 0.05), Lifetime = NumberRange.new(1.4, 4), Speed = NumberRange.new(0.3, 2.2), SpreadAngle = Vector2.new(180, 180), Acceleration = O:VectorToWorldSpace(V3(3.2, 0.25, -0.2)), Drag = 0.7, Rotation = NumberRange.new(0, 360), RotSpeed = NumberRange.new(-200, 200) })
		local explota = A.modo == "estallar"
		local roto, pose, quedan = false, {}, {}
		table.insert(pasos, function(t)
			table.clear(lista); table.clear(marcos)
			calcula(interpola(A, t, pose), t, A.fase, O, est.marcos)
			for m, p in partes do
				local f = caja(est.marcos[m], m, A.articulado)
				if not roto then table.insert(lista, p); table.insert(marcos, f) end
			end
			if not roto then
				for _, x in extra do table.insert(lista, x[1]); table.insert(marcos, est.marcos[x[2]] * x[3]) end
			end
			if filo then table.insert(lista, filo); table.insert(marcos, (est.marcos.abd or est.marcos.bd) * CF(0, -1.05, -2.2) * CFrame.Angles(math.rad(-82), 0, 0)) end
			for _, q in telas do -- cada tramo sigue al anterior con retraso
				local M = est.marcos[q.m]
				local antes, atras = M * q.p, est.marcos.torso.LookVector * -1
				q.v[0] = antes
				for i, x in q.l do
					local d = (q.v[i] or antes + atras) - antes + atras * 0.10 + V3(0, -0.10 * q.cae * (0.3 + i / 7), 0) + est.marcos.torso.RightVector * 0.05 * math.sin(t * 7 - i * 0.9)
					local s = antes + d.Unit * q.paso
					s = V3(s.X, math.max(O.Y + 0.06, s.Y), s.Z)
					q.v[i] = s
					table.insert(lista, x); table.insert(marcos, CFrame.lookAt((antes + s) / 2, s + V3(0, 1e-3, 0)))
					antes = s
				end
			end
			if A.tinte then
				local k = tramo(t, A.tinte[1], A.tinte[2])
				for m, p in partes do p.Color = propios[m]:Lerp(P.base, k) end
			end
			if A.celdas then
				if t >= A.contacto and not roto then
					roto = true
					for _, p in partes do p.Transparency = 1; for _, d in p:GetChildren() do if d:IsA("Decal") then d.Transparency = 1 end end end
					for _, x in extra do x[1].Transparency = 1 end
				end
				table.clear(quedan)
				for _, c in celdas do
					if t < c.va then quedan[c.m] = (quedan[c.m] or 0) + 1 end
					if roto and c.viva then
						local abre, oro = tramo(t, c.grieta, c.grieta + 0.18), tramo(t, c.muda, c.muda + 0.35)
						local chispa = ventana(t, c.muda - 0.12, c.muda + 0.8, 0.14, 0.66)
						local f = est.marcos[c.m] * CF(c.c)
						local enc = 1 - (0.03 + 0.035 * c.r) * abre
						if explota and t > c.va then
							local u = t - c.va
							local d = (f.Position - est.marcos.torso.Position) + O:VectorToWorldSpace(V3(0.5, 0.7, 0)) + c.eje * 0.8
							f = CF(d.Unit * (15 * (1 - math.exp(-2.2 * u)) / 2.2 * (0.6 + c.r)) + V3(0, -4.5 * u * u, 0)) * f * CFrame.fromAxisAngle(c.eje, u * 9 * (c.r + 0.3))
							enc *= 1 - tramo(u, 0.7, 1.6)
							chispa = math.max(chispa, 0.6 * (1 - tramo(u, 0, 0.9)))
						elseif not explota then
							local u = t - c.va + 0.12
							chispa = math.max(chispa, tramo(u, -0.3, 0.05))
							if u > 0 then -- sale en curva, gira y se consume
								f = CF(O:VectorToWorldSpace(V3(2.6 * u * u + 0.5 * u, (1.5 * c.r - 0.2) * u - 0.25 * u * u, -(c.r - 0.5) * 1.1 * u))) * f * CFrame.fromAxisAngle(c.eje, u * (2.2 + 4 * c.r))
								enc *= (1 - math.min(1, u / 0.97)) ^ 0.7
								if viene and not c.suelta then c.suelta = true; viene.Parent.Parent.CFrame = CF(f.Position); rafaga(viene, 46) end
							end
						end
						if t >= c.va + (explota and 1.6 or 0.85) then
							c.viva = false
							c.p.Transparency = 1
						else
							-- Escribir una propiedad cuesta aunque no cambie: cada pieza recuerda lo último que se le puso.
							if not c.vista then c.vista = true; c.p.Transparency = 0 end
							local te, tc = math.floor(enc * 200 + 0.5), math.floor(oro * 24 + 0.5) * 100 + math.floor(math.min(1, chispa) * 24 + 0.5)
							if te ~= c.te then c.te = te; c.p.Size = c.tam * math.max(0.02, enc) end
							if tc ~= c.tc then
								c.tc = tc
								c.p.Color = c.color:Lerp(P.base, oro):Lerp(claro(P.brillo, 0.25), math.min(1, chispa))
								local m = chispa > 0.45 and Enum.Material.Neon or (oro > 0.5 and D.paleta.metal > 0.35) and Enum.Material.Metal or Enum.Material.SmoothPlastic
								if m ~= c.mat then c.mat = m; c.p.Material = m end
							end
							table.insert(lista, c.p); table.insert(marcos, f)
						end
					end
				end
				for m, n in nucleo do
					local v = roto and (quedan[m] or 0) > 8
					if v ~= est["n" .. m] then est["n" .. m] = v; n.Transparency = v and 0 or 1 end
					if v then table.insert(lista, n); table.insert(marcos, est.marcos[m]) end
				end
				if explota and roto and not est.roto and t >= A.fin[1] then
					est.roto = true
					viene.Parent.Parent.CFrame = est.marcos.torso
					viene.Speed = NumberRange.new(3, 13)
					rafaga(viene, 380)
				end
			end
			workspace:BulkMoveTo(lista, marcos, Enum.BulkMoveMode.FireCFrameChanged)
		end)
	end

	---------------------------------------------------------------- capas
	local Capa = {}
	local bloom = Instance.new("BloomEffect")
	bloom.Intensity, bloom.Size, bloom.Threshold, bloom.Parent = 0.75, 30, 1.15, Lighting
	local tono = Instance.new("ColorCorrectionEffect")
	tono.Contrast, tono.Saturation, tono.Parent = 0.08, 0.08, Lighting
	table.insert(cierres, function() bloom:Destroy(); tono:Destroy() end)
	local golpes = {}

	local function aro(dentro)
		local v, q, n = {}, {}, 72
		for i = 0, n - 1 do
			local a = i / n * TAU
			for _, r in { dentro, 1 } do
				local irr = 1 + 0.010 * math.sin(a * 5 + 1) + 0.006 * math.sin(a * 13 + 2)
				table.insert(v, math.cos(a) * r * irr); table.insert(v, r == 1 and 0 or 0.03); table.insert(v, math.sin(a) * r * irr)
			end
			local b, s = i * 2 + 1, ((i + 1) % n) * 2 + 1
			for _, k in { b, b + 1, s, s, b + 1, s + 1, s, b + 1, b, s + 1, b + 1, s } do table.insert(q, k) end
		end
		return malla(v, q) or pieza("Part", { Shape = Enum.PartType.Cylinder, Size = V3(0.05, 2, 2) })
	end
	-- Reserva por intervalo, aunque las capas lleguen desordenadas. Solo se comparten
	-- geometrías compatibles. Se ocultan las salientes antes de activar las entrantes.
	local reservas, turnos = {}, {}
	local function turno(a, b)
		local q = { a = a, b = b, piezas = {}, visible = false }
		table.insert(turnos, q)
		return q
	end
	local function reserva(q, clase, dentro)
		local clave = dentro or clase
		local grupo = reservas[clave] or {}
		reservas[clave] = grupo
		local libre
		for _, x in grupo do
			local coincide = false
			for _, otro in x.usos do
				if q.a < otro.b and otro.a < q.b then coincide = true; break end
			end
			if not coincide then libre = x; break end
		end
		if not libre then
			local p = dentro and aro(dentro) or pieza(clase, {})
			p.Transparency, p.Parent = 1, raiz
			libre = { p = p, usos = {} }
			table.insert(grupo, libre)
		end
		table.insert(libre.usos, q)
		table.insert(q.piezas, libre.p)
		return libre.p
	end
	local function durante(q, paso)
		table.insert(pasos, function(t)
			if t <= q.a or t >= q.b then return end
			paso(t, not q.visible)
			q.visible = true
		end)
	end
	function Capa.destello(c)
		local a = punto(mundo(c.pos))
		local l = Instance.new("PointLight")
		l.Color, l.Range, l.Brightness, l.Shadows, l.Parent = P.luz, 40, 0, true, a
		local e = emisor(a, { Texture = tex.destello, LightEmission = 1, Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 5 * c.fuerza), NumberSequenceKeypoint.new(0.12, 15 * c.fuerza), NumberSequenceKeypoint.new(1, 0) }), Lifetime = NumberRange.new(c.dura * 0.8), Speed = NumberRange.new(0), ZOffset = 1.5 })
		local hecho = false
		table.insert(pasos, function(t)
			local u = t - c.t
			if u >= 0 and not hecho then hecho = true; e:Emit(op.reducir and 1 or 2) end
			local f = (u >= 0 and u < c.dura) and c.fuerza * math.min(1, u / 0.05 + 0.2) * (1 - u / c.dura) ^ 3 or 0
			l.Brightness = 14 * f
			golpes[c] = op.reducir and 0 or f
		end)
	end
	function Capa.foco(c)
		local a = punto(mundo(c.pos))
		local l = Instance.new("PointLight")
		l.Color, l.Range, l.Brightness, l.Parent = P.luz, 16, 0, a
		table.insert(pasos, function(t) l.Brightness = 2.6 * c.fuerza * ventana(t, c.t[1], c.t[2], 0.4, 1.2) * (1 + 0.06 * math.sin(t * 9) * math.sin(t * 4.3)) end)
	end
	function Capa.chispas(c)
		local e = emisor(punto(mundo(c.pos)), { Texture = tex.chispa, LightEmission = 1, Brightness = 3, Orientation = Enum.ParticleOrientation.VelocityParallel, Size = encoge(0.32, 0.12), Squash = NumberSequence.new(1.2), Lifetime = NumberRange.new(c.vida * 0.35, c.vida), Speed = NumberRange.new(c.vel * 0.25, c.vel), SpreadAngle = Vector2.new(180, 180), Drag = 2.2, Acceleration = V3(0, -13, 0) })
		local hecho = false
		table.insert(pasos, function(t) if t >= c.t and not hecho then hecho = true; rafaga(e, c.n) end end)
	end
	function Capa.copos(c)
		local _, p = punto(mundo(c.pos))
		p.Size = V3(c.radio * 2, 0.6, c.radio * 2)
		local e = emisor(p, { Texture = tex.copo, Size = encoge(0.15, 0.07), Lifetime = NumberRange.new(1.4, 3.8), Speed = NumberRange.new(1, 5), EmissionDirection = Enum.NormalId.Top, SpreadAngle = Vector2.new(70, 70), Drag = 0.8, Acceleration = O:VectorToWorldSpace(V3((c.viento or 1.2) * 0.6, c.sube * 0.35, 0)), Rotation = NumberRange.new(0, 360), RotSpeed = NumberRange.new(-200, 200) })
		chorro(e, c.n, c.t[1], c.t[2])
	end
	function Capa.polvo(c)
		local _, p = punto(O * V3(0, 4.5, 0))
		p.Size = V3(28, 9, 18)
		local e = emisor(p, { Texture = tex.copo, LightEmission = 0.4, Size = encoge(0.06, 0.03), Lifetime = NumberRange.new(4, 8), Speed = NumberRange.new(0.1, 0.4), SpreadAngle = Vector2.new(180, 180) })
		chorro(e, c.n, c.t[1], c.t[2])
	end
	function Capa.absorber(c)
		local _, p = punto(mundo(c.pos))
		p.Size = V3(9, 9, 9)
		local e = emisor(p, { Texture = tex.chispa, LightEmission = 1, Brightness = 2, Shape = Enum.ParticleEmitterShape.Sphere, ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface, ShapeInOut = Enum.ParticleEmitterShapeInOut.Inward, Orientation = Enum.ParticleOrientation.VelocityParallel, Size = encoge(0.22, 0.08), Lifetime = NumberRange.new(0.5, 0.75), Speed = NumberRange.new(5.5, 6.5) })
		chorro(e, c.n, c.t[1], c.t[2] - 0.5)
	end
	function Capa.onda(c)
		local uso = turno(c.t, c.t + c.dura)
		local gira = c.vertical == "frente" and CFrame.Angles(math.pi / 2, 0, 0) or c.vertical and CFrame.Angles(0, 0, math.pi / 2) or CF()
		for i, d in { 1 - 0.20 * (c.ancho or 1), 1 - 0.045 * (c.ancho or 1) } do
			local p = reserva(uso, "aro", d)
			local s = p.Size
			if s.X < 0.1 then s = V3(2, 0.05, 2) end
			local col, cf = claro(P.brillo, i == 2 and 0.45 or 0.05), CF(mundo(c.pos)) * O.Rotation * gira
			p.Material = Enum.Material.Neon
			durante(uso, function(t)
				p.Color, p.CFrame = col, cf
				local u = (t - c.t) / c.dura
				local r = c.radio * salida(u)
				p.Size = V3(s.X * r, 0.06 + 0.5 * (1 - u), s.Z * r)
				p.Transparency = 1 - (i == 2 and 0.95 or 0.38) * (1 - u) ^ 1.4
			end)
		end
	end
	-- Haces y columnas: núcleo casi blanco, funda de color y cintas con vetas que corren.
	local function longitud(L)
		if type(L) == "number" then return function() return L end end
		local ts, xs = {}, {}
		for i, k in L do ts[i], xs[i] = k[1], k[2] end
		return function(t) return canal(ts, xs, t, 6, 0.2) end
	end
	local function tubo(c, eje, largo)
		local largoEn = longitud(largo)
		local capas = {}
		for i, k in { { 0.32, 0.05, 0.55 }, { 0.95, 0.62, 0.1 }, { 1.6, 0.86, 0 } } do
			capas[i] = { pieza("Part", { Shape = Enum.PartType.Cylinder, Size = V3(0.1, 0.1, 0.1), Material = Enum.Material.Neon, Color = claro(P.brillo, k[3]), Transparency = 1, Parent = raiz }), k }
		end
		local a0, p0 = punto(mundo(c.pos))
		local a1, p1 = punto(mundo(c.pos))
		local cintas = {}
		if tex.vetas then
			for i = 1, 3 do
				local b = Instance.new("Beam")
				b.Attachment0, b.Attachment1, b.FaceCamera, b.LightEmission, b.LightInfluence, b.Brightness = a0, a1, true, 1, 0, 3
				b.Texture, b.TextureLength, b.TextureSpeed, b.TextureMode, b.Color, b.Transparency, b.Parent = tex.vetas, 9, 3 + i, Enum.TextureMode.Static, ColorSequence.new(claro(P.brillo, 0.2 * i)), NumberSequence.new(0.35), p0
				cintas[i] = b
			end
		end
		table.insert(pasos, function(t)
			local a, b = c.t[1], c.t[2]
			local vivo = t > a and t < b
			local f = vivo and tramo(t, a, a + 0.08) * (1 - tramo(t, b - math.min(0.6, (b - a) * 0.7), b)) or 0
			local L = largoEn(t) * salida((t - a) / 0.25)
			local dir = O:VectorToWorldSpace(eje)
			local base = mundo(c.pos)
			for i, x in capas do
				local d = c.radio * 2 * x[2][1] * f * (1 + 0.05 * math.sin(t * 21 + i) + 0.04 * math.sin(t * 13))
				x[1].Transparency = vivo and lerp(1, x[2][2], f) or 1
				if vivo then
					x[1].Size = V3(math.max(0.1, L), math.max(0.05, d), math.max(0.05, d))
					x[1].CFrame = CFrame.lookAt(base + dir * L / 2, base + dir * L, V3(0.01, 1, 0.02)) * CFrame.Angles(0, math.pi / 2, 0)
				end
			end
			p1.CFrame = CF(base + dir * math.max(0.1, L))
			for i, x in cintas do x.Enabled = vivo; x.Width0, x.Width1 = c.radio * (1.6 + i * 0.7) * f, c.radio * (1.6 + i * 0.7) * f end
		end)
	end
	function Capa.columna(c) tubo(c, V3(0, 1, 0), c.alto) end
	function Capa.haz(c)
		tubo(c, V3(c.sentido or 1, 0, 0), c.largo)
		local e = emisor(punto(mundo(c.pos)), { Texture = tex.chispa, LightEmission = 1, Brightness = 2, Orientation = Enum.ParticleOrientation.VelocityParallel, EmissionDirection = (c.sentido or 1) > 0 and Enum.NormalId.Right or Enum.NormalId.Left, Size = encoge(0.5, 0.2), Lifetime = NumberRange.new(0.3, 0.7), Speed = NumberRange.new(30, 60), SpreadAngle = Vector2.new(9, 9) })
		chorro(e, 260, c.t[1], c.t[2] - 0.4)
	end
	function Capa.esfera(c)
		local mueve = c.mueve and longitud(c.mueve)
		local n = pieza("Part", { Shape = Enum.PartType.Ball, Material = Enum.Material.Neon, Color = claro(P.brillo, 0.6), Transparency = 1, CFrame = CF(mundo(c.pos)), Parent = raiz })
		local g = pieza("Part", { Shape = Enum.PartType.Ball, Material = Enum.Material.ForceField, Color = P.brillo, Transparency = 1, CFrame = CF(mundo(c.pos)), Parent = raiz })
		table.insert(pasos, function(t)
			local v = t > c.t[1] and t < c.t[2]
			n.Transparency, g.Transparency = v and 0 or 1, v and 0.1 or 1
			if mueve and v then local q = CF(O * V3(mueve(t), c.pos[2], c.pos[3])); n.CFrame, g.CFrame = q, q end
			local r = c.radio * tramo(t, c.t[1], c.t[1] + math.min(1.2, c.t[2] - c.t[1] - 0.2)) * (1 + 0.06 * math.sin(t * 37)) + 0.03
			n.Size, g.Size = V3(r, r, r), V3(r, r, r) * 2.1
		end)
	end
	function Capa.aura(c)
		local _, p = punto(mundo(c.pos))
		p.Size = V3(2.6, 0.5, 2.6)
		local cap = { NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.18, 1 - 0.55 * (c.alfa or 1)), NumberSequenceKeypoint.new(1, 1) }
		local e = emisor(p, { Texture = tex.llama, LightEmission = 0.9, Brightness = 2, Transparency = NumberSequence.new(cap), Orientation = Enum.ParticleOrientation.FacingCameraWorldUp, Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1.5), NumberSequenceKeypoint.new(0.4, 3.6), NumberSequenceKeypoint.new(1, 0.8) }), Lifetime = NumberRange.new(0.5, 0.95), Speed = NumberRange.new(6, 9), EmissionDirection = Enum.NormalId.Top, SpreadAngle = Vector2.new(7, 7), LockedToPart = true })
		local d = c.t[2] - c.t[1]
		chorro(e, 48 * d, c.t[1], c.t[2] - 0.5)
		if c.sigue then table.insert(pasos, function() local m = actores[c.sigue].marcos.torso; if m then p.CFrame = CF(m.Position - V3(0, 2.9, 0)) end end) end
	end
	function Capa.rayos(c)
		local n, seg = math.max(2, math.round(c.n * math.min(1, cantidad + 0.3))), 9
		local uso, col = turno(c.t[1], c.t[2]), claro(P.brillo, 0.5)
		local tiras, fase = {}, {}
		for i = 1, n do
			tiras[i] = {}
			for k = 1, seg do tiras[i][k] = reserva(uso, "Part") end
		end
		durante(uso, function(t, entra)
			if entra then
				table.clear(fase)
				for _, p in uso.piezas do p.Material, p.Color = Enum.Material.Neon, col end
			end
			local o = c.sigue and actores[c.sigue].marcos.torso and actores[c.sigue].marcos.torso.Position or mundo(c.pos)
			for i = 1, n do
				local x = t * 11 + i * 0.37
				if math.floor(x) ~= fase[i] then
					fase[i] = math.floor(x)
					local d = azar:NextUnitVector()
					if o.Y - O.Y < 1.5 then d = V3(d.X, math.abs(d.Y) * 0.8, d.Z) end
					local a = o + d * azar:NextNumber(0.3, 1.2)
					local b = o + d * c.largo * azar:NextNumber(0.5, 1)
					b = V3(b.X, math.max(O.Y + 0.05, b.Y), b.Z)
					local antes, am = a, (b - a).Magnitude * 0.13
					for k = 1, seg do
						local q = k == seg and b or a:Lerp(b, k / seg) + azar:NextUnitVector() * am
						local p = tiras[i][k]
						local w = 0.13 * (1.15 - k / seg)
						p.Size = V3(w, w, (q - antes).Magnitude + w)
						p.CFrame = CFrame.lookAt((antes + q) / 2, q + V3(0, 1e-4, 0))
						antes = q
					end
				end
				for k = 1, seg do tiras[i][k].Transparency = lerp(0, 0.9, x - math.floor(x)) end
			end
		end)
	end
	function Capa.tajo(c)
		for i, g in { 0.26, 0.07 } do
			local v, q, n = {}, {}, 40
			for k = 0, n do
				local a = math.rad(-100 + 200 * k / n)
				local w = math.sin(k / n * math.pi) ^ 0.8 * g
				for _, r in { 1 - w, 1 } do table.insert(v, math.sin(a) * r); table.insert(v, math.cos(a) * r * 0.55); table.insert(v, r == 1 and 0.005 or 0) end
				if k < n then local b = k * 2 + 1; for _, z in { b, b + 1, b + 2, b + 2, b + 1, b + 3, b + 2, b + 1, b, b + 3, b + 1, b + 2 } do table.insert(q, z) end end
			end
			local p = malla(v, q)
			if p then
				local s = p.Size
				local cen = V3(0, (0.55 + 0.55 * math.cos(math.rad(100))) / 2, 0)
				local giro = CF(mundo(c.pos)) * O.Rotation * CFrame.Angles(0, 0, -math.rad(c.angulo)) * CFrame.Angles(math.rad(22), 0, 0)
				p.Material, p.Color, p.Transparency, p.Parent = Enum.Material.Neon, claro(P.brillo, i == 2 and 0.85 or 0.08), 1, raiz
				table.insert(pasos, function(t)
					local u = (t - c.t) / c.dura
					if u <= 0 or u >= 1 then p.Transparency = 1; return end
					local e = c.radio * (0.55 + 0.45 * salida(u / 0.2)) * (1 + 0.06 * u)
					p.Size = V3(s.X * e, s.Y * e, 0.05)
					p.CFrame = (giro + O:VectorToWorldSpace(V3((c.viaja and c.viaja[1] or 0) * u, (c.viaja and c.viaja[2] or 0) * u, 0))) * CFrame.Angles(0, 0, math.rad(40) * (1 - salida(u / 0.28))) * CF(cen * e)
					p.Transparency = 1 - (i == 2 and 1 or 0.6) * (1 - tramo(u, 0.25, 1)) ^ 1.3
				end)
			end
		end
	end
	function Capa.suelo_roto(c)
		local bandas, B = {}, 6
		for i = 1, B do bandas[i] = { v = {}, q = {} } end
		local pend = {}
		for i = 0, 10 do table.insert(pend, { 0, 0, i * TAU / 11 + azar:NextNumber(-0.2, 0.2), c.radio * azar:NextNumber(0.55, 1), 0.13, 0, 0 }) end
		while #pend > 0 do
			local x, z, a, L, w, d0, nivel = table.unpack(table.remove(pend))
			local n = math.max(3, math.floor(L / 0.8))
			for i = 1, n do
				a += (azar:NextNumber() + azar:NextNumber() - 1) * 0.75
				local x2, z2 = x + math.cos(a) * L / n, z + math.sin(a) * L / n
				local b = bandas[math.clamp(math.ceil((d0 + L * i / n) / (c.radio * 1.3) * B), 1, B)]
				local px, pz, w0, w1, k = -math.sin(a), math.cos(a), w * (1 - (i - 1) / n), w * (1 - i / n), #b.v / 3
				for _, y in { x - px * w0, 0, z - pz * w0, x + px * w0, 0.004, z + pz * w0, x2 - px * w1, 0.004, z2 - pz * w1, x2 + px * w1, 0, z2 + pz * w1 } do table.insert(b.v, y) end
				for _, y in { 1, 2, 3, 3, 2, 4, 3, 2, 1, 4, 2, 3 } do table.insert(b.q, k + y) end
				if i < n and nivel < 2 and azar:NextNumber() < 0.34 then table.insert(pend, { x2, z2, a + (azar:NextNumber() < 0.5 and -1 or 1) * azar:NextNumber(0.5, 1.1), L * (1 - i / n) * 0.62, w * 0.62, d0 + L * i / n, nivel + 1 }) end
				x, z = x2, z2
			end
		end
		for i, b in bandas do
			local p = #b.v > 0 and malla(b.v, b.q)
			if p then
				local lo, hi = V3(1e3, 0, 1e3), V3(-1e3, 0, -1e3)
				for k = 1, #b.v, 3 do local y = V3(b.v[k], 0, b.v[k + 2]); lo, hi = lo:Min(y), hi:Max(y) end
				p.Material, p.Color, p.Transparency, p.CFrame, p.Parent = Enum.Material.Neon, claro(P.brillo, 0.25), 1, CF(mundo(c.pos) + V3(0, 0.04, 0)) * O.Rotation * CF((lo + hi) / 2), raiz
				table.insert(pasos, function(t)
					local u = t - c.t
					local k = tramo(u, (i - 1) / B * 0.4, i / B * 0.4) * (0.35 + 0.65 * math.exp(-u * 0.5)) * (1 - tramo(t, c.fin - 1.4, c.fin))
					p.Transparency = u > 0 and 1 - k or 1
				end)
			end
		end
	end
	local function rocas(n, uso, escala, f)
		local lista, marcos, q = {}, {}, {}
		for i = 1, math.max(6, math.round(n * math.min(1, cantidad + 0.25))) do
			local s = escala * azar:NextNumber(0.18, 0.75) * (azar:NextNumber() < 0.12 and 1.8 or 1)
			lista[i] = reserva(uso, i % 3 == 0 and "WedgePart" or "Part")
			local tam = V3(s, s * azar:NextNumber(0.5, 0.9), s * azar:NextNumber(0.6, 1.1))
			local col = C3(0.25, 0.25, 0.27):Lerp(C3(0.4, 0.38, 0.36), azar:NextNumber())
			q[i] = { tam = tam, col = col, a = azar:NextNumber(0, TAU), r = azar:NextNumber(), h = azar:NextNumber(), e = azar:NextUnitVector(), w = azar:NextNumber(4, 14), s = s, k = azar:NextNumber(0.35, 1), z = azar:NextNumber(0.7, 2.2) }
		end
		local vistas = 0
		durante(uso, function(t, entra)
			local n = 0
			for i, x in q do
				if entra then
					lista[i].Material, lista[i].Size, lista[i].Color = Enum.Material.Slate, x.tam, x.col
					x.v = nil
				end
				local cf, v = f(t, x)
				marcos[i] = cf
				if v then n += 1 end
				if v ~= x.v then x.v = v; lista[i].Transparency = v and 0 or 1 end
			end
			if n == 0 and vistas == 0 then return end
			vistas = n
			workspace:BulkMoveTo(lista, marcos, Enum.BulkMoveMode.FireCFrameChanged)
		end)
	end
	function Capa.escombros(c)
		rocas(c.n, turno(c.t, D.duracion - 0.3), math.clamp(c.tam or 1, 0.01, 5), function(t, x)
			local u = t - c.t
			local v = V3(math.cos(x.a), x.z, math.sin(x.a)).Unit * c.vel * x.k
			local tv = 2 * v.Y / 28
			local q, fr = math.clamp(u, 0, tv), 1 - math.exp(-6 * math.max(0, u - tv))
			local d = 0.4 + 2.2 * x.r
			local p = V3(math.cos(x.a) * d + v.X * (q + 0.22 * fr), math.max(x.s * 0.22, v.Y * q - 14 * q * q), math.sin(x.a) * d + v.Z * (q + 0.22 * fr))
			return CF(mundo(c.pos) + O:VectorToWorldSpace(p)) * CFrame.fromAxisAngle(x.e, x.w * (q + 0.1 * fr)), u > 0 and t < D.duracion - 0.3
		end)
	end
	function Capa.levitar(c)
		rocas(c.n, turno(c.t[1], math.huge), 1, function(t, x)
			local u = t - c.t[1] - x.r * 2.4
			local cae = math.max(0, t - c.t[2] + 0.5)
			local d = lerp(1.8, c.radio, x.k)
			local y = (1 + 5 * x.h) * salida(u / 3.2) + 0.18 * math.sin(t * 1.7 + x.r * 9) * math.clamp(u, 0, 1) - 14 * cae * cae
			return CF(mundo(c.pos) + O:VectorToWorldSpace(V3(math.cos(x.a) * d, math.max(0.05, y), math.sin(x.a) * d))) * CFrame.fromAxisAngle(x.e, x.w * 0.09 * math.max(0, u)), u > 0
		end)
	end
	function Capa.fondo(c)
		if c.clase == "ninguno" then return end
		local R, v, q, uv, nu, nv = 150, {}, {}, {}, 48, 24
		for j = 0, nv do for i = 0, nu do
			local la, lo = math.pi * j / nv, TAU * i / nu
			for _, y in { math.sin(la) * math.cos(lo), math.cos(la), math.sin(la) * math.sin(lo) } do table.insert(v, y) end
			table.insert(uv, i / nu); table.insert(uv, j / nv)
			if i < nu and j < nv then local b = j * (nu + 1) + i + 1; for _, k in { b, b + 1, b + nu + 1, b + nu + 1, b + 1, b + nu + 2 } do table.insert(q, k) end end
		end end
		local p = tex.astro and malla(v, q, uv) or pieza("Part", { Shape = Enum.PartType.Ball })
		p.Size = V3(R * 2, R * 2, R * 2)
		p.Material = c.clase == "sol" and Enum.Material.Neon or Enum.Material.SmoothPlastic
		p.Color = tex.astro and C3(1, 1, 1) or ({ anillado = P.halo:Lerp(C3(0.72, 0.60, 0.50), 0.55), planeta = C3(0.10, 0.22, 0.36), luna = C3(0.5, 0.49, 0.48), eclipse = C3(0, 0, 0), sol = P.halo })[c.clase]
		if tex.astro and p:IsA("MeshPart") then p.TextureID = tex.astro end
		local h = pieza("Part", { Shape = Enum.PartType.Ball, Size = V3(R, R, R) * 2.03, Material = Enum.Material.ForceField, Color = claro(P.halo, 0.35), Transparency = 1, Parent = raiz })
		p.Transparency, p.Parent = 1, raiz
		local anillos = {}
		if c.clase == "anillado" then
			for i, d in { { 0.80, 2.18, 0.35 }, { 0.90, 1.70, 0.15 }, { 0.86, 1.44, 0.45 } } do
				local a = aro(d[1])
				a.Size, a.Material, a.Color, a.Transparency, a.Parent = V3(2 * R * d[2], 0.4, 2 * R * d[2]), Enum.Material.SmoothPlastic, P.halo:Lerp(C3(0.95, 0.86, 0.74), 0.6), 1, raiz
				anillos[i] = { a, d[3] }
			end
		end
		table.insert(pasos, function(t)
			local x = math.clamp((t - c.t[1]) / math.max(0.1, c.t[2] - c.t[1]), 0, 1)
			local k = x ^ 3 * (x * (x * 6 - 15) + 10)
			local f = O * CF(14, -R * 1.12 + R * (c.clase == "eclipse" and 1.75 or 1.02) * k, -345) * CFrame.Angles(0, math.rad(200 + t * 0.5), math.rad(24))
			p.CFrame, h.CFrame = f, f
			p.Transparency = t > c.t[1] and 0 or 1
			h.Transparency = t > c.t[1] and lerp(1, 0.2, k) or 1
			for _, a in anillos do a[1].CFrame, a[1].Transparency = CF(f.Position) * O.Rotation * CFrame.Angles(math.rad(15), 0, math.rad(19)), t > c.t[1] and a[2] or 1 end
		end)
	end
	function Capa.mundo(c)
		local antes = {}
		for _, k in { "Ambient", "OutdoorAmbient", "Brightness", "ClockTime", "EnvironmentDiffuseScale", "ExposureCompensation" } do antes[k] = Lighting[k] end
		local at = Lighting:FindFirstChildOfClass("Atmosphere")
		local dens = at and at.Density
		table.insert(cierres, function() for k, v in antes do Lighting[k] = v end; if at then at.Density = dens end end)
		table.insert(pasos, function(t)
			local k = tramo(t, c.t[1], c.t[2]) * (1 - tramo(t, c.t[3] or D.duracion - 0.8, c.t[4] or D.duracion))
			Lighting.Ambient = antes.Ambient:Lerp(P.cielo:Lerp(C3(0.2, 0.2, 0.24), 0.5), k)
			Lighting.OutdoorAmbient = antes.OutdoorAmbient:Lerp(P.cielo:Lerp(C3(0.2, 0.2, 0.24), 0.4), k)
			Lighting.Brightness = lerp(antes.Brightness, 0.6, k)
			Lighting.ClockTime = k > 0.5 and 0 or antes.ClockTime
			Lighting.EnvironmentDiffuseScale = lerp(antes.EnvironmentDiffuseScale, 0.25, k)
			Lighting.ExposureCompensation = antes.ExposureCompensation - 0.7 * math.sin(math.pi * math.clamp(k, 0, 1)) -- tapa el salto de día a noche
			if at then at.Density = lerp(dens, 0.05, k) end
		end)
	end
	-- Discos con dibujo: SurfaceGui sin influencia de la luz, así brillan y el resplandor los recoge.
	local function lamina(nombre, col, brillo)
		local p = pieza("Part", { Size = V3(1, 1, 0.05), Transparency = 1, Parent = raiz })
		local ims = {}
		if tex[nombre] then
			for _, cara in { Enum.NormalId.Front, Enum.NormalId.Back } do
				local g = Instance.new("SurfaceGui")
				g.Face, g.LightInfluence, g.Brightness, g.SizingMode, g.CanvasSize, g.Adornee = cara, 0, brillo, Enum.SurfaceGuiSizingMode.FixedSize, Vector2.new(768, 768), p
				local i = Instance.new("ImageLabel")
				i.BackgroundTransparency, i.Size, i.Image, i.ImageColor3, i.ImageTransparency, i.Parent = 1, UDim2.fromScale(1, 1), tex[nombre], col, 1, g
				g.Parent = p
				ims[#ims + 1] = i
			end
		else -- sin la textura subida: un aro de neón
			ims[1] = aro(0.965)
			ims[1].Material, ims[1].Color, ims[1].Transparency, ims[1].Parent = Enum.Material.Neon, col, 1, raiz
		end
		return function(cf, diametro, alfa)
			p.CFrame, p.Size = cf, V3(math.max(0.05, diametro), math.max(0.05, diametro), 0.05)
			for _, i in ims do
				if i:IsA("ImageLabel") then i.ImageTransparency = 1 - math.min(1, alfa)
				else i.CFrame, i.Size, i.Transparency = cf * CFrame.Angles(math.pi / 2, 0, 0), V3(math.max(0.05, diametro), 0.05, math.max(0.05, diametro)), 1 - math.min(1, alfa) * 0.8 end
			end
		end
	end
	local function rebote(x) x = math.clamp(x, 0, 1); return 1 + 2.7 * (x - 1) ^ 3 + 1.7 * (x - 1) ^ 2 end
	-- Un solo prisma por efecto. Las copias comparten la geometría y los tonos
	-- por cara, pero cada una tiene su propia escala, paleta y trayectoria.
	local prisma
	local function aguja()
		if prisma then return prisma:Clone() end
		local v, caras, tonos = {}, {}, {}
		local function triangulo(a, b, c, x, y, z)
			table.insert(caras, a); table.insert(caras, b); table.insert(caras, c)
			table.insert(tonos, x); table.insert(tonos, y); table.insert(tonos, z)
		end
		for i = 0, 5 do
			local a = TAU * i / 6
			local x, z = math.cos(a), -math.sin(a)
			table.insert(v, x); table.insert(v, -0.5); table.insert(v, z)
			table.insert(v, x * 1.12); table.insert(v, 0.24 + 0.07 * math.sin(2 * a)); table.insert(v, z * 1.12)
			local j, k = 2 * i + 1, 2 * ((i + 1) % 6) + 1
			local luz = 0.68 + 0.21 * math.cos(a + 1) + 0.09 * (-1) ^ i
			triangulo(j, k, k + 1, luz * 0.44, luz * 0.44, luz)
			triangulo(j, k + 1, j + 1, luz * 0.44, luz, luz)
			triangulo(j + 1, k + 1, 13, luz, luz, 1)
			if i > 0 and i < 5 then triangulo(1, k, j, 0.3, 0.3, 0.3) end
		end
		table.insert(v, 0.14); table.insert(v, 0.5); table.insert(v, -0.18)
		prisma = malla(v, caras, nil, tonos) or pieza("WedgePart", {})
		prisma.Name, prisma.Material, prisma.Transparency = "Cristal", Enum.Material.Neon, 1
		return prisma
	end

	function Capa.cristales(c)
		local total = c.n or 26
		if total <= 0 then return end
		local n = math.max(1, math.round(total * math.min(1, cantidad + 0.25)))
		local g = Random.new(D.semilla + total)
		local uso = turno(c.t, c.rompe and c.rompe + 1.5 or math.huge)
		local datos, marcos = {}, {}
		local brillo, punta = P.brillo, P.brillo2 or C3(1, 1, 1)
		for i = 1, n do
			local p = aguja()
			p.Parent = raiz
			uso.piezas[i] = p
			local u, a = ((i - 1) / n) ^ 0.6, g:NextNumber(0, TAU)
			local x, z = math.cos(a), -math.sin(a)
			local d = u * (c.radio or 4)
			local h = (c.alto or 5) * (1.12 - 0.72 * u) * g:NextNumber(0.65, 1.15)
			local w = h * g:NextNumber(0.11, 0.17) * 2.24
			datos[i] = {
				base = V3(c.pos[1], c.pos[2], c.pos[3]) + V3(x + (c.sentido or 0) * 0.8, 0, z * 0.7) * d,
				eje = V3(z, 0, -x), inc = math.rad(12 + 30 * u * g:NextNumber(0.7, 1.2)),
				ret = u * 0.26 + g:NextNumber(0, 0.05), h = h, tam = V3(w, h + 0.4, w * 0.866),
				v = V3(x, g:NextNumber(0.5, 1.5), z * 0.7).Unit * g:NextNumber(9, 24),
				giro = g:NextNumber(3, 11), color = brillo:Lerp(punta, g:NextNumber(0, 0.38)),
			}
		end
		local enReposo = false
		durante(uso, function(t, entra)
			local q = c.rompe and math.max(0, t - c.rompe) or 0
			-- El último brote lleva como máximo 0,31 s de retraso y 0,35 s de luz.
			local quietas = q == 0 and t - c.t >= 0.66
			if quietas and enReposo and not entra then return end
			enReposo = quietas
			local avance = (1 - math.exp(-1.6 * q)) / 1.6
			local escala = q > 0 and 0.55 * (1 - q / 1.5) ^ 0.7 or 1
			for i, x in datos do
				local p, u = uso.piezas[i], t - c.t - x.ret
				if u <= 0 then
					p.Transparency, marcos[i] = 1, O
					continue
				end
				local k = rebote(u / 0.20) * escala
				local pos = x.base
				if q > 0 then
					pos += x.v * avance + V3(0, x.h * 0.4 - 9 * q * q, 0)
					pos = V3(pos.X, math.max(0.1, pos.Y), pos.Z)
				end
				-- La malla está centrada. El pivote de Blender queda 0,4 studs por encima del pie.
				marcos[i] = O * CF(pos) * CFrame.fromAxisAngle(x.eje, x.inc + x.giro * q) * CF(0, (x.h - 0.4) * k / 2, 0)
				p.Size, p.Transparency = x.tam * k, 0
				local luz = math.max(0, 1 - u / 0.35) + (q > 0 and math.max(0, 1 - q / 0.2) or 0)
				p.Color = claro(x.color, math.min(1, luz) * (op.reducir and 0.12 or 0.55))
			end
			workspace:BulkMoveTo(uso.piezas, marcos, Enum.BulkMoveMode.FireCFrameChanged)
		end)
	end

	function Capa.rastro(c)
		local id, m = c.de[1], c.de[2]
		local p = actores[id].partes[m]
		local centro = V3(0, -1.18, 0)
		if m == "ppi" or m == "ppd" then centro = V3(0, -0.95, -0.2)
		elseif m == "pi" or m == "pd" then centro = V3(0, 0, 0) end
		if c.punto then centro = V3(c.punto[1], c.punto[2], c.punto[3]) end -- por ejemplo, la hoja del arma
		centro -= V3(0, D.actores[id].articulado and CENTRO[m] or 0, 0)
		local lado = V3(c.ancho or 0.62, 0, 0)
		local a, b = Instance.new("Attachment"), Instance.new("Attachment")
		a.Position, b.Position, a.Parent, b.Parent = centro - lado, centro + lado, p, p
		local e = Instance.new("Trail")
		e.Attachment0, e.Attachment1, e.FaceCamera = a, b, true
		e.Lifetime, e.MinLength, e.LightEmission, e.LightInfluence = 0.155, 0.025, 1, 0
		e.Color, e.Transparency, e.WidthScale = ColorSequence.new(claro(P.brillo, 0.45)), NumberSequence.new(0, 1), NumberSequence.new(1, 0)
		e.Enabled, e.Parent = false, p
		table.insert(pasos, function(t)
			local visible = t >= c.t[1] and t <= c.t[2]
			if visible ~= e.Enabled then e.Enabled = visible end
		end)
	end

	-- Carteles en coordenadas locales. Un soporte común, tamaño en studs y reloj de escena.
	local function carteles(c, niebla)
		local zona = c.zona or (niebla and { 34, 22 } or { 16, 8, 14 })
		local origen = c.pos and mundo(c.pos) or O * V3(0, 0, niebla and -3 or 0)
		local soporte = pieza("Part", { Size = V3(0.1, 0.1, 0.1), CFrame = CF(origen) * O.Rotation, Transparency = 1, Parent = raiz })
		local col = c.color and color(c.color) or (niebla and P.halo:Lerp(C3(0.62, 0.65, 0.69), 0.72) or claro(P.brillo, 0.35))
		local textura = niebla and (tex.bruma or tex.humo) or (tex[c.textura or "petalo"] or tex.copo)
		local n = math.max(1, math.round((c.n or (niebla and 34 or 60)) * cantidad))
		local lista, g = {}, Random.new(D.semilla + n)
		for i = 1, n do
			local a, gui, im = Instance.new("Attachment"), Instance.new("BillboardGui"), Instance.new("ImageLabel")
			gui.Adornee, gui.LightInfluence, gui.Brightness, gui.Enabled = a, 0, niebla and 0.8 or (c.brilla or 0.9) * 2, false
			im.BackgroundTransparency, im.Size, im.Image = 1, UDim2.fromScale(1, 1), textura
			local x, y, z, fase = g:NextNumber(), g:NextNumber(), g:NextNumber(), g:NextNumber(0, TAU)
			local matiz = 0.7 + (niebla and 0.6 * z or 0.5 * y)
			im.ImageColor3 = C3(col.R * matiz, col.G * matiz, col.B * matiz)
			local r = niebla and g:NextNumber(3.4, 8) or (c.tam or 0.32) * g:NextNumber(0.6, 1.3)
			im.Parent, gui.Parent, a.Parent = gui, a, soporte
			lista[i] = { a = a, gui = gui, im = im, x = x, y = y, z = z, fase = fase, r = r }
		end
		local a, b = c.t[1], c.t[2]
		local viento = c.viento or (niebla and 1.1 or 1.2)
		table.insert(pasos, function(t, cam)
			local f = niebla and ventana(t, a, b, 1.4, 1.2) or ventana(t, a, b, 0.8, 0.8)
			for _, q in lista do
				if f <= 0 then q.gui.Enabled = false; continue end
				local p, r, alfa, giro
				if niebla then
					local x = (2 * q.x + t * viento * (0.5 + q.z) / zona[1]) % 2 - 1
					p = V3(x * zona[1], (c.alto or 2.2) * (0.35 + 0.8 * q.z) + 0.25 * math.sin(t * 0.6 + q.z * 9), (1 - 2 * q.y) * zona[2])
					local d = (origen + O:VectorToWorldSpace(p) - cam.Position).Magnitude
					alfa = (c.densidad or 1) * f * 0.30 * math.min(1, (1 - math.abs(x)) * 4) * math.clamp((d - 5) / 9, 0, 1)
					r, giro = q.r * (1 + 0.1 * math.sin(t * 0.5 + q.z * 7)), q.z * 6 + t * 0.04 * (q.z - 0.5)
				else
					local h = zona[3] or 14
					local z = 1 - (1 - q.z + (t - a) * (c.cae or 1.5) * (0.7 + 0.5 * q.x) / h) % 1
					local x = (q.x + (t - a) * viento / (2 * zona[1])) % 1 * 2 - 1
					p = V3(x * zona[1] + 0.7 * math.sin(t * 1.3 + q.fase), z * h, (1 - 2 * q.y) * zona[2] - 0.5 * math.cos(t * 1.1 + q.fase))
					r = q.r * (0.35 + 0.65 * math.abs(math.cos(t * 1.7 + q.fase)))
					alfa, giro = f * math.min(1, z * 9, (1 - z) * 7), q.fase + t * (q.y - 0.5) * 3
				end
				q.gui.Enabled = alfa > 0
				q.a.Position, q.gui.Size = p, UDim2.fromScale(2 * r, 2 * r)
				q.im.ImageTransparency, q.im.Rotation = 1 - math.min(1, alfa), -math.deg(giro)
			end
		end)
	end
	function Capa.niebla(c) carteles(c, true) end
	function Capa.caen(c) carteles(c, false) end

	function Capa.escudo(c)
		local v, caras, uv, n, filas = {}, {}, {}, 48, 14
		for j = 0, filas do
			local el = j * math.pi / (2 * filas)
			for i = 0, n do
				local an = i * TAU / n
				local x, y, z = math.cos(an) * math.cos(el), math.sin(el), -math.sin(an) * math.cos(el)
				table.insert(v, x); table.insert(v, y); table.insert(v, z)
				table.insert(uv, 0.5 + x * 0.49 * (1 - 0.35 * y)); table.insert(uv, 0.5 + z * 0.49 * (1 - 0.35 * y))
				if i < n and j < filas then
					local k = j * (n + 1) + i + 1
					local l = k + n + 1
					for _, h in { k, k + 1, l } do table.insert(caras, h) end
					if j + 1 < filas then for _, h in { l, k + 1, l + 1 } do table.insert(caras, h) end end
				end
			end
		end
		local domo = malla(v, caras, uv)
		local mallaLista = domo ~= nil
		if domo and tex.escudo then domo.TextureID = tex.escudo end
		domo = domo or pieza("Part", { Shape = Enum.PartType.Ball })
		local base, col = CF(mundo(c.pos)) * O.Rotation, claro(P.brillo, 0.12)
		domo.Material = mallaLista and tex.escudo and Enum.Material.Neon or Enum.Material.ForceField
		domo.Color, domo.Transparency, domo.Parent = col, 1, raiz
		local borde = aro(0.97)
		borde.Material, borde.Color, borde.Transparency, borde.CFrame, borde.Parent = Enum.Material.Neon, col, 1, base, raiz
		-- Círculos sobre la esfera centrados en la normal del impacto. Oculta los arcos bajo el suelo.
		local ondas, seg = {}, 24
		for _, golpe in c.golpes or {} do
			local an = math.rad(golpe[2])
			local normal = V3(math.cos(an) * 0.86, 0.5, -math.sin(an) * 0.86).Unit
			local lado = V3(math.sin(an), 0, math.cos(an))
			local arriba = lado:Cross(normal)
			local onda = { t = golpe[1], eje = normal, puntos = {}, haces = {}, dirs = {} }
			for i = 1, seg do
				local a = Instance.new("Attachment")
				a.Parent = domo
				onda.puntos[i] = a
				onda.dirs[i] = lado * math.cos(i * TAU / seg) + arriba * math.sin(i * TAU / seg)
			end
			for i = 1, seg do
				local h = Instance.new("Beam")
				h.Attachment0, h.Attachment1, h.FaceCamera = onda.puntos[i], onda.puntos[i % seg + 1], true
				h.LightEmission, h.Color, h.Enabled, h.Parent = 1, ColorSequence.new(claro(col, 0.55)), false, domo
				onda.haces[i] = h
			end
			table.insert(ondas, onda)
		end
		local a, b = c.t[1], c.t[2]
		table.insert(pasos, function(t)
			local vivo = a < t and t < b
			local r = math.max(0.01, c.radio * rebote((t - a) / 0.5) * (1 + 0.008 * math.sin(t * 6)))
			local dy = mallaLista and r / 2 or 0
			domo.CFrame, domo.Size = base * CF(0, dy, 0), V3(2 * r, mallaLista and r or 2 * r, 2 * r)
			domo.Transparency = 1 - 0.30 * ventana(t, a, b, 0.2, 0.3)
			borde.Size, borde.Transparency = V3(2 * r, 0.08, 2 * r), vivo and 0.5 or 1
			for _, onda in ondas do
				local u = t - onda.t
				local activa = vivo and u >= 0 and u < 0.7
				if activa then
					local ang = math.max(0.04, u * 2.6)
					local centro = onda.eje * (r * math.cos(ang)) - V3(0, dy, 0)
					for i, p in onda.puntos do p.Position = centro + onda.dirs[i] * (r * math.sin(ang)) end
				end
				for i, h in onda.haces do
					h.Enabled = activa and math.min(onda.puntos[i].Position.Y, onda.puntos[i % seg + 1].Position.Y) >= -dy
					if h.Enabled then h.Width0, h.Width1 = r * 0.14 * (1 - u / 0.7), r * 0.14 * (1 - u / 0.7) end
				end
			end
		end)
	end

	function Capa.imagen(c)
		-- texturas[imagen_N] admite un id o una secuencia de ids a los fps del guion.
		local ids = tex[c.textura]
		if not ids or #ids == 0 then warn("Falta la textura " .. tostring(c.textura)); return end
		if type(ids) == "string" then ids = { ids } end
		local pos = c.pos and mundo(c.pos) or O * V3(0, 5, -2)
		local p = pieza("Part", { Transparency = 1, Parent = raiz })
		local gui, im = Instance.new("SurfaceGui"), Instance.new("ImageLabel")
		local aspecto = c.proporcion or 1
		gui.Face, gui.LightInfluence, gui.Brightness = Enum.NormalId.Front, 0, c.brillo or 1.6
		gui.SizingMode, gui.CanvasSize = Enum.SurfaceGuiSizingMode.FixedSize, Vector2.new(768 * aspecto, 768)
		im.BackgroundTransparency, im.Size, im.Image = 1, UDim2.fromScale(1, 1), ids[1]
		im.Parent, gui.Enabled, gui.Parent = gui, false, p
		local a, b = c.t[1], c.t[2]
		table.insert(pasos, function(t, cam)
			gui.Enabled = a < t and t < b
			if not gui.Enabled then return end
			local u = (t - a) / 0.5
			local h = (c.alto or 6) * ((c.entra or "rebote") == "rebote" and rebote(u) or 1)
			local w = h * aspecto * (c.entra == "barrido" and math.min(1, u) or 1)
			p.Size = V3(math.max(0.01, w), math.max(0.01, h), 0.05)
			p.CFrame = CF(pos) * (c.mira == false and O.Rotation or cam.Rotation) * CFrame.Angles(0, math.pi, 0)
			im.ImageTransparency = 1 - ventana(t, a, b, 0.25, 0.3)
			im.Image = ids[1 + math.floor((t - a) * (c.fps or 15)) % #ids]
		end)
	end

	function Capa.sello(c)
		local b2 = P.brillo2 or P.brillo
		local giro = c.suelo and CFrame.Angles(-math.pi / 2, 0, 0) or CFrame.Angles(math.rad(c.inclina or 0), 0, 0)
		for i, d in { { 0, P.brillo, 11, 0, 0 }, { 1, b2, -17, 0.30, 0.22 }, { 2, P.brillo, 30, 0.62, 0.42 }, { 1, P.brillo, 7, -0.35, 0.34 } } do
			local pinta = lamina("sello" .. d[1], claro(d[2], 0.12), 3)
			local base, visto = CF(mundo(c.pos)) * O.Rotation * giro, false
			table.insert(pasos, function(t)
				local a, b, q = c.t[1], c.t[2], d[5]
				if t <= a + q or t >= b then if visto then visto = false; pinta(base, 0.05, 0) end; return end
				visto = true
				local k = rebote((t - a - q) / 0.75) * (1 - 0.92 * tramo(t, b - 0.3, b) ^ 2) * (1 + 0.012 * math.sin(t * 5 + i - 1))
				local g = d[3] * (t - a) + 200 * math.exp(-(t - a - q) * 2.6) * math.sign(d[3])
				pinta(base * CF(0, 0, d[4]) * CFrame.Angles(0, 0, math.rad(g)), 2 * c.radio * k * (i == 4 and 1.28 or 1), ventana(t, a + q, b, 0.25, 0.22) * (i == 4 and 0.28 or 0.95))
			end)
		end
	end
	function Capa.remolino(c)
		for i, d in { { P.brillo, -62, 1 }, { P.brillo2 or P.brillo, -96, 0.74 }, { claro(P.brillo, 0.4), -150, 0.5 } } do
			local pinta = lamina("remolino", d[1], 2.4)
			table.insert(pasos, function(t)
				local a, b = c.t[1], c.t[2]
				pinta(CF(mundo(c.pos) + V3(0, 0.03 + 0.05 * i, 0)) * O.Rotation * CFrame.Angles(-math.pi / 2, 0, 0) * CFrame.Angles(0, 0, math.rad(d[2] * (t - a) + i * 70)), 2 * c.radio * d[3] * salida((t - a - 0.08 * i) / 0.8), t > a and t < b and ventana(t, a, b, 0.4, 0.5) or 0)
			end)
		end
	end
	function Capa.cintas(c)
		for k = 0, c.n - 1 do
			for h = 1, 4 do
				local a0, p = punto(mundo(c.pos))
				local a1 = Instance.new("Attachment")
				a0.Position, a1.Position, a1.Parent = V3(0, 0.05, 0), V3(0, -0.05, 0), p
				local e = Instance.new("Trail")
				e.Attachment0, e.Attachment1, e.FaceCamera, e.LightEmission, e.LightInfluence, e.Lifetime, e.MinLength, e.Enabled = a0, a1, true, 1, 0, 0.75, 0.05, false
				e.Color, e.Transparency = ColorSequence.new(claro(h % 2 == 0 and (P.brillo2 or P.brillo) or P.brillo, h == 1 and 0.4 or 0.05)), NumberSequence.new(0, 1)
				e.WidthScale, e.Parent = NumberSequence.new(1, 0), p
				table.insert(pasos, function(t)
					local a, b = c.t[1], c.t[2]
					local v = t > a and t < b
					if v ~= e.Enabled then e.Enabled = v end
					if not v then return end
					local R = c.radio * salida((t - a) / 1.1) * (1 + 0.5 * tramo(t, b - 0.6, b)) * (1 + (h - 2) * 0.03)
					local w = t * (2.3 + 0.22 * k) + k * TAU / c.n + (h - 2) * 0.014
					local r = R * (1 + 0.13 * math.sin(w * 2 + k))
					local y = math.sin(w + k * 1.3) * R * math.sin(math.rad(16 + 15 * k)) * 0.95 + c.alto + 0.4 * math.sin(w * 3 + k)
					p.CFrame = CF(O * V3(c.pos[1] + math.cos(w) * r, math.max(0.15, y + c.pos[2]), c.pos[3] - math.sin(w) * r * 0.86))
				end)
			end
		end
	end
	function Capa.glifos(c)
		local _, p = punto(mundo(c.pos) + V3(0, c.alto, 0))
		p.Size = V3(c.radio * 2.2, 8, c.radio * 1.6)
		local e = emisor(p, { Texture = tex.glifos or tex.copo, LightEmission = 1, Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.2, tex.glifos and 0.9 or 0.3), NumberSequenceKeypoint.new(0.8, tex.glifos and 0.9 or 0.3), NumberSequenceKeypoint.new(1, 0) }), Color = ColorSequence.new(claro(P.brillo2 or P.brillo, 0.2)), Lifetime = NumberRange.new(1.6, 2.6), Speed = NumberRange.new(0.3, 1.1), SpreadAngle = Vector2.new(180, 180) })
		if tex.glifos then e.FlipbookLayout, e.FlipbookStartRandom, e.FlipbookFramerate = Enum.ParticleFlipbookLayout.Grid4x4, true, NumberRange.new(0) end
		chorro(e, c.n * 2, c.t[1], c.t[2] - 1.2)
	end
	function Capa.destellos4(c)
		local _, p = punto(mundo(c.pos))
		p.Size = V3(c.radio * 2, c.radio * 2, 0.2)
		local e = emisor(p, { Texture = tex.estrella or tex.destello, LightEmission = 1, Shape = Enum.ParticleEmitterShape.Disc, ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface, EmissionDirection = Enum.NormalId.Front, Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.5, 1.1, 0.5), NumberSequenceKeypoint.new(1, 0) }), Lifetime = NumberRange.new(0.5, 1), Speed = NumberRange.new(0) })
		chorro(e, c.n * (c.t[2] - c.t[1]), c.t[1], c.t[2] - 0.6)
	end
	function Capa.estela(c)
		local n = math.max(2, math.round((c.n or 5) * math.min(1, cantidad + 0.2)))
		local A, col = D.actores[c.sigue], P.brillo
		local pose, f = {}, {}
		for k = 1, n do
			local retraso = 0.032 * k
			local uso = turno(c.t[1] + retraso, c.t[2] + retraso)
			local copia, tam = {}, A.articulado and ART or TAM
			for m in tam do copia[m] = reserva(uso, "Part") end
			durante(uso, function(t, entra)
				local u = t - retraso
				calcula(interpola(A, u, pose), u, A.fase, O, f)
				for m, p in copia do
					if entra then
						p.Size, p.Material, p.Color = tam[m], Enum.Material.ForceField, col
						p.Transparency = 0.35 + 0.5 * k / n
					end
					p.CFrame = caja(f[m], m, A.articulado)
				end
			end)
		end
	end
	function Capa.humo(c)
		local _, p = punto(mundo(c.pos) + V3(0, 0.6, 0))
		p.Size = V3(c.radio * 0.5, 0.6, c.radio * 0.5)
		local e = emisor(p, { Texture = tex.humo, LightEmission = 0, LightInfluence = 0.6, Color = ColorSequence.new(color(c.color or { 0.65, 0.6, 0.56 })), Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.45), NumberSequenceKeypoint.new(0.3, 0.6), NumberSequenceKeypoint.new(1, 1) }), Size = NumberSequence.new(c.radio * 0.18, c.radio * 0.62), Lifetime = NumberRange.new((c.dura or 2) * 0.6, c.dura or 2), Speed = NumberRange.new(c.radio * 1.2, c.radio * 3), Drag = 4.5, EmissionDirection = Enum.NormalId.Top, SpreadAngle = Vector2.new(84, 84), Rotation = NumberRange.new(0, 360), RotSpeed = NumberRange.new(-25, 25) })
		local hecho = false
		table.insert(pasos, function(t) if t >= c.t and not hecho then hecho = true; rafaga(e, c.n or 40) end end)
	end
	local pantalla
	function Capa.lineas(c)
		local gui = op.interfaz or (Players.LocalPlayer and Players.LocalPlayer:FindFirstChildOfClass("PlayerGui"))
		if not gui or op.reducir then return end
		if not pantalla then
			pantalla = Instance.new("ScreenGui")
			pantalla.Name, pantalla.IgnoreGuiInset, pantalla.DisplayOrder, pantalla.Parent = "EfectoLineas", true, -5, gui
			local s = pantalla
			table.insert(cierres, function() s:Destroy() end)
		end
		local grupo = Instance.new("Frame")
		grupo.BackgroundTransparency, grupo.Size, grupo.Visible, grupo.Parent = 1, UDim2.fromScale(1, 1), false, pantalla
		local fs = {}
		for i = 1, 36 do
			local a, d = (i + azar:NextNumber(-0.3, 0.3)) / 36 * TAU, azar:NextNumber(0.36, 0.6)
			local f = Instance.new("Frame")
			f.AnchorPoint, f.BorderSizePixel, f.BackgroundColor3 = Vector2.new(0.5, 0.5), 0, claro(P.brillo, 0.75)
			f.Position, f.Size, f.Rotation, f.Parent = UDim2.fromScale(0.5 + math.cos(a) * d * 0.9, 0.5 + math.sin(a) * d * 0.9), UDim2.new(azar:NextNumber(0.15, 0.4), 0, 0, azar:NextInteger(1, 4)), math.deg(a), grupo
			fs[i] = f
		end
		table.insert(pasos, function(t)
			local u = (t - c.t) / c.dura
			local v = u >= 0 and u < 1
			if v ~= grupo.Visible then grupo.Visible = v end
			if v then for _, f in fs do f.BackgroundTransparency = 1 - 0.75 * (1 - u) * math.min(1, c.fuerza) end end
		end)
	end
	local marco
	function Capa.marco(c)
		if op.reducir then return end
		local tinte = claro(P.brillo, 0.6)
		table.insert(pasos, function(t) if t >= c.t and t < c.t + c.dura then marco = tinte end end)
	end
	table.insert(cierres, function() marco = nil end)

	for _, c in D.capas do
		if Capa[c.tipo] then
			local antes = {}
			for k, v in P do antes[k] = v end
			if c.paleta then for k, v in c.paleta do if type(v) == "table" then P[k] = color(v) end end; if not c.paleta.brillo2 then P.brillo2 = nil end end
			Capa[c.tipo](c)
			for k in P do P[k] = nil end
			for k, v in antes do P[k] = v end
		end
	end

	---------------------------------------------------------------- cámara
	local cortes, valores = planos(D.camara), {}
	-- Deriva lenta de mano y sacudida solo en los golpes.
	local function ruido(t, i, v) return math.noise(t * v + i * 13, i, 0.5) * 2 end
	local function deriva(t, a, v, d, g)
		return V3(ruido(t, a, v) * d + ruido(t, a, 10) * g,
			ruido(t, a + 1, v) * d + ruido(t, a + 1, 10) * g,
			ruido(t, a + 2, v) * d + ruido(t, a + 2, 10) * g)
	end
	local function camara(t)
		local p, o, f = encuadre(cortes, t, valores)
		local q = 0
		if not op.reducir then for _, s in D.sacudidas do if t >= s[1] and t < s[1] + s[3] then q += s[2] * (1 - (t - s[1]) / s[3]) ^ 2 end end end
		o += deriva(t, 1, 0.55, 0.07, q)
		p += deriva(t, 4, 0.45, 0.12, q * 0.7)
		return CFrame.lookAt(O * V3(p.X, math.max(0.35, p.Y), p.Z), O * o), f - math.min(7, 8.5 * q)
	end

	local obj = { duracion = Efecto.duracion(D) }
	function obj.paso(t)
		marco = nil
		local cam, fov = camara(t)
		for _, q in turnos do
			if q.visible and (t <= q.a or t >= q.b) then
				q.visible = false
				for _, p in q.piezas do p.Transparency = 1 end
			end
		end
		for _, f in pasos do f(t, cam) end
		local g = 0
		for _, v in golpes do g += v end
		tono.Brightness = math.min(0.35, 0.14 * g)
		-- Fotograma de impacto: un instante en dos tintas.
		tono.Saturation, tono.Contrast, tono.TintColor = marco and -1 or 0.08, marco and 2.5 or 0.08, marco or C3(1, 1, 1)
		marco = nil
		bloom.Intensity = 0.75 + math.min(1.2, 0.6 * g)
		return cam, fov
	end
	function obj.destruir()
		for _, f in cierres do f() end
		raiz:Destroy()
	end
	return obj
end

-- Reproduce en tiempo real en este cliente. Devuelve una función para cortarlo antes.
function Efecto.reproducir(D, op)
	op = op or {}
	local e = Efecto.crear(D, op)
	local cam = workspace.CurrentCamera
	local usa = op.camara ~= false
	local tipo, fov = cam.CameraType, cam.FieldOfView
	local ocultos, t0, con, marcas = {}, os.clock(), nil, {}
	for id in D.actores do
		if op[id] then
			for _, d in op[id]:GetDescendants() do
				if d:IsA("BasePart") or d:IsA("Decal") then ocultos[d] = d.Transparency; d.Transparency = 1 end
			end
		end
	end
	for _, c in D.capas do if c.tipo == "destello" then table.insert(marcas, { c.t, "golpe" }) end end
	local acabado = false
	local function fin()
		if acabado then return end
		acabado = true
		con:Disconnect()
		for d, v in ocultos do if d.Parent then d.Transparency = v end end
		if usa then cam.CameraType, cam.FieldOfView = tipo, fov end
		e.destruir()
		if op.alMarcar then op.alMarcar("fin") end
	end
	con = RunService.PreRender:Connect(function()
		local real = os.clock() - t0
		if real >= e.duracion then fin(); return end
		local t = Efecto.reloj(D, real)
		local ok, cf, f = pcall(e.paso, t)
		if not ok then warn("[Efecto]", cf); fin(); return end -- nunca dejar al jugador con la cámara secuestrada
		if usa then cam.CameraType, cam.CFrame, cam.FieldOfView = Enum.CameraType.Scriptable, cf, f end
		for i = #marcas, 1, -1 do
			if t >= marcas[i][1] then if op.alMarcar then task.spawn(op.alMarcar, marcas[i][2]) end; table.remove(marcas, i) end
		end
	end)
	return fin
end

return Efecto
