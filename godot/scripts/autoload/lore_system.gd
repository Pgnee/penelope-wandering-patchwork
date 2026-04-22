extends Node

## Lore fragment collection system. Tracks which story pieces the player has found.
## Delivers narrative of the Great Unraveling through expedition memories and in-world items.

signal fragment_collected(fragment_id: String)

const LORE_FRAGMENTS := {
	# ── Zone: felt_flats (5 fragments) ──────────────────────────────────────────
	"felt_01": {
		"zone": "felt_flats",
		"title": "A Tiny Button",
		"text": "You found a small brown button half-buried in the felt. Something is stitched on the back — an initial. 'P'. That's odd.",
		"story_beat": 0,
	},
	"felt_02": {
		"zone": "felt_flats",
		"title": "Worn Thread",
		"text": "The felt here is thin in places, the fibres pulling apart. The Flats used to be lush. Something is drawing the warmth out of the world.",
		"story_beat": 0,
	},
	"felt_03": {
		"zone": "felt_flats",
		"title": "The Rabbit's Hole",
		"text": "A small burrow at the edge of the Flats, carefully lined with cotton fluff. It was empty. The lining was still warm.",
		"story_beat": 0,
	},
	"felt_04": {
		"zone": "felt_flats",
		"title": "Seeds in the Seam",
		"text": "Tucked along a raised seam in the felt, dozens of tiny seeds — not real ones, but stitched in coloured thread. Someone planted hope here.",
		"story_beat": 0,
	},
	"felt_05": {
		"zone": "felt_flats",
		"title": "Footprints",
		"text": "A trail of small paw prints in the felt led away from the main path, then stopped. Whatever made them had simply vanished mid-step.",
		"story_beat": 1,
	},
	# ── Zone: yarn_forest (5 fragments) ─────────────────────────────────────────
	"yarn_01": {
		"zone": "yarn_forest",
		"title": "The Crying Sound",
		"text": "Deep in the yarn trees, a stuffie heard something — not wind, not birds. Weeping. High and faint. The sound came from the direction of the Peaks.",
		"story_beat": 1,
	},
	"yarn_02": {
		"zone": "yarn_forest",
		"title": "A Name in the Bark",
		"text": "Carved into the side of a great yarn tree: 'Here rested Mabel, who was loved.' Underneath — scratched in frantic lines — 'Where did they go?'",
		"story_beat": 1,
	},
	"yarn_03": {
		"zone": "yarn_forest",
		"title": "Glowing Thread",
		"text": "In the deepest part of the forest, a single thread of gold light lay across the path. When touched, it felt warm — like a hand held long ago.",
		"story_beat": 2,
	},
	"yarn_04": {
		"zone": "yarn_forest",
		"title": "The Tangled Archive",
		"text": "A nest of tangled yarn the size of a room. Inside: snippets. A ribbon from a gift. A bow from a dress. Pieces of things that once meant something.",
		"story_beat": 2,
	},
	"yarn_05": {
		"zone": "yarn_forest",
		"title": "The Weaver's Mark",
		"text": "A tree marked with a symbol — three loops of thread crossing into a knot. One of the expedition stuffies recognised it. They wouldn't say from where.",
		"story_beat": 2,
	},
	# ── Zone: button_bog (5 fragments) ──────────────────────────────────────────
	"bog_01": {
		"zone": "button_bog",
		"title": "The Old Scissors",
		"text": "Buried in bog mud: a pair of scissors, huge and rusted. The kind used in a sewing room. They were large enough to sever the threads that hold a stuffie together.",
		"story_beat": 2,
	},
	"bog_02": {
		"zone": "button_bog",
		"title": "A Torn Note",
		"text": "A scrap of paper, somehow preserved in a button: '...left us behind. No child came. We waited and waited. The seams start to loosen when hope runs out...'",
		"story_beat": 3,
	},
	"bog_03": {
		"zone": "button_bog",
		"title": "A Mirror in the Muck",
		"text": "Pulling something shiny from the bog: a small round mirror, framed in tarnished tin. The reflection showed a stuffie behind you. But no one was there.",
		"story_beat": 3,
	},
	"bog_04": {
		"zone": "button_bog",
		"title": "The Button Hoard",
		"text": "An entire mound of buttons — thousands — piled at the bog's centre. Sorted by colour. Someone spent a very long time doing this. Someone who had nothing else.",
		"story_beat": 3,
	},
	"bog_05": {
		"zone": "button_bog",
		"title": "The Oldest Button",
		"text": "At the bottom of the pile: a single black button, four-holed, enormous. The tag tied to it read: 'Eye of the First Bear. Handle with care.'",
		"story_beat": 4,
	},
	# ── Zone: cloud_peaks (5 fragments) ─────────────────────────────────────────
	"peak_01": {
		"zone": "cloud_peaks",
		"title": "The View From Above",
		"text": "From the cloud peaks, you could see the whole patchwork world. And the grey — spreading from the south, where the Sewing Ruins stand. It was growing.",
		"story_beat": 3,
	},
	"peak_02": {
		"zone": "cloud_peaks",
		"title": "Stardust Memory",
		"text": "Frozen in the cloud-fluff: a memory. A sewing room, warm and bright. Dozens of stuffies being made, one by one. Then — a door closing. Forever.",
		"story_beat": 4,
	},
	"peak_03": {
		"zone": "cloud_peaks",
		"title": "A Voice on the Wind",
		"text": "Near the summit, the wind formed words. Not random — deliberate. Three words, again and again: 'Find the thread.'",
		"story_beat": 4,
	},
	"peak_04": {
		"zone": "cloud_peaks",
		"title": "The Frozen Stars",
		"text": "Stars embedded in the cloud-ice, still glowing faintly. One of the expedition stuffies reached out and touched one. It played a lullaby they had never heard before — but somehow knew.",
		"story_beat": 4,
	},
	"peak_05": {
		"zone": "cloud_peaks",
		"title": "The Descent",
		"text": "Coming down from the peak: a line of stuffies, heading toward the Ruins. They moved in silence. They didn't look back. They didn't see the team watching them.",
		"story_beat": 5,
	},
	# ── Zone: sewing_ruins (6 fragments) ────────────────────────────────────────
	"ruin_01": {
		"zone": "sewing_ruins",
		"title": "The First Name",
		"text": "On the wall of the ruin: the very first name ever stitched. 'Penelope'. And below it — 'Made with a thread that remembers. Guard it well.'",
		"story_beat": 5,
	},
	"ruin_02": {
		"zone": "sewing_ruins",
		"title": "The Unraveling Seam",
		"text": "In the centre of the ruin, a great tear in the fabric of the world. Not a wound — a seam that was never finished. It pulls everything apart, slowly.",
		"story_beat": 5,
	},
	"ruin_03": {
		"zone": "sewing_ruins",
		"title": "The Bitter Ones",
		"text": "They call themselves the Forgotten. Stuffies who were made but never given to anyone. They unravel the world because they cannot bear to be the only broken things.",
		"story_beat": 6,
	},
	"ruin_04": {
		"zone": "sewing_ruins",
		"title": "The Golden Answer",
		"text": "The golden thread in Penelope — it does not fight. It holds. Every stitch it makes remembers the child who once loved a stuffed bear. That memory is enough.",
		"story_beat": 7,
	},
	"ruin_05": {
		"zone": "sewing_ruins",
		"title": "The Needle's Eye",
		"text": "In the innermost ruin chamber: a needle the height of a door, threaded with golden light. The team could only look for a moment before it hurt too much.",
		"story_beat": 6,
	},
	"ruin_06": {
		"zone": "sewing_ruins",
		"title": "What They Left Behind",
		"text": "In a corner of the ruin, a pile of name-tags. Each one a stuffie that was never claimed. The expedition team added one more tag to the pile — their own names, so someone would know they were here.",
		"story_beat": 7,
	},
	# ── Zone: moonlit_meadow (4 fragments) ──────────────────────────────────────
	"moon_01": {
		"zone": "moonlit_meadow",
		"title": "Silver Roots",
		"text": "The flowers here have silver roots that glow faintly underground. Pull one up and it hums a low, comforting note.",
		"story_beat": 2,
	},
	"moon_02": {
		"zone": "moonlit_meadow",
		"title": "A Letter Never Sent",
		"text": "Folded into a moonflower blossom: a letter. 'I made you to be loved. I hope someone found you. I hope you were not alone.' It was not signed.",
		"story_beat": 4,
	},
	"moon_03": {
		"zone": "moonlit_meadow",
		"title": "The Night Watcher",
		"text": "A stuffie who stays in the meadow every night — watches the stars, counts them. 'I'm keeping track,' they said. 'In case the sky starts forgetting them too.'",
		"story_beat": 3,
	},
	"moon_04": {
		"zone": "moonlit_meadow",
		"title": "Dew That Remembers",
		"text": "The dewdrops here hold images — not reflections of the sky above, but memories. One showed a child's bedroom. Warm light. A stuffed bear on a pillow.",
		"story_beat": 5,
	},
	# ── Zone: threadfall_cliffs (4 fragments) ────────────────────────────────────
	"cliff_01": {
		"zone": "threadfall_cliffs",
		"title": "The Falling Threads",
		"text": "They fall from somewhere above the clouds — long threads of every colour, twisting in the wind. None of them have ends. They just fall, endlessly.",
		"story_beat": 3,
	},
	"cliff_02": {
		"zone": "threadfall_cliffs",
		"title": "An Echo Chamber",
		"text": "A hollow in the cliffside amplifies sound. One of the team whispered a stuffie's name into it — and heard a different name whispered back.",
		"story_beat": 4,
	},
	"cliff_03": {
		"zone": "threadfall_cliffs",
		"title": "Copper Bones",
		"text": "The copper needles grow here like crystals — formed from minerals in the rock. Ancient. The ones left for centuries have begun to form shapes. Eyes. A snout. A small paw.",
		"story_beat": 5,
	},
	"cliff_04": {
		"zone": "threadfall_cliffs",
		"title": "The Climber's Log",
		"text": "Wedged in a crevice: a logbook. The last entry: 'Day 40. I can see it from here — the golden stitch that holds the world together. It is thinner than I expected. Come quickly.'",
		"story_beat": 6,
	},
	# ── Zone: forgotten_wardrobe (4 fragments) ───────────────────────────────────
	"ward_01": {
		"zone": "forgotten_wardrobe",
		"title": "The First Room",
		"text": "Past the wardrobe door: a room that shouldn't exist. Wallpapered in old drawings — children's drawings — of stuffed animals. All of them smiling. All of them waiting.",
		"story_beat": 5,
	},
	"ward_02": {
		"zone": "forgotten_wardrobe",
		"title": "The Naming Book",
		"text": "A ledger of every stuffie ever made in the original sewing room. Thousands of names. Thousands of types. The final page has one entry: 'Penelope — made with the last golden thread. Do not separate.'",
		"story_beat": 6,
	},
	"ward_03": {
		"zone": "forgotten_wardrobe",
		"title": "Patchwork Panels",
		"text": "The walls of the wardrobe are made of patchwork quilts — and each patch is a scene. Expeditions. Rescues. Homecomings. These are memories stitched into fabric. Your team finds a patch with an empty space waiting.",
		"story_beat": 7,
	},
	"ward_04": {
		"zone": "forgotten_wardrobe",
		"title": "The Voice in the Lining",
		"text": "Inside the wardrobe's silk lining, a voice. Not threatening — gentle. 'You're the one, aren't you? The one with the golden thread? Good. You nearly found it. Keep going.'",
		"story_beat": 7,
	},
	# ── Home fragments (4 fragments) ─────────────────────────────────────────────
	"home_01": {
		"zone": "home",
		"title": "Penelope's Stitching",
		"text": "There's a small patch on Penelope's side that she didn't put there. The thread is golden, the stitch is perfect. Someone mended her long before the Wandering began.",
		"story_beat": 0,
	},
	"home_02": {
		"zone": "home",
		"title": "The Hearth Memory",
		"text": "Sitting by the fireplace in the evening, Penelope hums a tune. None of the stuffies recognise it. But it makes everyone feel like they have been here before.",
		"story_beat": 1,
	},
	"home_03": {
		"zone": "home",
		"title": "Under the Floorboard",
		"text": "Beneath a loose board in the living room: a folded note. It reads: 'I built this place for all of you. I knew you'd need somewhere warm. — P.'",
		"story_beat": 3,
	},
	"home_04": {
		"zone": "home",
		"title": "The Guest Room Book",
		"text": "Every stuffie who stays in the guest room is asked to leave a mark — a thumbprint, a paw print, a scrawled initial. The walls are covered in them. Nobody is forgotten here.",
		"story_beat": 5,
	},
}

## Ordered story beats for the main narrative (15 beats)
const STORY_BEATS := [
	"The world is fraying at the edges — but home is still warm.",        # 0
	"Something in the deep forests is weeping. Someone should look.",      # 1
	"A golden thread lies at the heart of things. Its warmth is real.",    # 2
	"The scissors in the bog were not an accident. They were left there.", # 3
	"Long ago, a sewing room made all the stuffies. Then it was abandoned.", # 4
	"The Unraveling Seam is real. It is in the ruins. It is growing.",     # 5
	"The Forgotten are not evil — they are lost. Just like the others.",   # 6
	"The golden thread remembers love. Love is how you patch a tear.",     # 7
	"The Moonlit Meadow holds memories of the children who once loved.",   # 8
	"The Threadfall Cliffs are older than the Patchwork world itself.",    # 9
	"The Forgotten Wardrobe was built to be a refuge. Not a prison.",      # 10
	"Penelope was made last. She carries the thread that binds everything.", # 11
	"The Unraveling slows when stuffies come home. Home is the answer.",   # 12
	"Every expedition is an act of love — proof the world is worth mending.", # 13
	"The seam is closing. Not because of one golden thread — but because of all of you.", # 14
]

var collected_fragments: Array = []

func _ready() -> void:
	pass


func collect_fragment(fragment_id: String) -> void:
	if fragment_id in collected_fragments:
		return
	if not LORE_FRAGMENTS.has(fragment_id):
		return
	collected_fragments.append(fragment_id)
	GameState.lore_fragments = collected_fragments
	fragment_collected.emit(fragment_id)


func has_fragment(fragment_id: String) -> bool:
	return fragment_id in collected_fragments


func get_fragment(fragment_id: String) -> Dictionary:
	return LORE_FRAGMENTS.get(fragment_id, {})


func get_next_fragment(zone_id: String) -> String:
	## Returns the next uncollected fragment for the given zone, or "" if none.
	for fid in LORE_FRAGMENTS.keys():
		var frag: Dictionary = LORE_FRAGMENTS[fid]
		if frag.get("zone", "") == zone_id and not fid in collected_fragments:
			return fid
	return ""


func get_current_story_beat() -> int:
	## Returns highest story beat unlocked based on collected fragments
	var max_beat := -1
	for fid in collected_fragments:
		if LORE_FRAGMENTS.has(fid):
			var beat := int(LORE_FRAGMENTS[fid].get("story_beat", 0))
			if beat > max_beat:
				max_beat = beat
	return max_beat


func get_story_beat_text(beat: int) -> String:
	if beat >= 0 and beat < STORY_BEATS.size():
		return STORY_BEATS[beat]
	return ""


func get_all_collected() -> Array:
	var out := []
	for fid in collected_fragments:
		if LORE_FRAGMENTS.has(fid):
			out.append({"id": fid, "data": LORE_FRAGMENTS[fid]})
	return out


func load_fragments(saved: Array) -> void:
	collected_fragments = saved.duplicate() if saved != null else []
