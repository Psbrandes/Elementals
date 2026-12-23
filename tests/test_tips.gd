extends SceneTree
## Testes do treino rápido (scripts/ui/tips.gd): cada dica aparece uma vez, fica
## salva como vista, some com a opção desligada e volta ao religar.
##   godot --headless --path . --script res://tests/test_tips.gd

const MAIN := preload("res://scenes/main.tscn")
var _fails := 0
var _checks := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, label: String) -> void:
	_checks += 1
	if not ok:
		_fails += 1
	print(("  ok      " if ok else "  FALHOU  ") + label)


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _run() -> void:
	var settings: Node = root.get_node("Settings")
	var saved_on: bool = settings.tips_enabled
	var saved_seen: PackedStringArray = settings.tips_seen
	settings.set_tips(true)
	var main := MAIN.instantiate()
	root.add_child(main)
	var stage: Stage = main.get_node("Stage")
	var hud = main.find_children("*", "Control", true, false).filter(func(n: Node) -> bool: return n.get("_tips") != null)
	_check(not hud.is_empty(), "o HUD cria o treino rápido no jogo solo")
	var tips: Tips = hud[0]._tips
	var p: Player = stage.player
	p.lives = 99
	p.meter = 60
	await _frames(Tips.GAP_FRAMES + 5)
	_check(tips._current == "especial", "medidor na marca mostra a dica do especial (mostrou '%s')" % tips._current)
	_check(settings.tip_seen("especial"), "a dica fica salva como vista")
	await _frames(Tips.SHOW_FRAMES + Tips.GAP_FRAMES + 5)
	p.meter = 0
	await _frames(5)
	p.meter = 60
	await _frames(Tips.GAP_FRAMES + 5)
	_check(tips._current != "especial", "a mesma dica não aparece de novo")
	settings.set_tips(false)
	await _frames(2)
	_check(not tips.active(), "desligar nas opções esconde a dica")
	tips._trigger("agarrao")
	await _frames(Tips.GAP_FRAMES + 5)
	_check(not tips.active(), "desligada, nenhuma dica nova aparece")
	settings.set_tips(true)
	_check(not settings.tip_seen("especial"), "religar faz as dicas voltarem")
	for id: String in Tips.TEXT:
		_check(Tips.wrap_lines(Tips.TEXT[id]).size() <= 2, "a dica '%s' cabe em 2 linhas" % id)
	settings.tips_enabled = saved_on
	settings.tips_seen = saved_seen
	settings.save()
	print("%d verificações, %d falhas" % [_checks, _fails])
	quit(1 if _fails > 0 else 0)
