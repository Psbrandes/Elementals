class_name StageScenery
## Cenário 3D da fase, montado em código a partir das seções da fase. O padrão é o
## Templo dos Elementos em ruínas (arte de tools/gerar_templo.py), num terraço no alto da
## montanha: a fase 1 de manhã e a fase 2 ao pôr do sol, na entrada das catacumbas
## (Cemitério de Ferro). Também dá para
## jogar na vila medieval (tools/gerar_reino.py), em 4 cenários elementais (Terra, Deserto,
## Natureza e Vulcão, de tools/gerar_cenarios.py) e no ferro-velho antigo (CraftPix).
## Cada um fica em assets/scenery/biomas/<id>/.
## Para trocar a arte de um cenário: bg_1..4.png, chao.png, barril.png, caixa.png e props/
## (e, se o bioma usar, chao_fundo.png e borda.png).
## No cenário padrão, cada fase troca a arte, o céu e as luzes pela chave "scenery" de
## scripts/fases.gd. Nos outros vale o bioma escolhido em todas as fases.
##
## - Fundo: 4 camadas (céu + 3) em painéis cada vez mais longe da câmera, então
##   a perspectiva já dá o parallax (o céu quase parado, as silhuetas perto andando).
##   Com "layers" (o templo) o chão acaba na beira de um penhasco e atrás dele fica o
##   horizonte: várias camadas de parallax (_parallax) que se encaixam na mesma faixa
##   da tela, com nuvens andando, ilhas balançando e passarinhos (SceneryFx).
## - Chão com a textura do bioma, do fundo até a frente da câmera. Com "floor_back" o
##   chão atrás da área de luta é outro (grama atrás da rua), com o meio-fio "curb" na emenda.
##   Com "floor_px" cada pixel da textura vale 1 unidade (fica do tamanho dos heróis).
## - Marcos ("landmarks"): objetos grandes em pontos fixos da fase (o santuário atrás da
##   arena do chefe, a porta selada...), em vez de sorteados.
## - Objetos em pé no chão, virados para a câmera: uma fileira atrás da área de
##   luta, uma mais funda com os objetos grandes e uns detalhes pequenos perto da câmera.
##
## Medidas em pixels da arte (1 unidade 3D = 1 px). O chão jogável vai de
## FLOOR_BACK (fundo) a FLOOR_FRONT (perto da câmera).

const FLOOR_BACK := (Stage.FLOOR_TOP - View3D.FLOOR_MID) * View3D.DEPTH_SCALE
const FLOOR_FRONT := (Stage.FLOOR_BOTTOM - View3D.FLOOR_MID) * View3D.DEPTH_SCALE
const MARGIN := 400.0
const DIR := "res://assets/scenery/biomas/"
## Tamanho de um ladrilho do chão no 3D (a textura tem 4x4 ladrilhos).
const FLOOR_TILE := 32.0
const FLOOR_DEEP := -950.0
## Camadas do fundo, da mais longe (céu) à mais perto: z, base e altura do painel.
const BACKGROUND := [
	{"z": -900.0, "bottom": -120.0, "height": 720.0},
	{"z": -680.0, "bottom": -70.0, "height": 440.0},
	{"z": -500.0, "bottom": -40.0, "height": 340.0},
	{"z": -340.0, "bottom": -10.0, "height": 250.0},
]

## Ordem em que a tela de seleção oferece os cenários.
const ORDER := ["ruinas", "vila", "terra", "deserto", "natureza", "vulcao", "ferro_velho"]
## Cada bioma: nome, cor do céu (alto da camada 1, para o fundo da câmera emendar),
## luzes, nomes das seções da fase e os objetos de cada fileira
## ([arquivo, escala mínima, escala máxima]; a frente só tem o arquivo).
const BIOMES := {
	"ruinas": {
		"name": "Templo dos Elementos", "element": "Todos", "color": Color("e8d4a8"),
		"sky": Color("3a5a8a"), "ambient": Color("e4e2f2"), "sun": Color("fff0d0"), "floor": Color(1.0, 1.0, 1.0),
		"ambient_energy": 0.85, "sun_energy": 0.35,
		"barrel_tint": Color(1.0, 1.0, 1.0), "floor_px": true,
		"floor_back": "chao_fundo.png", "curb": "borda.png", "deep_gap": [0.0, 30.0],
		# Terraço do templo na beira do penhasco: atrás dele, o horizonte em camadas de parallax
		# (quanto mais longe, mais devagar): céu, montanhas, mar de nuvens, ilhas flutuantes
		# (que balançam), nuvens perto e picos de pedra. [arquivo, z, vento uv/s, balanço px]
		"floor_end": -250.0, "deep_z": [-215.0, -245.0], "landmark_z": -205.0,
		"layers": [["ceu.png", -20000.0, 0.0], ["nuvens_altas.png", -9000.0, 0.003], ["montanhas.png", -6000.0, 0.0], ["nuvens_longe.png", -2600.0, 0.002],
			["ilhas.png", -1500.0, 0.0, 1.5], ["nuvens_perto.png", -800.0, 0.004], ["picos.png", -560.0, 0.0]],
		"birds": ["passaros.png", -1100.0, 5],
		# Visual moderno: chão e objetos recebem luz (ambiente frio + sol quente), as fontes
		# de luz tremulam, poeira dourada no ar, raios de sol e névoa no fundo.
		"floor_shaded": true, "props_shaded": true,
		"motes": [["ffe2a0", 420, 1.5, 2.0]], "rays": ["fff0c8", 170.0], "fog": ["b8c8d8", 0.45, 650.0, 1500.0],
		# [cor, energia, alcance, altura da fonte (px da arte), halo, tipo]
		"lights": {"braseiro": ["ffa040", 1.4, 80.0, 32.0, 40.0, "fogo"], "lanterna": ["ffc870", 0.8, 50.0, 26.0, 26.0, "fogo"],
			"cristais_cristal": ["d0a8ff", 0.6, 45.0, 14.0, 26.0, "cristal"], "cristais_gelo": ["a8f0ff", 0.6, 45.0, 12.0, 22.0, "cristal"],
			"cristal_grande": ["d0a8ff", 1.2, 90.0, 50.0, 70.0, "cristal"], "santuario": ["ffc860", 1.8, 140.0, 40.0, 90.0, "fogo"],
			"altar_fogo": ["ff8a5e", 0.9, 60.0, 46.0, 34.0, "cristal"], "altar_agua": ["7eb0ff", 0.9, 60.0, 46.0, 34.0, "cristal"], "altar_folha": ["7ee09a", 0.9, 60.0, 46.0, 34.0, "cristal"], "altar_vento": ["d8fff0", 0.9, 60.0, 46.0, 34.0, "cristal"], "altar_terra": ["ffc070", 0.9, 60.0, 46.0, 34.0, "cristal"], "altar_metal": ["d0d8ff", 0.9, 60.0, 46.0, 34.0, "cristal"], "altar_cristal": ["d0a8ff", 0.9, 60.0, 46.0, 34.0, "cristal"], "altar_gelo": ["a8f0ff", 0.9, 60.0, 46.0, 34.0, "cristal"],
			"estatua_fogo": ["ff8a5e", 0.6, 50.0, 87.0, 24.0, "cristal"], "estatua_agua": ["7eb0ff", 0.6, 50.0, 87.0, 24.0, "cristal"], "estatua_folha": ["7ee09a", 0.6, 50.0, 87.0, 24.0, "cristal"], "estatua_vento": ["d8fff0", 0.6, 50.0, 87.0, 24.0, "cristal"], "estatua_terra": ["ffc070", 0.6, 50.0, 87.0, 24.0, "cristal"], "estatua_metal": ["d0d8ff", 0.6, 50.0, 87.0, 24.0, "cristal"], "estatua_cristal": ["d0a8ff", 0.6, 50.0, 87.0, 24.0, "cristal"], "estatua_gelo": ["a8f0ff", 0.6, 50.0, 87.0, 24.0, "cristal"]},
		"sections": ["Escadaria em ruínas", "Colunata", "Santuário dos elementos"],
		"back": [["coluna1", 1.0, 1.0], ["coluna2", 1.0, 1.0], ["coluna3", 1.0, 1.0], ["tambor", 1.0, 1.0],
			["entulho", 1.0, 1.0], ["entulho2", 1.0, 1.0], ["urna", 1.0, 1.0], ["urna2", 1.0, 1.0],
			["estela", 1.0, 1.0], ["estela2", 1.0, 1.0], ["lanterna", 1.0, 1.0],
			["braseiro", 1.0, 1.0], ["cristais_cristal", 1.0, 1.0], ["cristais_gelo", 1.0, 1.0],
			["moita", 0.9, 1.0], ["moita_flor", 0.9, 1.0], ["braseiro", 1.0, 1.0], ["altar_fogo", 1.0, 1.0], ["altar_agua", 1.0, 1.0],
			["altar_folha", 1.0, 1.0], ["altar_vento", 1.0, 1.0], ["altar_terra", 1.0, 1.0], ["altar_metal", 1.0, 1.0],
			["altar_cristal", 1.0, 1.0], ["altar_gelo", 1.0, 1.0]],
		"deep": [["balaustrada", 1.0, 1.0], ["balaustrada2", 1.0, 1.0], ["balaustrada_quebrada", 1.0, 1.0],
			["balaustrada", 1.0, 1.0], ["coluna2", 1.0, 1.0], ["balaustrada2", 1.0, 1.0], ["moita", 0.9, 1.0],
			["coluna_inteira", 1.0, 1.0], ["balaustrada_quebrada", 1.0, 1.0], ["obelisco_agua", 0.8, 0.8]],
		"front": ["grama1", "grama2", "pedrinhas", "flores"],
		# [objeto, x na fase, z (0 = fileira funda), escala]
		"landmarks": [["estatua_fogo", 300.0, 0.0, 1.0], ["estatua_agua", 640.0, 0.0, 1.0], ["cristal_grande", 1000.0, 0.0, 1.0],
			["estatua_folha", 1330.0, 0.0, 1.0], ["estatua_vento", 1700.0, 0.0, 1.0], ["estatua_terra", 2080.0, 0.0, 1.0],
			["estatua_metal", 2450.0, 0.0, 1.0], ["estatua_cristal", 2700.0, 0.0, 1.0], ["santuario", 2930.0, -30.0, 1.0],
			["estatua_gelo", 3170.0, 0.0, 1.0]],
	},
	"vila": {
		"name": "Reino de Pedravale", "element": "Reino", "color": Color("f0c070"),
		"sky": Color("2e3e6a"), "ambient": Color("b0a0a0"), "sun": Color("ffd8a8"), "floor": Color(1.0, 1.0, 1.0),
		"barrel_tint": Color(1.0, 1.0, 1.0), "floor_px": true,
		"floor_back": "chao_fundo.png", "curb": "borda.png", "deep_gap": [60.0, 110.0],
		"sections": ["Portão da vila", "Mercado", "Praça do templo"],
		"back": [["barril", 0.9, 1.0], ["barris", 0.9, 1.0], ["caixas", 0.9, 1.0], ["caixa", 0.9, 1.0],
			["sacos", 0.9, 1.0], ["feno", 0.9, 1.0], ["cerca", 0.9, 1.0], ["carroca", 0.9, 1.0],
			["lampiao", 1.0, 1.0], ["estandarte_fogo", 1.0, 1.0], ["estandarte_agua", 1.0, 1.0],
			["estandarte_folha", 1.0, 1.0], ["estandarte_cristal", 1.0, 1.0], ["barraca_frutas", 0.95, 1.0],
			["barraca_potes", 0.95, 1.0], ["floreira", 0.9, 1.0], ["banco", 0.9, 1.0], ["placa", 0.9, 1.0],
			["aboboras", 0.9, 1.0], ["moita", 0.9, 1.0], ["moita_flor", 0.9, 1.0]],
		"deep": [["casa1", 1.0, 1.0], ["casa2", 1.0, 1.0], ["casa3", 1.0, 1.0], ["casa4", 1.0, 1.0],
			["carvalho1", 0.95, 1.05], ["carvalho2", 0.95, 1.05], ["casa1", 1.0, 1.0], ["casa3", 1.0, 1.0]],
		"front": ["grama1", "grama2", "pedrinhas", "flores"],
		# [objeto, x na fase, z (0 = fileira funda), escala]
		"landmarks": [["torre", 40.0, -40.0, 1.0], ["poco", 700.0, 0.0, 1.0], ["estatua_fogo", 1180.0, 0.0, 1.0],
			["torre", 2240.0, -40.0, 1.0], ["estatua_agua", 2520.0, 0.0, 1.0], ["templo", 2930.0, -30.0, 1.0],
			["estatua_vento", 3300.0, 0.0, 1.0]],
	},
	"ferro_velho": {
		"name": "Ferro-velho", "element": "Metal", "color": Color("b0b4c8"),
		"sky": Color("b2afba"), "ambient": Color("8a8fb8"), "sun": Color("ffe2c0"), "floor": Color(0.85, 0.85, 0.9),
		"floor_shaded": true, "deep_gap": [110.0, 180.0],
		"barrel_tint": Color(1.0, 0.55, 0.45),
		"sections": ["Rua do cais", "Armazém", "Pátio do porto"],
		"back": [["tire2", 0.9, 1.1], ["tire3", 0.8, 1.0], ["tire4", 0.7, 0.9], ["barrel1", 0.8, 1.0],
			["barrel2", 0.8, 1.0], ["barrel3", 0.8, 1.0], ["barrel6", 0.9, 1.1], ["garbage_bag1", 0.8, 1.0],
			["garbage_bag2", 0.8, 1.0], ["garbage_bag4", 1.0, 1.2], ["bin1", 0.8, 1.0], ["bin3", 0.8, 1.0],
			["box3", 0.8, 1.0], ["box4", 0.8, 1.0], ["shield1", 0.8, 1.0], ["shield3", 0.9, 1.1]],
		"deep": [["car1", 0.8, 1.0], ["car2", 0.8, 1.0], ["car3", 0.8, 1.0], ["car4", 0.7, 0.8],
			["truck", 0.6, 0.7], ["tire3", 1.0, 1.2], ["shield2", 1.0, 1.2], ["shield4", 1.0, 1.2],
			["bin2", 1.0, 1.2], ["bin4", 1.0, 1.2]],
		"front": ["bottle1", "bottle3", "trash1", "trash3", "trash5", "trash7", "stick2", "stick5",
			"garbage_bag6", "garbage_bag8", "box1"],
	},
	"terra": {
		"name": "Cânion de Terra", "element": "Terra", "color": Color("e08a2a"),
		"sky": Color("5a6ea0"), "ambient": Color("9a8a8a"), "sun": Color("ffd8b0"), "floor": Color(0.9, 0.88, 0.86),
		"barrel_tint": Color(1.0, 1.0, 1.0),
		"sections": ["Trilha do cânion", "Mina de âmbar", "Círculo de pedras"],
		"back": [["pedra1", 0.8, 1.0], ["pedra2", 0.8, 1.0], ["pedra3", 0.8, 1.0], ["pedra4", 0.8, 1.0],
			["pilha_pedras", 0.8, 1.0], ["ambar1", 0.8, 1.0], ["ambar2", 0.8, 1.0], ["estalagmite1", 0.9, 1.1],
			["estalagmite2", 0.9, 1.1], ["carrinho_mina", 0.9, 1.0], ["escora", 0.9, 1.0]],
		"deep": [["chamine1", 0.9, 1.1], ["chamine2", 0.9, 1.1], ["menir", 0.9, 1.1], ["rochedo", 0.8, 1.0],
			["ambar_grande", 0.9, 1.1], ["pedra4", 1.2, 1.4]],
		"front": ["pedrinhas1", "pedrinhas2", "ambar_peq", "raiz", "pedra3"],
	},
	"deserto": {
		"name": "Deserto Escaldante", "element": "Areia", "color": Color("f0c060"),
		"sky": Color("3a7ccf"), "ambient": Color("b8a890"), "sun": Color("fff0c8"), "floor": Color(0.95, 0.93, 0.9),
		"barrel_tint": Color(1.0, 0.85, 0.8),
		"sections": ["Mar de dunas", "Ruínas do oásis", "Templo soterrado"],
		"back": [["cacto1", 0.8, 1.0], ["cacto2", 0.8, 1.0], ["cacto_bola", 0.8, 1.0], ["arenito1", 0.8, 1.0],
			["arenito2", 0.8, 1.0], ["arenito3", 0.8, 1.0], ["cranio", 0.8, 1.0], ["ossos", 0.9, 1.0],
			["arbusto_seco", 0.8, 1.0], ["jarro", 0.9, 1.0], ["coluna_quebrada", 0.9, 1.1]],
		"deep": [["rochedo", 0.8, 1.0], ["palmeira", 0.9, 1.1], ["arco_ruina", 0.9, 1.0], ["cacto_grande", 0.9, 1.1],
			["coluna", 1.0, 1.2], ["coluna_quebrada", 1.4, 1.6]],
		"front": ["pedrinhas", "capim_seco", "ossinho", "cacto_peq"],
	},
	"natureza": {
		"name": "Floresta Antiga", "element": "Natureza", "color": Color("79b84a"),
		"sky": Color("3d7fd0"), "ambient": Color("8aa0a8"), "sun": Color("fff2d0"), "floor": Color(0.88, 0.9, 0.88),
		"barrel_tint": Color(1.0, 0.8, 0.75),
		"sections": ["Trilha da mata", "Bosque antigo", "Clareira do santuário"],
		"back": [["moita1", 0.8, 1.0], ["moita2", 0.8, 1.0], ["moita3", 0.8, 1.0], ["moita_flor1", 0.8, 1.0],
			["moita_flor2", 0.8, 1.0], ["pedra_musgo1", 0.8, 1.0], ["pedra_musgo2", 0.8, 1.0], ["cogumelo1", 0.9, 1.1],
			["cogumelo2", 0.9, 1.1], ["toco", 0.9, 1.0], ["tronco_caido", 0.9, 1.0], ["samambaia", 0.9, 1.1]],
		"deep": [["arvore1", 0.9, 1.1], ["arvore2", 0.9, 1.1], ["arvore3", 0.9, 1.1], ["rochedo_musgo", 0.8, 1.0],
			["moita_grande", 1.0, 1.2]],
		"front": ["grama1", "grama2", "grama3", "pedrinhas", "cogumelo_peq"],
	},
	"vulcao": {
		"name": "Vulcão em Fúria", "element": "Fogo", "color": Color("ff5a1e"),
		"sky": Color("120a12"), "ambient": Color("a07070"), "sun": Color("ff9a60"), "floor": Color(1.0, 0.95, 0.92),
		"barrel_tint": Color(1.0, 1.0, 1.0),
		"sections": ["Encosta de cinzas", "Rio de lava", "Cratera do vulcão"],
		"back": [["pedra_lava1", 0.8, 1.0], ["pedra_lava2", 0.8, 1.0], ["pedra_lava3", 0.8, 1.0],
			["obsidiana1", 0.8, 1.0], ["obsidiana2", 0.8, 1.0], ["cristal_magma", 0.8, 1.0],
			["arvore_queimada", 0.8, 1.0], ["fumarola", 0.8, 1.0], ["cranio", 0.8, 1.0]],
		"deep": [["colunas_basalto", 0.9, 1.1], ["espinho_obsidiana", 0.9, 1.1], ["arvore_morta_grande", 0.9, 1.0],
			["fumarola_grande", 0.9, 1.0], ["rochedo_lava", 0.8, 1.0]],
		"front": ["pedrinhas", "obsidiana_peq", "brasas", "cinzas"],
	},
}

## Cenário da próxima fase (escolhido na tela de seleção; no online vem do host).
static var biome := "ruinas"


static func data(id := "") -> Dictionary:
	return BIOMES.get(id if id != "" else biome, BIOMES[ORDER[0]])


## Nome da seção da fase no cenário atual (o HUD mostra ao entrar nela). No cenário
## padrão vale o nome que a fase dá à seção; nos outros biomas, o nome do bioma.
static func section_title(index: int) -> String:
	if _phase_art():
		var sections: Array = Fases.sections()
		return sections[clampi(index, 0, sections.size() - 1)]["title"]
	var titles: Array = data()["sections"]
	return titles[clampi(index, 0, titles.size() - 1)]


## A fase manda na arte só no cenário padrão (o templo).
static func _phase_art() -> bool:
	return biome == ORDER[0]


## Todos os valores do cenário da fase em jogo: os do bioma e, no cenário padrão, o que a
## fase trocou ("scenery" em scripts/fases.gd).
static func config() -> Dictionary:
	var b := data()
	var cfg := {
		"dir": DIR + biome + "/", "bg": "bg_%d.png", "floor": "chao.png", "floor_tint": b["floor"],
		"floor_shaded": b.get("floor_shaded", false), "sky": b["sky"], "ambient": b["ambient"],
		"ambient_energy": b.get("ambient_energy", 0.8), "sun": b["sun"], "sun_energy": b.get("sun_energy", 0.9), "seed": 2026,
		"back_row": b["back"], "deep_row": b["deep"], "front_row": b["front"], "deep_gap": b.get("deep_gap", [70.0, 140.0]),
		"floor_px": b.get("floor_px", false), "floor_back": b.get("floor_back", ""), "curb": b.get("curb", ""),
		"landmarks": b.get("landmarks", []),
		# Visual moderno (SceneryFx): luzes por objeto, poeira, raios de sol, névoa e objetos
		# que recebem a luz das tochas.
		"lights": b.get("lights", {}), "motes": b.get("motes", []), "rays": b.get("rays", []),
		"props_shaded": b.get("props_shaded", false), "fog": b.get("fog", []),
		# Horizonte e parallax: o chão acaba em "floor_end" (beira do penhasco, com a borda
		# "rim") e atrás dele ficam as camadas de "layers", cada uma numa distância (quanto
		# mais longe, mais devagar ela corre na tela).
		"floor_end": b.get("floor_end", FLOOR_DEEP), "rim": b.get("rim", ""), "layers": b.get("layers", []),
		"birds": b.get("birds", []),
		"deep_z": b.get("deep_z", [FLOOR_BACK - 120.0, FLOOR_BACK - 210.0]),
		"landmark_z": b.get("landmark_z", FLOOR_BACK - 165.0),
	}
	if _phase_art():
		cfg.merge(Fases.scenery(), true)
	return cfg


## Um valor do cenário da fase atual.
static func setting(key: String) -> Variant:
	return config()[key]


## Arte do barril e da caixa quebráveis com a cara do cenário.
static func breakable_art(kind: String) -> Texture2D:
	return _texture("caixa.png" if kind == "caixa" else "barril.png")


static var _textures := {}
## Cenário da fase em jogo (calculado no build).
static var _cfg := {}
## Luzes, halos e partículas do cenário em jogo.
static var _fx: SceneryFx


static func build(view: Node3D) -> void:
	_textures.clear()
	_shadow_material = null
	_cfg = config()
	var root := Node3D.new()
	root.name = "Scenery"
	view.add_child(root)
	_fx = SceneryFx.new()
	_fx.name = "Fx"
	root.add_child(_fx)
	var left := -MARGIN
	var right := Stage.STAGE_LENGTH + MARGIN
	_floor(root, left, right)
	var rays: Array = _cfg["rays"]
	if not rays.is_empty():
		_fx.add_rays(left, right, FLOOR_BACK - 150.0, Color(rays[0]), float(rays[1]))
	for m: Array in _cfg["motes"]:
		_fx.add_motes(left, right, FLOOR_BACK - 200.0, FLOOR_FRONT + 40.0, Color(m[0]), int(m[1]), float(m[2]), float(m[3]))
	_background(root, left, right)
	var rng := RandomNumberGenerator.new()
	rng.seed = _cfg["seed"]
	_row(root, rng, _cfg["back_row"], left, right, 34.0, 70.0, FLOOR_BACK - 26.0, FLOOR_BACK - 70.0)
	var deep_gap: Array = _cfg["deep_gap"]
	var deep_z: Array = _cfg["deep_z"]
	_row(root, rng, _cfg["deep_row"], left, right, deep_gap[0], deep_gap[1], float(deep_z[0]), float(deep_z[1]),
		_cfg["landmarks"])
	_landmarks(root)
	_front(root, rng, left, right)


# --- Partes -----------------------------------------------------------------------

## Terra do fundo até a frente da câmera, num plano só.
static func _floor(root: Node3D, left: float, right: float) -> void:
	var near := FLOOR_FRONT + 300.0
	var far: float = _cfg["floor_end"]
	if _cfg["floor_back"] == "":
		_floor_strip(root, _cfg["floor"], left, right, far, near, 0.0)
		return
	# Rua na área de luta; atrás dela o outro chão, com o meio-fio na emenda.
	var seam := FLOOR_BACK - 14.0
	_floor_strip(root, _cfg["floor"], left, right, seam, near, 0.0)
	_floor_strip(root, _cfg["floor_back"], left, right, far, seam, 0.0)
	if _cfg["rim"] != "":
		var rim := _texture(_cfg["rim"])
		_floor_strip(root, _cfg["rim"], left, right, far, far + rim.get_height(), 0.2, true)
	if _cfg["curb"] != "":
		var curb := _texture(_cfg["curb"])
		_floor_strip(root, _cfg["curb"], left, right, seam - curb.get_height() / 2.0, seam + curb.get_height() / 2.0, 0.2,
			true)


## Uma faixa de chão de z_far a z_near, com a textura repetida.
static func _floor_strip(root: Node3D, file: String, left: float, right: float, z_far: float, z_near: float,
		lift: float, one_row := false) -> void:
	# Chão que recebe luz das tochas: em pedaços, para cada pedaço ter poucas luzes
	# (o renderizador Compatibility limita as luzes por objeto). Cada pedaço tem a
	# largura da textura, então a emenda não aparece.
	if _cfg["floor_shaded"] and _cfg["floor_px"] and not _cfg["lights"].is_empty():
		var step: float = _texture(file).get_width()
		var x := left
		while x < right:
			_floor_piece(root, file, x, minf(x + step, right), z_far, z_near, lift, one_row)
			x += step
		return
	_floor_piece(root, file, left, right, z_far, z_near, lift, one_row)


static func _floor_piece(root: Node3D, file: String, left: float, right: float, z_far: float, z_near: float,
		lift: float, one_row := false) -> void:
	var width := right - left
	var depth := z_near - z_far
	var texture := _texture(file)
	var plane := PlaneMesh.new()
	plane.size = Vector2(width, depth)
	var mesh := MeshInstance3D.new()
	mesh.mesh = plane
	mesh.position = Vector3(left + width / 2.0, lift, z_far + depth / 2.0)
	var material := StandardMaterial3D.new()
	material.albedo_texture = texture
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	material.albedo_color = _cfg["floor_tint"]
	if not _cfg["floor_shaded"]:
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	if _cfg["floor_px"]:
		var rows := 1.0 if one_row else depth / texture.get_height()
		material.uv1_scale = Vector3(width / texture.get_width(), rows, 1.0)
	else:
		material.uv1_scale = Vector3(width / (FLOOR_TILE * 4.0), depth / (FLOOR_TILE * 4.0), 1.0)
	mesh.material_override = material
	root.add_child(mesh)


## As 4 camadas do bioma, repetidas na largura (as bordas das imagens emendam).
static func _background(root: Node3D, left: float, right: float) -> void:
	if not _cfg["layers"].is_empty():
		_parallax(root, left, right)
		return
	for i in BACKGROUND.size():
		var layer: Dictionary = BACKGROUND[i]
		var texture := _texture(_cfg["bg"] % (i + 1))
		var height: float = layer["height"]
		var tile_width := height * texture.get_width() / texture.get_height()
		# Painel mais longe aparece mais largo na tela: sobra dos dois lados.
		var extra: float = -float(layer["z"]) * 1.2
		var width := right - left + extra * 2.0
		var quad := QuadMesh.new()
		quad.size = Vector2(width, height)
		var mesh := MeshInstance3D.new()
		mesh.mesh = quad
		mesh.position = Vector3((left + right) / 2.0, float(layer["bottom"]) + height / 2.0, layer["z"])
		var material := StandardMaterial3D.new()
		material.albedo_texture = texture
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
		material.texture_repeat = true
		material.uv1_scale = Vector3(width / tile_width, 1.0, 1.0)
		mesh.material_override = material
		root.add_child(mesh)


## Faixa da tela entre o alto da imagem e a beira do chão, vista numa distância z:
## devolve [y do alto, y de baixo] do painel nessa distância. Todas as camadas mapeiam a
## imagem nessa mesma faixa da tela, então o horizonte pintado na mesma linha de todas
## as imagens bate, e só a velocidade de cada uma muda (o parallax).
## As imagens são desenhadas com LAYER_MARGIN de sobra em cima e embaixo.
const LAYER_MARGIN := [0.04, 0.08]
static func layer_band(z: float) -> Array:
	var cam_y := View3D.CAMERA_HEIGHT
	var cam_z := View3D.CAMERA_DISTANCE
	var top_angle := deg_to_rad(View3D.CAMERA_PITCH - View3D.CAMERA_FOV / 2.0)
	var y_top := cam_y - tan(top_angle) * (cam_z - z)
	var y_edge := cam_y - cam_y * (cam_z - z) / (cam_z - float(_cfg["floor_end"]))
	var span := y_top - y_edge
	var m: Array = LAYER_MARGIN
	# Visível de y_edge a y_top: a imagem sobra m[0] em cima e m[1] embaixo.
	var full := span / (1.0 - float(m[0]) - float(m[1]))
	var bottom := y_edge - full * float(m[1])
	return [bottom + full, bottom]


## Camadas de parallax: [arquivo, z, velocidade do vento (uv/s), balanço vertical (px da tela)].
static func _parallax(root: Node3D, left: float, right: float) -> void:
	for layer: Array in _cfg["layers"]:
		var texture := _texture(layer[0])
		var z := float(layer[1])
		var band := layer_band(z)
		var height: float = band[0] - band[1]
		var tile_width := height * texture.get_width() / texture.get_height()
		var extra: float = (View3D.CAMERA_DISTANCE - z) * 1.4
		var width := right - left + extra * 2.0
		var quad := QuadMesh.new()
		quad.size = Vector2(width, height)
		var mesh := MeshInstance3D.new()
		mesh.mesh = quad
		mesh.position = Vector3((left + right) / 2.0, float(band[1]) + height / 2.0, z)
		var material := StandardMaterial3D.new()
		material.albedo_texture = texture
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
		material.texture_repeat = true
		material.uv1_scale = Vector3(width / tile_width, 1.0, 1.0)
		material.disable_fog = true
		mesh.material_override = material
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mesh)
		if float(layer[2]) != 0.0:
			_fx.add_drift(material, float(layer[2]))
		if layer.size() > 3 and float(layer[3]) != 0.0:
			# 1 px da tela nessa distância = height / altura da imagem
			_fx.add_bob(mesh, float(layer[3]) * height / texture.get_height())
	var birds: Array = _cfg["birds"]
	if not birds.is_empty():
		var z := float(birds[1])
		var band := layer_band(z)
		var px: float = (band[0] - band[1]) / _texture(_cfg["layers"][0][0]).get_height()
		_fx.add_birds(_texture(birds[0]), z, float(band[0]) - (band[0] - band[1]) * 0.25, px, int(birds[2]))


## Fileira de objetos em pé, com espaçamento e profundidade sorteados. O espaço dos
## marcos fica livre. Na fileira funda os prédios não são espelhados (porta e placa
## ficam do lado certo) e o mesmo objeto não sai duas vezes seguidas.
static func _row(root: Node3D, rng: RandomNumberGenerator, pieces: Array, left: float, right: float,
		gap_min: float, gap_max: float, z_near: float, z_far: float, keep_clear := []) -> void:
	var x := left + rng.randf_range(0.0, gap_max)
	var last := ""
	while x < right:
		var piece: Array = pieces[rng.randi() % pieces.size()]
		if piece[0] == last and pieces.size() > 1:
			piece = pieces[(pieces.find(piece) + 1) % pieces.size()]
		var width: float = _texture("props/%s.png" % piece[0]).get_width()
		var blocked := false
		for mark: Array in keep_clear:
			var half: float = _texture("props/%s.png" % mark[0]).get_width() * float(mark[3]) / 2.0 + width / 2.0
			if absf(x - float(mark[1])) < half:
				blocked = true
		if not blocked:
			var flip := rng.randf() < 0.5 and keep_clear.is_empty()
			_prop(root, piece[0], Vector3(x, 0.0, rng.randf_range(z_far, z_near)), rng.randf_range(piece[1], piece[2]),
				flip)
			last = piece[0]
		x += rng.randf_range(gap_min, gap_max) + (width * 0.6 if not keep_clear.is_empty() else 0.0)


## Objetos grandes em pontos fixos da fase, na altura da fileira funda.
static func _landmarks(root: Node3D) -> void:
	for mark: Array in _cfg["landmarks"]:
		_prop(root, mark[0], Vector3(float(mark[1]), 0.0, float(_cfg["landmark_z"]) + float(mark[2])), float(mark[3]), false)


## Detalhes pequenos perto da câmera, espaçados para não esconder a luta.
static func _front(root: Node3D, rng: RandomNumberGenerator, left: float, right: float) -> void:
	var front: Array = _cfg["front_row"]
	var x := left + 90.0
	while x < right:
		_prop(root, front[rng.randi() % front.size()], Vector3(x, 0.0, FLOOR_FRONT + rng.randf_range(30.0, 60.0)),
			rng.randf_range(0.6, 0.8), rng.randf() < 0.5)
		x += rng.randf_range(160.0, 260.0)


static func _prop(root: Node3D, name: String, feet: Vector3, scale: float, flip: bool) -> void:
	var sprite := Sprite3D.new()
	sprite.texture = _texture("props/%s.png" % name)
	sprite.pixel_size = scale
	sprite.flip_h = flip
	sprite.shaded = _cfg.get("props_shaded", false)
	var lights: Dictionary = _cfg.get("lights", {})
	if lights.has(name) and _fx != null:
		# [cor, energia, alcance, altura da fonte em px da arte, tamanho do halo, tipo]
		var l: Array = lights[name]
		_fx.add_source(feet + Vector3(0.0, float(l[3]) * scale, 0.0), Color(l[0]), float(l[1]), float(l[2]),
			l[5] if l.size() > 5 else "fogo", float(l[4]) * scale)
	sprite.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
	sprite.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	sprite.position = feet + Vector3(0.0, sprite.texture.get_height() * scale / 2.0 - 1.0, 0.0)
	root.add_child(sprite)
	if sprite.shaded:
		_contact_shadow(root, feet, sprite.texture.get_width() * scale)


static var _shadow_material: StandardMaterial3D
## Sombra de contato macia no chão embaixo do objeto (o objeto "assenta" no chão).
static func _contact_shadow(root: Node3D, feet: Vector3, width: float) -> void:
	if _shadow_material == null:
		var g := Gradient.new()
		g.set_color(0, Color(0.05, 0.03, 0.1, 0.45))
		g.set_color(1, Color(0.05, 0.03, 0.1, 0.0))
		var tex := GradientTexture2D.new()
		tex.gradient = g
		tex.fill = GradientTexture2D.FILL_RADIAL
		tex.fill_from = Vector2(0.5, 0.5)
		tex.fill_to = Vector2(0.5, 0.0)
		_shadow_material = StandardMaterial3D.new()
		_shadow_material.albedo_texture = tex
		_shadow_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_shadow_material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var quad := PlaneMesh.new()
	quad.size = Vector2(width * 1.1, maxf(10.0, width * 0.35))
	var mesh := MeshInstance3D.new()
	mesh.mesh = quad
	mesh.material_override = _shadow_material
	mesh.position = feet + Vector3(width * 0.08, 0.3, 2.0)
	mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(mesh)


static func _texture(file: String) -> Texture2D:
	var path: String = (_cfg["dir"] if not _cfg.is_empty() else DIR + biome + "/") + file
	if not _textures.has(path):
		_textures[path] = load(path)
	return _textures[path]
