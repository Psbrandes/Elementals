class_name Tips
extends RefCounted
## Treino rápido: dicas curtas que aparecem na primeira vez que algo acontece na
## partida (o primeiro "!", o medidor na marca, o primeiro agarrão...). Cada dica
## sai uma vez só; as vistas ficam salvas no Settings ("dicas"). Em Opções dá para
## desligar e, ao ligar de novo, todas voltam a aparecer. Não aparece no online.
## O HUD chama update() todo quadro e draw() no _draw().

const SHOW_FRAMES := 270
const FADE_FRAMES := 20
## Espera entre uma dica e a próxima da fila.
const GAP_FRAMES := 45
const TELEGRAPH_DISTANCE := 90.0
const BOX_WIDTH := 230.0
const FONT_SIZE := 7

## id -> texto. A ordem não importa: cada dica tem seu gatilho em _check().
const TEXT := {
	"combo": "J J J: combo de 3 golpes. No 3º, cima + J lança o inimigo e frente + J chuta longe.",
	"esquiva": "Viu o \"!\"? Vem golpe. Shift ou I esquiva; com cima ou baixo você muda de faixa.",
	"especial": "Medidor na marca: L solta o especial. Sem medidor ele custa vida, mas tira você do aperto.",
	"elemento": "A barra mostra o elemento do inimigo. Golpe do elemento fraco tira 1,5x (FRACO!).",
	"agarrao": "Agarrou! J dá joelhada, direção + J arremessa e K salta por cima dele.",
	"bloqueio": "Escudo! Acerte pelas costas, pulando, agarrando ou com um golpe que derruba.",
	"circulo": "Círculo no chão: algo vai cair ali. Saia dele, pular não salva.",
}

## Dicas que só fazem sentido na hora: entram no começo da fila.
const URGENT := ["esquiva", "circulo", "agarrao", "bloqueio"]

var stage: Stage
var _queue: Array[String] = []
var _current := ""
var _frames := 0
var _gap := 0


func _init(on_stage: Stage) -> void:
	stage = on_stage
	stage.enemy_damaged.connect(func(enemy: Enemy) -> void:
		if enemy.data.element != "":
			_trigger("elemento"))
	stage.popup_spawned.connect(func(text: String, _at: Vector2, _lift: float, _color: Color) -> void:
		if text == "BLOQUEIO":
			_trigger("bloqueio"))


func active() -> bool:
	return _current != ""


func update() -> void:
	if not _enabled():
		_current = ""
		_queue.clear()
		return
	_check()
	if _current != "":
		_frames += 1
		if _frames >= SHOW_FRAMES:
			_current = ""
			_gap = GAP_FRAMES
		return
	_gap = maxi(_gap - 1, 0)
	if _gap == 0 and not _queue.is_empty():
		_current = _queue.pop_front()
		_frames = 0
		_settings().mark_tip_seen(_current)


## Caixa no alto à esquerda, abaixo da barra do inimigo: o chão fica livre para a
## luta e o canto direito para o contador de combo.
func draw(canvas: CanvasItem, _view: Vector2, accent: Color) -> void:
	if _current == "":
		return
	var alpha := clampf(minf(_frames, SHOW_FRAMES - _frames) / float(FADE_FRAMES), 0.0, 1.0)
	var lines := wrap_lines(TEXT[_current])
	var rect := Rect2(6.0, 52.0, BOX_WIDTH, 11.0 + 8.0 * lines.size())
	canvas.draw_rect(rect, Color(0.05, 0.05, 0.1, 0.8 * alpha))
	canvas.draw_rect(rect, Color(accent, alpha), false, 1.0)
	UiDraw.text(canvas, "DICA", rect.position + Vector2(4, 8), FONT_SIZE, Color(accent, alpha))
	for i in lines.size():
		UiDraw.text(canvas, lines[i], rect.position + Vector2(4, 16 + 8 * i), FONT_SIZE, Color(1, 1, 1, alpha))


## Quebra o texto em linhas que cabem na caixa.
static func wrap_lines(text: String) -> PackedStringArray:
	var lines := PackedStringArray()
	var line := ""
	for word: String in text.split(" "):
		var attempt := word if line == "" else line + " " + word
		if line != "" and UiDraw.font().get_string_size(attempt, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE).x > BOX_WIDTH - 8.0:
			lines.append(line)
			line = word
		else:
			line = attempt
	if line != "":
		lines.append(line)
	return lines


func _check() -> void:
	var p := stage.player
	if not is_instance_valid(p):
		return
	if stage.wave >= 1 and not stage.enemies().is_empty():
		_trigger("combo")
	if p.meter >= 50:
		_trigger("especial")
	if p.state == Fighter.State.GRAB:
		_trigger("agarrao")
	for e: Enemy in stage.enemies():
		if e.state == Fighter.State.ATTACK and e.current_attack.get("telegraph", false) \
				and e.position.distance_to(p.position) < TELEGRAPH_DISTANCE:
			_trigger("esquiva")
			break
	for n in stage.actors.get_children():
		if n is Lob:
			_trigger("circulo")
			break


func _trigger(id: String) -> void:
	if not _enabled() or id == _current or _queue.has(id) or _settings().tip_seen(id):
		return
	# As dicas de reação (o "!", o círculo...) passam na frente: valem para agora.
	if id in URGENT:
		_queue.push_front(id)
	else:
		_queue.append(id)


func _enabled() -> bool:
	var settings := _settings()
	return settings != null and settings.tips_enabled


func _settings() -> Node:
	var tree := Engine.get_main_loop() as SceneTree
	return tree.root.get_node_or_null(^"Settings") if tree else null
