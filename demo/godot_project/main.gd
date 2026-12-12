extends Node3D
## Kanca demo: a running game window that mirrors the Blender cutscene.
##
## Run with Blender's Kanca panel on "Start Live", then F5 here.  The HUD shows
## the connection state, node/shot counts, traffic and LOD levels.
##
## Headless smoke test:
##   godot --headless --path demo/godot_project -- \
##     --kanca-host 127.0.0.1 --kanca-port 7777 --kanca-quit-after 8
## It prints KANCA_SMOKE ok/fail and exits non-zero on failure.

const LOG_LINES := 5

var runtime: Node
var _environment: Environment
var _host: LineEdit
var _port: SpinBox
var _connect_button: Button
var _lod_check: CheckBox
var _lod_mode: OptionButton
var _lod_tint_check: CheckBox
var _lod_tint: bool = false
var _lod_tint_materials: Array = []
var _review_check: CheckBox
var _status_label: Label
var _detail_label: Label
var _log_label: Label
var _log_buffer: Array = []
var _scene_ready_seen: bool = false
# Shot cuts actually applied while the smoke ran.  A frozen clock (headless
# Blender with no playback) still passes every count-based check, so the cut
# count is what proves the timeline really advanced.
var _smoke_cuts: int = 0
var _quit_after: float = -1.0
var _elapsed: float = 0.0
var _heartbeat: float = 0.0

# Screenshot capture for docs/slides: waits for the live scene, optionally
# switches to the review camera, then saves the viewport as a PNG.
var _screenshot_path: String = ""
var _screenshot_after: float = 10.0
var _screenshot_review: bool = false
var _screenshot_hud: bool = true
var _screenshot_fullscreen: bool = false
var _screenshot_done: bool = false

# Review camera: free orbit for inspecting the synced scene.  While it is on,
# Blender's shot cuts still arrive but do not take over the viewport.
var _review_camera: Camera3D
var _review_enabled: bool = false
var _review_yaw: float = 0.62
var _review_pitch: float = 0.40
var _review_distance: float = 11.0
var _review_target: Vector3 = Vector3(0.0, 1.0, 0.0)


func _ready() -> void:
	_build_environment()
	_build_scene()
	_build_hud()

	runtime = get_node_or_null("/root/KancaRuntime")
	if runtime == null:
		push_error("KancaRuntime autoload is missing; enable the Kanca plugin or add the autoload")
		_status_label.text = "Autoload KancaRuntime missing"
		return

	runtime.stats_updated.connect(_on_stats)
	runtime.log_line.connect(_on_runtime_log)
	runtime.connection_state_changed.connect(_on_state_changed)
	runtime.scene_ready.connect(_on_scene_ready)

	_host.text = runtime.host
	_port.value = runtime.port
	_parse_cli_args()
	if _screenshot_fullscreen:
		# Tiling compositors otherwise decide the window size, which makes
		# captured images arbitrary aspect ratios. Fullscreen guarantees the
		# monitor's 16:9 framebuffer.
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
	_connect_button.pressed.connect(_toggle_connection)
	# Mirror the runtime instead of forcing it on: ``--kanca-lod-off`` must stay
	# off, and only a user toggle should change it.
	_lod_check.set_pressed_no_signal(runtime.is_lod_enabled())
	_lod_check.toggled.connect(_on_lod_toggled)
	_lod_mode.select(int(runtime.lod.force_level) + 1)
	_lod_mode.disabled = not runtime.is_lod_enabled()
	_lod_mode.item_selected.connect(_on_lod_mode_selected)
	_lod_tint_check.toggled.connect(_set_lod_tint)
	_review_check.toggled.connect(_set_review)


func _process(delta: float) -> void:
	# A Blender cut sets its own camera current; in review mode we take it back
	# on the next frame instead of fighting the director every message.
	if _review_enabled and _review_camera != null and not _review_camera.current:
		_review_camera.current = true
	if runtime == null:
		return
	if _lod_tint:
		_apply_lod_tint()
	_elapsed += delta
	_heartbeat += delta
	if runtime.is_ready() and _heartbeat >= 2.0:
		_heartbeat = 0.0
		var s: Dictionary = runtime.stats()
		print("KANCA_HEARTBEAT nodes=%d shots=%d playback=%.2f rtt_ms=%.2f sent=%d recv=%d lod=%d/%d/%d enabled=%s meshes=%d clips=%d drift=%.3f cam=%s vh=%.0f" % [
			int(s["nodes"]), int(s["shots"]), float(s["playback"]),
			float(s["rtt_ms"]), int(s["bytes_sent"]), int(s["bytes_received"]),
			int(s["lod0"]), int(s["lod1"]), int(s["lod2"]), str(s["lod_enabled"]),
			int(s["meshes"]), int(s["clips"]), float(s["clip_drift"]),
			str(s["camera_current"]), float(s["viewport_h"]),
		])
	if _quit_after > 0.0 and _elapsed >= _quit_after:
		_finish_smoke()
	if not _screenshot_done and _screenshot_path != "" and _elapsed >= _screenshot_after:
		_screenshot_done = true
		_capture_screenshot()


func _capture_screenshot() -> void:
	if _screenshot_review:
		_set_review(true)
		_review_yaw = 0.86
		_review_pitch = 0.22
		_review_distance = 9.5
		_apply_review()
	if not _screenshot_hud:
		var hud := get_node_or_null("HUD") as CanvasLayer
		if hud != null:
			hud.visible = false
	# The viewport texture is only readable after the frame has been drawn.
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	DirAccess.make_dir_recursive_absolute(_screenshot_path.get_base_dir())
	var error := image.save_png(_screenshot_path)
	print("KANCA_SCREENSHOT %s %s" % ["ok" if error == OK else "fail", _screenshot_path])
	if _quit_after < 0.0:
		get_tree().quit(0 if error == OK else 2)


func _finish_smoke() -> void:
	var nodes: int = runtime.registry.size() if runtime != null and runtime.registry != null else 0
	var shots: int = runtime.director.shots.size() if runtime != null and runtime.director != null else 0
	var lod1: int = int(runtime.stats().get("lod1", 0)) if runtime != null else 0
	var lod2: int = int(runtime.stats().get("lod2", 0)) if runtime != null else 0
	var clips: int = int(runtime.stats().get("clips", 0)) if runtime != null else 0
	var drift: float = float(runtime.stats().get("clip_drift", 1.0)) if runtime != null else 1.0
	var pending: int = int(runtime.stats().get("pending", 0)) if runtime != null else 0
	# ``cuts >= 2`` is the clock assertion: it can only be reached if TIME_SYNC
	# carried the scene past the second shot boundary.
	var ok := (
		_scene_ready_seen
		and nodes > 0
		and lod1 + lod2 > 0
		and clips > 0
		and drift < 0.12
		and _smoke_cuts >= 2
		and pending == 0
	)
	print("KANCA_SMOKE %s nodes=%d shots=%d lod1=%d lod2=%d clips=%d drift=%.3f cuts=%d held=%d" % [
		"ok" if ok else "fail", nodes, shots, lod1, lod2, clips, drift, _smoke_cuts, pending,
	])
	get_tree().quit(0 if ok else 2)


# ---------------------------------------------------------------------------
# Scene
# ---------------------------------------------------------------------------


func _build_environment() -> void:
	var environment := Environment.new()
	_environment = environment
	var sky := Sky.new()
	var sky_material := ProceduralSkyMaterial.new()
	sky_material.sky_top_color = Color(0.16, 0.22, 0.36)
	sky_material.sky_horizon_color = Color(0.55, 0.58, 0.62)
	sky_material.sky_curve = 0.18
	sky_material.ground_bottom_color = Color(0.24, 0.26, 0.30)
	sky_material.ground_horizon_color = Color(0.42, 0.45, 0.50)
	sky.sky_material = sky_material
	environment.background_mode = Environment.BG_SKY
	environment.sky = sky
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	environment.ambient_light_energy = 0.85
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	environment.tonemap_mode = Environment.TONE_MAPPER_ACES
	environment.tonemap_white = 2.5
	environment.ssao_enabled = true
	environment.ssao_radius = 1.6
	environment.ssao_intensity = 1.4
	environment.glow_enabled = true
	environment.glow_intensity = 0.35
	environment.glow_bloom = 0.06
	environment.glow_hdr_threshold = 0.9
	environment.fog_enabled = true
	environment.fog_light_color = Color(0.36, 0.40, 0.46)
	environment.fog_density = 0.012
	environment.fog_sky_affect = 0.0

	var world := WorldEnvironment.new()
	world.environment = environment
	add_child(world)

	# A dim cool fill from the opposite side of Blender's warm key light keeps
	# the unlit faces readable instead of pure black.  It is presentation only;
	# the scene's own lights all come from Blender over the wire.
	var fill := DirectionalLight3D.new()
	fill.name = "ReviewFill"
	fill.light_color = Color(0.62, 0.72, 0.95)
	fill.light_energy = 0.25
	fill.rotation_degrees = Vector3(-28.0, 205.0, 0.0)
	fill.shadow_enabled = false
	add_child(fill)


## The defaults frame a small night-time stage; the airfield cinematic spans
## hundreds of metres, where that fog hides the jet.
func _use_daylight() -> void:
	_environment.fog_density = 0.0015
	_environment.ambient_light_energy = 1.4
	_environment.tonemap_exposure = 1.25


func _build_scene() -> void:
	# A backdrop floor for the horizon.  It sits *below* the ground the Blender
	# scene sends (a cube whose top face is at y=0); coplanar floors z-fight and
	# flicker.
	var ground := MeshInstance3D.new()
	ground.name = "Ground"
	ground.position = Vector3(0.0, -0.14, 0.0)
	var plane := PlaneMesh.new()
	plane.size = Vector2(400.0, 400.0)
	ground.mesh = plane
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.20, 0.21, 0.24)
	material.roughness = 0.9
	material.metallic = 0.0
	ground.material_override = material
	add_child(ground)

	var fallback := Camera3D.new()
	fallback.name = "ReviewCamera"
	fallback.current = true
	fallback.fov = 60.0
	add_child(fallback)
	_review_camera = fallback
	_apply_review()

	var axes := Node3D.new()
	axes.name = "Origin"
	add_child(axes)


# ---------------------------------------------------------------------------
# HUD
# ---------------------------------------------------------------------------


func _build_hud() -> void:
	var layer := CanvasLayer.new()
	layer.name = "HUD"
	add_child(layer)

	var panel := PanelContainer.new()
	panel.position = Vector2(16, 16)
	panel.custom_minimum_size = Vector2(420, 0)
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.06, 0.07, 0.09, 0.93)
	style.border_color = Color(0.22, 0.25, 0.30, 1.0)
	style.set_border_width_all(1)
	style.set_corner_radius_all(8)
	style.set_content_margin_all(14)
	panel.add_theme_stylebox_override("panel", style)
	panel.theme = _hud_theme()
	layer.add_child(panel)

	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 8)
	panel.add_child(column)

	var title := Label.new()
	title.text = "KANCA  ·  live cutscene sync"
	title.add_theme_font_size_override("font_size", 17)
	column.add_child(title)

	_status_label = Label.new()
	_status_label.text = "disconnected"
	_status_label.add_theme_font_size_override("font_size", 14)
	column.add_child(_status_label)

	_detail_label = Label.new()
	_detail_label.text = "waiting for runtime..."
	_detail_label.add_theme_font_size_override("font_size", 13)
	_detail_label.add_theme_color_override("font_color", Color(0.72, 0.75, 0.82))
	column.add_child(_detail_label)

	var controls := HBoxContainer.new()
	controls.add_theme_constant_override("separation", 6)
	column.add_child(controls)

	var host_label := Label.new()
	host_label.text = "Host"
	controls.add_child(host_label)
	_host = LineEdit.new()
	_host.text = "127.0.0.1"
	_host.custom_minimum_size = Vector2(110, 0)
	controls.add_child(_host)

	_port = SpinBox.new()
	_port.min_value = 1
	_port.max_value = 65535
	_port.value = 7777
	_port.custom_minimum_size = Vector2(86, 0)
	controls.add_child(_port)

	_connect_button = Button.new()
	_connect_button.text = "Connect"
	controls.add_child(_connect_button)

	var lod_row := HBoxContainer.new()
	lod_row.add_theme_constant_override("separation", 8)
	column.add_child(lod_row)

	_lod_check = CheckBox.new()
	_lod_check.text = "Mesh LOD (L)"
	_lod_check.tooltip_text = "Uzaklığa göre LOD0/1/2 geçişini aç/kapat"
	lod_row.add_child(_lod_check)

	_lod_mode = OptionButton.new()
	_lod_mode.tooltip_text = "Seviyeyi sabitle (K ile sırayla değiştir)"
	_lod_mode.add_item("Otomatik", 0)
	_lod_mode.add_item("LOD0 sabit", 1)
	_lod_mode.add_item("LOD1 sabit", 2)
	_lod_mode.add_item("LOD2 sabit", 3)
	lod_row.add_child(_lod_mode)

	_lod_tint_check = CheckBox.new()
	_lod_tint_check.text = "Renkli (V)"
	_lod_tint_check.tooltip_text = "LOD1 sarı, LOD2 kırmızı boyanır"
	lod_row.add_child(_lod_tint_check)

	_review_check = CheckBox.new()
	_review_check.text = "Serbest bakış (C)"
	column.add_child(_review_check)

	var hint := Label.new()
	hint.text = "sol tık: döndür  ·  sağ/Shift+sol: kaydır  ·  tekerlek: yakınlaş  ·  F: sıfırla\nL: LOD aç/kapa  ·  K: seviye modu  ·  V: LOD renkleri"
	hint.add_theme_font_size_override("font_size", 11)
	hint.add_theme_color_override("font_color", Color(0.55, 0.59, 0.67))
	hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	column.add_child(hint)

	column.add_child(HSeparator.new())

	_log_label = Label.new()
	_log_label.text = "—"
	_log_label.add_theme_font_size_override("font_size", 12)
	_log_label.add_theme_color_override("font_color", Color(0.58, 0.62, 0.70))
	_log_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_log_label.custom_minimum_size = Vector2(0, LOG_LINES * 18)
	column.add_child(_log_label)


## The HUD sits on a dark panel, so it must not depend on whether Godot picked
## its light or dark default theme for this machine.
func _hud_theme() -> Theme:
	var hud := Theme.new()
	hud.default_font_size = 13
	var text := Color(0.90, 0.92, 0.96)
	var dim := Color(0.66, 0.70, 0.78)
	for type in ["Label", "Button", "CheckBox", "LineEdit"]:
		hud.set_color("font_color", type, text)
	for type in ["Button", "CheckBox"]:
		hud.set_color("font_hover_color", type, Color(1.0, 1.0, 1.0))
		hud.set_color("font_pressed_color", type, Color(1.0, 1.0, 1.0))
	hud.set_color("font_uneditable_color", "LineEdit", dim)
	return hud


# ---------------------------------------------------------------------------
# Runtime callbacks
# ---------------------------------------------------------------------------


func _on_stats(stats: Dictionary) -> void:
	if _status_label == null:
		return
	var ready := bool(stats.get("ready", false))
	_status_label.text = "%s  ·  %s  ·  gen %d" % [
		"● ready" if ready else "○ " + str(stats.get("state", "?")),
		str(stats.get("scene", "")) if ready else "no scene",
		int(stats.get("generation", 0)),
	]
	_status_label.add_theme_color_override(
		"font_color",
		Color(0.42, 0.86, 0.55) if ready else Color(0.80, 0.62, 0.42)
	)
	_detail_label.text = "\n".join([
		"nodes %d   shots %d   shot %s" % [
			int(stats.get("nodes", 0)), int(stats.get("shots", 0)), str(stats.get("shot", "-")),
		],
		"playback %.2fs   rtt %.1f ms   fps %d" % [
			float(stats.get("playback", 0.0)), float(stats.get("rtt_ms", 0.0)),
			int(stats.get("fps", 0)),
		],
		"LOD0 %d  LOD1 %d  LOD2 %d  (%s)   sent %.1f KiB  recv %.1f KiB" % [
			int(stats.get("lod0", 0)), int(stats.get("lod1", 0)), int(stats.get("lod2", 0)),
			_lod_state_text(stats),
			float(stats.get("bytes_sent", 0)) / 1024.0,
			float(stats.get("bytes_received", 0)) / 1024.0,
		],
	])
	var err := str(stats.get("error", ""))
	if not err.is_empty():
		_detail_label.text += "\nerror: " + err

	_connect_button.text = "Disconnect" if ready or str(stats.get("state", "")) != "disconnected" else "Connect"


func _on_state_changed(_state: int) -> void:
	if runtime == null:
		return
	_connect_button.text = "Disconnect" if runtime.stats()["state"] != "disconnected" else "Connect"


func _on_scene_ready(ready_generation: int) -> void:
	_scene_ready_seen = true
	if str(runtime.stats().get("scene", "")) == "KancaF16":
		_use_daylight()
	if runtime.director != null and not runtime.director.cut_applied.is_connected(_on_smoke_cut):
		runtime.director.cut_applied.connect(_on_smoke_cut)
	var nodes: int = runtime.registry.size()
	var shots: int = runtime.director.shots.size()
	print("KANCA_SMOKE scene_ready generation=%d nodes=%d shots=%d" % [ready_generation, nodes, shots])


func _on_smoke_cut(camera_id: int, shot_name: String) -> void:
	_smoke_cuts += 1
	# Cut timing error: how far the scene clock already is past the boundary
	# the cut belongs to.  Reported per cut so the acceptance threshold (<= one
	# frame) can be read off a normal run instead of a special harness.
	if runtime == null or runtime.director == null:
		return
	var boundary := -1.0
	for shot in runtime.director.shots:
		if str(shot.get("name", "")) == shot_name:
			boundary = float(shot.get("time_s", 0.0))
	if boundary < 0.0:
		return
	var error_ms: float = (runtime.director.playback_time - boundary) * 1000.0
	# ``initial`` marks the opening shot: a client that connects mid-scene receives
	# its shot list only after the full state, so that one lands late by design and
	# must not be counted as a cut timing error.
	print("KANCA_CUT shot=%s camera=%d t=%.4f boundary=%.4f err_ms=%.2f fps=%d initial=%s" % [
		shot_name, camera_id, runtime.director.playback_time, boundary, error_ms,
		Engine.get_frames_per_second(), str(runtime.director.last_cut_was_initial),
	])


func _on_runtime_log(message: String) -> void:
	_log_buffer.append(message)
	while _log_buffer.size() > LOG_LINES:
		_log_buffer.pop_front()
	if _log_label != null:
		_log_label.text = "\n".join(_log_buffer)


func _toggle_connection() -> void:
	if runtime == null:
		return
	if runtime.stats()["state"] == "disconnected":
		runtime.connect_to_server(_host.text.strip_edges(), int(_port.value))
	else:
		runtime.disconnect_from_server()


func _on_lod_toggled(enabled: bool) -> void:
	if runtime != null:
		runtime.set_lod_enabled(enabled)
	_lod_mode.disabled = not enabled


## Mode menu index 0 = automatic, 1..3 = pin LOD0..LOD2.
func _on_lod_mode_selected(index: int) -> void:
	if runtime != null:
		runtime.set_lod_force_level(index - 1)


func _lod_state_text(stats: Dictionary) -> String:
	if not bool(stats.get("lod_enabled", false)):
		return "kapalı"
	var forced := int(stats.get("lod_force", -1))
	return "otomatik" if forced < 0 else "LOD%d sabit" % forced


func _set_lod_tint(enabled: bool) -> void:
	_lod_tint = enabled
	_lod_tint_check.set_pressed_no_signal(enabled)
	if _lod_tint_materials.is_empty():
		for color in [Color(1.0, 0.78, 0.2, 0.45), Color(1.0, 0.25, 0.2, 0.5)]:
			var material := StandardMaterial3D.new()
			material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			material.albedo_color = color
			_lod_tint_materials.append(material)
	if not enabled:
		_apply_lod_tint(true)


## Paints each synced mesh by the LOD level it is drawn with (LOD0 untouched).
func _apply_lod_tint(clear: bool = false) -> void:
	if runtime == null or runtime.registry == null or runtime.lod == null:
		return
	for node_id in runtime.registry.mesh_ids():
		var node := runtime.registry.get_node3d(node_id) as MeshInstance3D
		if node == null:
			continue
		var level: int = 0 if clear else runtime.lod.current_level(node_id)
		node.material_overlay = null if level == 0 else _lod_tint_materials[level - 1]


# ---------------------------------------------------------------------------
# Review camera
# ---------------------------------------------------------------------------


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_C:
				_set_review(not _review_enabled)
			KEY_F:
				_reset_review()
			KEY_L:
				_lod_check.button_pressed = not _lod_check.button_pressed
			KEY_K:
				if not _lod_mode.disabled:
					var next := (_lod_mode.selected + 1) % _lod_mode.item_count
					_lod_mode.select(next)
					_on_lod_mode_selected(next)
			KEY_V:
				_set_lod_tint(not _lod_tint)
		return
	if not _review_enabled or _review_camera == null:
		return

	if event is InputEventMouseButton and event.pressed:
		match event.button_index:
			MOUSE_BUTTON_WHEEL_UP:
				_review_distance = maxf(1.5, _review_distance * 0.9)
			MOUSE_BUTTON_WHEEL_DOWN:
				_review_distance = minf(80.0, _review_distance * 1.1)
			_:
				return
		_apply_review()
	elif event is InputEventMouseMotion:
		var motion := event as InputEventMouseMotion
		var panning: bool = (motion.button_mask & MOUSE_BUTTON_MASK_LEFT) != 0 and motion.shift_pressed
		panning = panning or (motion.button_mask & (MOUSE_BUTTON_MASK_RIGHT | MOUSE_BUTTON_MASK_MIDDLE)) != 0
		if panning:
			var cam_basis := _review_camera.global_transform.basis
			var step := _review_distance * 0.0015
			_review_target -= cam_basis.x * motion.relative.x * step
			_review_target += cam_basis.y * motion.relative.y * step
		elif (motion.button_mask & MOUSE_BUTTON_MASK_LEFT) != 0:
			_review_yaw -= motion.relative.x * 0.008
			_review_pitch = clampf(_review_pitch + motion.relative.y * 0.008, -1.45, 1.45)
		else:
			return
		_apply_review()


func _set_review(enabled: bool) -> void:
	_review_enabled = enabled
	if _review_check != null:
		_review_check.set_pressed_no_signal(enabled)
	if _review_camera == null:
		return
	if enabled:
		_apply_review()
		_review_camera.current = true
	elif runtime != null and runtime.director != null:
		var camera: Camera3D = runtime.director.current_camera()
		if camera != null:
			camera.current = true


func _reset_review() -> void:
	_review_yaw = 0.62
	_review_pitch = 0.40
	_review_distance = 11.0
	_review_target = Vector3(0.0, 1.0, 0.0)
	_apply_review()


func _apply_review() -> void:
	if _review_camera == null:
		return
	var direction := Vector3(
		cos(_review_pitch) * sin(_review_yaw),
		sin(_review_pitch),
		cos(_review_pitch) * cos(_review_yaw)
	)
	_review_camera.look_at_from_position(
		_review_target + direction * _review_distance, _review_target, Vector3.UP
	)


# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------


func _parse_cli_args() -> void:
	var args := OS.get_cmdline_user_args()
	var wants_connect := false
	var i := 0
	while i < args.size():
		match args[i]:
			"--kanca-host":
				if i + 1 < args.size():
					_host.text = str(args[i + 1])
					wants_connect = true
					i += 1
			"--kanca-port":
				if i + 1 < args.size():
					_port.value = int(args[i + 1])
					wants_connect = true
					i += 1
			"--kanca-connect":
				wants_connect = true
			"--kanca-quit-after":
				if i + 1 < args.size():
					_quit_after = float(args[i + 1])
					i += 1
			"--kanca-screenshot":
				if i + 1 < args.size():
					_screenshot_path = str(args[i + 1])
					i += 1
			"--kanca-screenshot-after":
				if i + 1 < args.size():
					_screenshot_after = float(args[i + 1])
					i += 1
			"--kanca-screenshot-review":
				_screenshot_review = true
			"--kanca-screenshot-no-hud":
				_screenshot_hud = false
			"--kanca-screenshot-fullscreen":
				_screenshot_fullscreen = true
		i += 1

	if wants_connect and runtime != null:
		runtime.connect_to_server(_host.text.strip_edges(), int(_port.value))
