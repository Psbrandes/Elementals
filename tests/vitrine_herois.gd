extends SceneTree
## Fotos dos 7 heróis no jogo (arte de tools/gerar_herois.py): o herói escolhido joga e os
## outros 6 ficam em fila como bonecos parados, na câmera e na luz do jogo.
##   godot --path . --script res://tests/vitrine_herois.gd -- /tmp/fotos [herói] [x da câmera]

const MAIN := preload("res://scenes/main.tscn")


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var out := args[0] if args.size() > 0 else "/tmp/fotos"
	var hero: String = args[1] if args.size() > 1 else "fire_knight"
	var cam := float(args[2]) if args.size() > 2 else 150.0
	DirAccess.make_dir_recursive_absolute(out)
	Characters.selected = hero
	var main := MAIN.instantiate()
	var stage: Stage = main.get_node("Stage")
	stage.auto_spawn = false
	root.add_child(main)
	main.get_node("HUD").visible = false
	var p := stage.player
	p.input.scripted = true
	stage.cam_left = cam
	p.position = Vector2(cam + 40.0, 178.0)
	p.facing = 1
	for e in stage.enemies():
		e.queue_free()
	var i := 0
	for c: Dictionary in Characters.LIST:
		if c["id"] == hero:
			continue
		var d: EnemyData = Stage.ENEMIES["capanga"].duplicate()
		d.sprite_id = c["id"]
		d.sprite_scale = 1.0
		d.sprite_tint = Color.WHITE
		d.attack_cooldown_min = 100000
		d.attack_cooldown_max = 100000
		d.walk_speed = Vector2.ZERO
		var e := stage.spawn_enemy(d, Vector2(cam + 90.0 + i * 46.0, 150.0 + (i % 2) * 26.0))
		e.facing = -1
		i += 1
	for f in 50:
		await process_frame
	root.get_texture().get_image().save_png("%s/elenco_%s.png" % [out, hero])
	print("foto ", hero)
	quit()
