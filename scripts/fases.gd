class_name Fases
## As fases do jogo. Cada fase é uma linha de dados: nome, músicas, seções (ondas,
## travas, emboscadas e objetos, no mesmo formato de Stage.SECTIONS) e o cenário.
##
## A fase 1 (Templo dos Elementos) continua em Stage.SECTIONS. A fase 2 (Cemitério de
## Ferro) fica aqui.
##
## TROCAR O CENÁRIO DE UMA FASE: a chave "scenery" diz de onde vem a arte do 3D
## quando o cenário escolhido na seleção é o padrão (o templo). Nos outros biomas
## (Shift/I na seleção) vale a arte do bioma em todas as fases.
## A fase 1 usa as ruínas (o próprio bioma "ruinas") e a fase 2 as catacumbas
## (assets/scenery/biomas/catacumbas/, de tools/gerar_templo.py). Para usar outra arte:
##   1. Copie as imagens para uma pasta, por exemplo assets/scenery/fase3/:
##      as camadas do horizonte (as de "layers" em StageScenery, ruinas), o chão
##      (ladrilho que repete) e os objetos soltos em props/.
##   2. Troque "dir", "floor" e as listas de objetos ("back_row", "deep_row",
##      "front_row", "landmarks") abaixo. "layers" troca as camadas de parallax.
##   3. Ajuste "sky" (cor do céu atrás de tudo), "ambient" e "sun" (luzes) para
##      combinar com a arte nova.
## Qualquer chave que faltar usa as ruínas (StageScenery.config()).

## Fase que está sendo jogada (1 = Templo dos Elementos). A seleção e o "Próxima fase"
## da vitória mudam este número antes de abrir a cena da fase.
static var current := 1
## Pontos e vidas que passam de uma fase para a outra (vazio = começo novo).
static var carry := {}

const FASE_2_SECTIONS := [
	{
		"title": "Entrada das catacumbas", "start": 0.0,
		"locks": [
			# A Sombra aparece sozinha logo depois do aquecimento.
			{"x": 288.0, "waves": [["capanga", "brigao", "capanga"], ["sombra"]]},
			{"x": 800.0, "overlap": 1, "waves": [["sombra", "capanga", "faca"], ["escudeiro", "fundeiro", "brigao"]]},
		],
		"ambushes": [
			{"x": 560.0, "enemies": ["faca", "capanga"]},
		],
		"props": [
			{"kind": "lixeira", "x": 470.0, "y": 140.0, "item": "maca"},
			{"kind": "barril", "x": 660.0, "y": 186.0, "item": ""},
			{"kind": "caixa", "x": 1000.0, "y": 150.0, "item": "frango"},
			{"kind": "lixeira", "x": 1090.0, "y": 190.0, "item": "moedas"},
		],
	},
	{
		"title": "Galeria dos ossos", "start": 1152.0,
		"locks": [
			# A Curandeira entra atrás de um Brutamontes: a lição é derrubar ela primeiro.
			{"x": 1344.0, "overlap": 1, "waves": [["brutamontes", "curandeira"], ["capanga", "brigao", "faca"]]},
			{"x": 1700.0, "overlap": 1, "waves": [["piromante", "sombra", "capanga"],
				["curandeira", "escudeiro", "brigao", "capanga"]]},
			{"x": 1980.0, "overlap": 1, "waves": [["guardiao_gelo", "curandeira"], ["sombra", "faca", "brutamontes"]]},
		],
		"ambushes": [
			{"x": 1530.0, "enemies": ["sombra", "fundeiro"]},
		],
		"props": [
			{"kind": "barril", "x": 1450.0, "y": 140.0, "item": ""},
			{"kind": "caixa", "x": 1600.0, "y": 184.0, "item": "maca"},
			{"kind": "caixa", "x": 1880.0, "y": 140.0, "item": "orbe"},
			{"kind": "barril", "x": 2060.0, "y": 176.0, "item": ""},
			{"kind": "lixeira", "x": 2250.0, "y": 150.0, "item": "frango"},
		],
	},
	{
		"title": "Cripta do rei", "start": 2304.0,
		"locks": [
			{"x": 2400.0, "overlap": 1, "waves": [["sombra", "sombra", "brigao"],
				["curandeira", "brutamontes", "piromante"]]},
			{"x": 2688.0, "waves": [["corrosao"]], "boss": true},
		],
		"ambushes": [],
		"props": [
			{"kind": "barril", "x": 2520.0, "y": 140.0, "item": ""},
			{"kind": "caixa", "x": 2620.0, "y": 186.0, "item": "frango"},
			{"kind": "lixeira", "x": 2660.0, "y": 140.0, "item": "orbe"},
		],
	},
]

## Uma entrada por fase. "music" e "boss_music" são nomes em assets/audio/music.
const LIST := [
	{"name": "Templo dos Elementos", "music": "fase", "boss_music": "chefe", "sections": "stage",
		"scenery": {}},
	{"name": "Cemitério de Ferro", "music": "fase", "boss_music": "chefe", "sections": FASE_2_SECTIONS,
		# O cemitério dos cavaleiros de ferro, na entrada das catacumbas, ao anoitecer:
		# o mesmo horizonte em camadas da fase 1 com o sol se pondo (tools/gerar_templo.py).
		"scenery": {
			"dir": "res://assets/scenery/biomas/catacumbas/",
			"floor": "chao.png",
			"floor_back": "chao_fundo.png",
			"curb": "borda.png",
			"floor_tint": Color(1.0, 1.0, 1.0),
			"sky": Color("141432"),
			# Escuro azulado: quem ilumina são as tochas, as velas e os cristais.
			"ambient": Color("8a8ac8"),
			"ambient_energy": 0.82,
			"sun": Color("8090ff"),
			"sun_energy": 0.12,
			"seed": 4242,
			"motes": [["8aa8ff", 300, 2.0, 2.0], ["ff9a48", 140, 7.0, 1.4]],
			"rays": [],
			"fog": ["2a2040", 0.5, 600.0, 1300.0],
			"birds": ["passaros.png", -1100.0, 4],
			"lights": {"tocha": ["ffa040", 1.8, 110.0, 42.0, 44.0, "fogo"], "velas": ["ffc060", 0.8, 50.0, 10.0, 30.0, "fogo"],
				"velas2": ["ffc060", 0.7, 45.0, 9.0, 26.0, "fogo"], "cristais_cristal": ["d0a8ff", 0.8, 55.0, 14.0, 28.0, "cristal"],
				"cristais_gelo": ["a8f0ff", 0.8, 55.0, 12.0, 24.0, "cristal"], "cristais_fogo": ["ff8a5e", 0.8, 55.0, 11.0, 22.0, "cristal"],
				"armadura_gigante": ["ff5020", 0.5, 35.0, 86.0, 14.0, "cristal"], "porta_selada": ["c0a0ff", 0.9, 120.0, 60.0, 0.0, "cristal"],
				"estatua_metal": ["d0d8ff", 0.5, 45.0, 87.0, 22.0, "cristal"], "estatua_terra": ["ffc070", 0.5, 45.0, 87.0, 22.0, "cristal"]},
			"back_row": [["sarcofago", 1.0, 1.0], ["sarcofago2", 1.0, 1.0], ["velas", 1.0, 1.0], ["velas2", 1.0, 1.0],
				["cranios", 1.0, 1.0], ["tocha", 1.0, 1.0], ["urna", 1.0, 1.0], ["coluna1", 1.0, 1.0], ["coluna2", 1.0, 1.0],
				["entulho", 1.0, 1.0], ["armaduras", 1.0, 1.0], ["tocha", 1.0, 1.0], ["tocha", 1.0, 1.0], ["velas", 1.0, 1.0], ["elmo", 1.0, 1.0], ["espada1", 1.0, 1.0],
				["espada2", 1.0, 1.0], ["escudo", 1.0, 1.0], ["escudo_redondo", 1.0, 1.0], ["cristais_cristal", 1.0, 1.0],
				["cristais_gelo", 1.0, 1.0], ["cristais_fogo", 1.0, 1.0]],
			# Beira do penhasco: muro baixo com nichos de crânios, lápides e espadas fincadas.
			"deep_row": [["muro", 1.0, 1.0], ["lapide1", 1.0, 1.0], ["muro2", 1.0, 1.0], ["lapide2", 1.0, 1.0],
				["espada1", 1.0, 1.0], ["muro", 1.0, 1.0], ["coluna2", 1.0, 1.0], ["lapide1", 1.0, 1.0]],
			"front_row": ["ossos", "pedrinhas", "elmo_peq", "cranio"],
			"deep_gap": [6.0, 36.0],
			"landmarks": [["arco", 150.0, -10.0, 1.0], ["estatua_metal", 560.0, 0.0, 1.0], ["armadura_gigante", 1150.0, 0.0, 1.0],
				["estatua_terra", 1700.0, 0.0, 1.0], ["armadura_gigante", 2240.0, 0.0, 1.0],
				["estatua_metal", 2700.0, 0.0, 1.0], ["porta_selada", 2930.0, -20.0, 1.0], ["estatua_terra", 3160.0, 0.0, 1.0]],
		}},
]


static var _args_read := false


## "-- --fase=2" na linha de comando abre direto na fase 2 (testes e vídeos).
static func read_args() -> void:
	if _args_read:
		return
	_args_read = true
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--fase="):
			current = clampi(int(arg.trim_prefix("--fase=")), 1, LIST.size())


## Troca a fase escolhida no título (setas para os lados).
static func cycle(step: int) -> void:
	current = posmod(current - 1 + step, LIST.size()) + 1


static func count() -> int:
	return LIST.size()


static func info(n := 0) -> Dictionary:
	return LIST[clampi((n if n > 0 else current) - 1, 0, LIST.size() - 1)]


static func display_name(n := 0) -> String:
	return info(n)["name"]


## Seções (ondas, travas, objetos) da fase atual.
static func sections() -> Array:
	var s: Variant = info()["sections"]
	return Stage.SECTIONS if s is String else s


static func scenery() -> Dictionary:
	return info()["scenery"]


static func has_next() -> bool:
	return current < LIST.size()


## Vai para a próxima fase guardando pontos e vidas.
static func advance(score: int, lives: int) -> void:
	carry = {"score": score, "lives": lives}
	current = mini(current + 1, LIST.size())


## Começo novo (título, seleção, jogar de novo): sem pontos nem vidas guardados.
static func reset_carry() -> void:
	carry = {}
