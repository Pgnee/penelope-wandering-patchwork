extends Node

## Audio manager singleton — SFX (pooled) and music (looping).
## Gracefully skips missing audio files.

const SFX_PATHS := {
	"ui_click":          "res://audio/sfx/ui_click.ogg",
	"ui_success":        "res://audio/sfx/ui_success.ogg",
	"ui_denied":         "res://audio/sfx/ui_denied.ogg",
	"pet_penelope":      "res://audio/sfx/pet_penelope.ogg",
	"chore_done":        "res://audio/sfx/chore_done.ogg",
	"expedition_depart": "res://audio/sfx/expedition_depart.ogg",
	"expedition_return": "res://audio/sfx/expedition_return.ogg",
	"patch_success":     "res://audio/sfx/patch_success.ogg",
	"patch_wrong":       "res://audio/sfx/patch_wrong.ogg",
	"match_success":     "res://audio/sfx/match_success.ogg",
	"match_fail":        "res://audio/sfx/match_fail.ogg",
	"weave_hit":         "res://audio/sfx/weave_hit.ogg",
	"weave_miss":        "res://audio/sfx/weave_miss.ogg",
	"harvest":           "res://audio/sfx/harvest.ogg",
	"star_collect":      "res://audio/sfx/star_collect.ogg",
	"obstacle_hit":      "res://audio/sfx/obstacle_hit.ogg",
	"craft_complete":    "res://audio/sfx/craft_complete.ogg",
	"cooking_complete":  "res://audio/sfx/cooking_complete.ogg",
	"new_stuffie":       "res://audio/sfx/new_stuffie.ogg",
	"door_open":         "res://audio/sfx/door_open.ogg",
}

const MUSIC_PATHS := {
	"home_day":     "res://audio/music/home_day.ogg",
	"home_evening": "res://audio/music/home_evening.ogg",
	"tower_ambient":"res://audio/music/tower_ambient.ogg",
	"world_map":    "res://audio/music/world_map.ogg",
	"garden_ambient":"res://audio/music/garden_ambient.ogg",
	"minigame_rally":"res://audio/music/minigame_rally.ogg",
	"expedition_return_success": "res://audio/sfx/expedition_return.ogg",
	"expedition_return_fail":    "res://audio/sfx/ui_denied.ogg",
}

var _music_player: AudioStreamPlayer = null
var _sfx_players: Array = []
var _current_music: String = ""
var _current_music_path: String = ""
var _music_restart_timer: Timer = null
var _volume_sfx: float  = 0.8
var _volume_music: float = 0.6


func _ready() -> void:
	for i in range(8):
		var p := AudioStreamPlayer.new()
		p.bus = "SFX" if AudioServer.get_bus_index("SFX") >= 0 else "Master"
		add_child(p)
		_sfx_players.append(p)
	_music_player = AudioStreamPlayer.new()
	_music_player.bus = "Master"
	add_child(_music_player)
	# Use finished signal + Timer to cleanly restart music without OGG loop-click.
	_music_player.finished.connect(_on_music_finished)
	_music_restart_timer = Timer.new()
	_music_restart_timer.one_shot = true
	_music_restart_timer.wait_time = 0.05
	_music_restart_timer.timeout.connect(_restart_music)
	add_child(_music_restart_timer)


func play(sfx_name: String) -> void:
	var path: String = SFX_PATHS.get(sfx_name, "")
	if path.is_empty() or not ResourceLoader.exists(path):
		return
	var p := _free_player()
	p.stream = load(path)
	p.volume_db = linear_to_db(_volume_sfx)
	p.play()


func play_music(track: String) -> void:
	if track == _current_music:
		return
	_current_music = track
	var path: String = MUSIC_PATHS.get(track, "")
	if path.is_empty() or not ResourceLoader.exists(path):
		return
	_current_music_path = path
	_load_and_play_music_path(path)


func _load_and_play_music_path(path: String) -> void:
	var stream: AudioStream = load(path)
	if stream == null:
		return
	# Do NOT set loop=true — we restart manually via the finished signal
	# so there is no OGG loop-boundary click artifact.
	if stream is AudioStreamOggVorbis:
		(stream as AudioStreamOggVorbis).loop = false
	_music_player.stream = stream
	_music_player.volume_db = linear_to_db(_volume_music)
	_music_player.play()


func _on_music_finished() -> void:
	if not _current_music_path.is_empty():
		# Brief timer prevents an instant re-trigger that can still cause a click.
		_music_restart_timer.start()


func _restart_music() -> void:
	if not _current_music_path.is_empty():
		_load_and_play_music_path(_current_music_path)


func stop_music() -> void:
	_music_restart_timer.stop()
	_music_player.stop()
	_current_music = ""
	_current_music_path = ""


func set_sfx_volume(v: float) -> void:
	_volume_sfx = clampf(v, 0.0, 1.0)


func set_music_volume(v: float) -> void:
	_volume_music = clampf(v, 0.0, 1.0)
	if _music_player.playing:
		_music_player.volume_db = linear_to_db(_volume_music)


func _free_player() -> AudioStreamPlayer:
	for p in _sfx_players:
		if not (p as AudioStreamPlayer).playing:
			return p
	return _sfx_players[0]
