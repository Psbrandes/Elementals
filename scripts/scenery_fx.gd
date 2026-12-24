class_name SceneryFx
extends Node3D
## Vida do cenário moderno: luzes que tremulam (tochas, braseiros, velas), cristais que
## pulsam, halos de brilho, raios de sol, poeira e brasas flutuando. Montado por
## StageScenery.build() quando o bioma tem "lights", "motes" ou "rays".
##
## Tudo é só enfeite: nada aqui mexe na lógica da fase.

## [luz, energia base, tipo ("fogo" tremula, "cristal" pulsa devagar), fase do ruído]
var _lights: Array = []
## [halo, cor base, tipo, fase]
var _halos: Array = []
## [multimesh, sementes, cor, subida]
var _motes: Array = []
## [material, velocidade]: camadas que andam sozinhas (nuvens).
var _drifts: Array = []


## [nó, altura base, amplitude, fase]: camadas que balançam devagar (ilhas flutuantes).
var _bobs: Array = []
## [sprite, velocidade, y base, fase]: passarinhos voando em bando pelo céu.
var _birds: Array = []
var _bird_z := 0.0


func add_bob(node: Node3D, amplitude: float) -> void:
	_bobs.append([node, node.position.y, amplitude, _rng.randf() * TAU])


## Bando de passarinhos (folha de 2 quadros) numa distância z, voando para a direita.
## px = tamanho de 1 px da tela nessa distância.
func add_birds(texture: Texture2D, z: float, y: float, px: float, count: int) -> void:
	_bird_z = z
	for i in count:
		var bird := Sprite3D.new()
		bird.texture = texture
		bird.hframes = 2
		bird.pixel_size = px
		bird.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
		bird.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
		bird.no_depth_test = false
		bird.position = Vector3(-i * 14.0 * px + _rng.randf_range(-4, 4) * px, y + (absf(i - count / 2.0)) * 5.0 * px
			+ _rng.randf_range(-2, 2) * px, z)
		add_child(bird)
		_birds.append([bird, px * 26.0, bird.position.y, _rng.randf() * TAU, bird.position.x])


## Camada que anda sozinha na horizontal (nuvens, névoa), em uv por segundo.
func add_drift(material: StandardMaterial3D, speed: float) -> void:
	_drifts.append([material, speed])
var _time := 0.0
## Sorteio próprio: não pode gastar o randf() global, que a IA dos inimigos usa.
var _rng := RandomNumberGenerator.new()

static var _halo_texture: GradientTexture2D
static var _ray_texture: GradientTexture2D
static var _mote_texture: GradientTexture2D


## Uma fonte de luz num objeto do cenário: luz pontual que ilumina o chão e os objetos
## em volta e um halo de brilho somado por cima (o "glow" sem depender do render).
func add_source(at: Vector3, color: Color, energy: float, light_range: float, kind: String, halo_size: float) -> void:
	var phase := _rng.randf() * 100.0
	var light := OmniLight3D.new()
	light.light_color = color
	light.light_energy = energy
	light.omni_range = light_range
	# 1 unidade = 1 px: com o decaimento físico a luz sumiria em poucos px. Sem decaimento,
	# ela vai sumindo suave até o alcance.
	light.omni_attenuation = 0.0
	light.position = at + Vector3(0.0, 0.0, 6.0)
	add_child(light)
	_lights.append([light, energy, kind, phase])
	if halo_size <= 0.0:
		return
	var halo := Sprite3D.new()
	halo.texture = _halo()
	halo.pixel_size = halo_size / 64.0
	halo.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	halo.shaded = false
	halo.double_sided = true
	halo.no_depth_test = false
	halo.render_priority = 1
	halo.modulate = Color(color.r, color.g, color.b, 0.85)
	halo.position = at + Vector3(0.0, 0.0, 2.0)
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.albedo_texture = halo.texture
	material.vertex_color_use_as_albedo = true
	material.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	material.disable_fog = true
	halo.material_override = material
	add_child(halo)
	_halos.append([halo, halo.modulate, kind, phase])


## Raios de sol inclinados atrás da área de luta (faixas somadas, bem fracas).
func add_rays(left: float, right: float, z: float, color: Color, spacing: float) -> void:
	var x := left + _rng.randf_range(0.0, spacing)
	while x < right:
		var quad := QuadMesh.new()
		quad.size = Vector2(_rng.randf_range(26.0, 60.0), 420.0)
		var mesh := MeshInstance3D.new()
		mesh.mesh = quad
		mesh.position = Vector3(x, 150.0, z + _rng.randf_range(-20.0, 20.0))
		mesh.rotation_degrees = Vector3(0.0, 0.0, -24.0)
		var material := StandardMaterial3D.new()
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		material.albedo_texture = _ray()
		material.albedo_color = Color(color.r, color.g, color.b, _rng.randf_range(0.10, 0.18))
		material.disable_fog = true
		mesh.material_override = material
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mesh)
		x += _rng.randf_range(spacing * 0.6, spacing * 1.4)


## Partículas flutuando na fase inteira (poeira dourada nas ruínas, almas e brasas nas
## catacumbas). Feitas à mão num MultiMesh com o sorteio próprio: o CPUParticles3D usa o
## randf() global e mudaria a IA dos inimigos (e os testes).
func add_motes(left: float, right: float, z_far: float, z_near: float, color: Color, amount: int, rise: float,
		size: float) -> void:
	var quad := QuadMesh.new()
	quad.size = Vector2(size, size)
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.vertex_color_use_as_albedo = true
	material.albedo_texture = _mote()
	material.disable_fog = true
	quad.material = material
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = quad
	mm.instance_count = amount
	var inst := MultiMeshInstance3D.new()
	inst.multimesh = mm
	inst.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(inst)
	var seeds := PackedFloat32Array()
	for i in amount:
		# x, y inicial, z, fase, velocidade
		seeds.append_array([_rng.randf_range(left, right), _rng.randf_range(-10.0, 150.0), _rng.randf_range(z_far, z_near),
			_rng.randf() * TAU, _rng.randf_range(0.6, 1.4)])
	_motes.append([mm, seeds, color, rise])


func _update_motes() -> void:
	for entry: Array in _motes:
		var mm: MultiMesh = entry[0]
		var seeds: PackedFloat32Array = entry[1]
		var color: Color = entry[2]
		var rise: float = entry[3]
		for i in mm.instance_count:
			var k := i * 5
			var speed := seeds[k + 4]
			var y := fposmod(seeds[k + 1] + _time * rise * 4.0 * speed, 160.0) - 10.0
			var x := seeds[k] + sin(_time * 0.7 * speed + seeds[k + 3]) * 8.0
			mm.set_instance_transform(i, Transform3D(Basis(), Vector3(x, y, seeds[k + 2])))
			var a := 0.5 + 0.5 * sin(_time * 1.3 * speed + seeds[k + 3])
			mm.set_instance_color(i, Color(color.r, color.g, color.b, a * 0.85))


func _process(delta: float) -> void:
	_time += delta
	_update_motes()
	for d: Array in _drifts:
		var m: StandardMaterial3D = d[0]
		m.uv1_offset.x = fposmod(_time * float(d[1]), 1.0)
	for b: Array in _bobs:
		var node: Node3D = b[0]
		node.position.y = float(b[1]) + sin(_time * 0.6 + float(b[3])) * float(b[2])
	_update_birds()
	for entry: Array in _lights:
		(entry[0] as OmniLight3D).light_energy = float(entry[1]) * _flicker(entry[2], float(entry[3]))
	for entry: Array in _halos:
		var base: Color = entry[1]
		var k := _flicker(entry[2], float(entry[3]))
		(entry[0] as Sprite3D).modulate = Color(base.r, base.g, base.b, base.a * k)


## O bando cruza o céu, sai pela direita da tela e volta pela esquerda um tempo depois.
func _update_birds() -> void:
	if _birds.is_empty():
		return
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	var depth := camera.position.z - _bird_z
	var half := depth * 0.5
	var cycle := half * 2.0 + depth * 0.6
	for b: Array in _birds:
		var bird: Sprite3D = b[0]
		var travel := fposmod(_time * float(b[1]) + float(b[4]) + half, cycle) - half
		bird.position.x = camera.position.x + travel
		bird.position.y = float(b[2]) + sin(_time * 2.0 + float(b[3])) * 1.5 * bird.pixel_size
		bird.frame = int(_time * 6.0 + float(b[3])) % 2


func _flicker(kind: String, phase: float) -> float:
	var t := _time + phase
	if kind == "fogo":
		return 0.82 + 0.12 * sin(t * 9.3) + 0.08 * sin(t * 23.7) + 0.05 * sin(t * 4.1)
	return 0.85 + 0.15 * sin(t * 1.6)


static func _halo() -> GradientTexture2D:
	if _halo_texture == null:
		var g := Gradient.new()
		g.set_color(0, Color(1, 1, 1, 0.8))
		g.set_color(1, Color(1, 1, 1, 0.0))
		g.add_point(0.35, Color(1, 1, 1, 0.3))
		_halo_texture = GradientTexture2D.new()
		_halo_texture.gradient = g
		_halo_texture.fill = GradientTexture2D.FILL_RADIAL
		_halo_texture.fill_from = Vector2(0.5, 0.5)
		_halo_texture.fill_to = Vector2(0.5, 0.0)
		_halo_texture.width = 64
		_halo_texture.height = 64
	return _halo_texture


static func _ray() -> GradientTexture2D:
	if _ray_texture == null:
		var g := Gradient.new()
		g.set_color(0, Color(1, 1, 1, 0.0))
		g.set_color(1, Color(1, 1, 1, 0.0))
		g.add_point(0.5, Color(1, 1, 1, 1.0))
		_ray_texture = GradientTexture2D.new()
		_ray_texture.gradient = g
		_ray_texture.fill_from = Vector2(0.0, 0.5)
		_ray_texture.fill_to = Vector2(1.0, 0.5)
		_ray_texture.width = 32
		_ray_texture.height = 4
	return _ray_texture


static func _mote() -> GradientTexture2D:
	if _mote_texture == null:
		var g := Gradient.new()
		g.set_color(0, Color(1, 1, 1, 1.0))
		g.set_color(1, Color(1, 1, 1, 0.0))
		_mote_texture = GradientTexture2D.new()
		_mote_texture.gradient = g
		_mote_texture.fill = GradientTexture2D.FILL_RADIAL
		_mote_texture.fill_from = Vector2(0.5, 0.5)
		_mote_texture.fill_to = Vector2(0.5, 0.0)
		_mote_texture.width = 16
		_mote_texture.height = 16
	return _mote_texture
