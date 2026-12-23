extends RefCounted
## One soldier on the field.

const KEPT := ["uid", "name", "title", "kind", "sheet", "team", "level", "exp", "hp", "max_hp", "strength", "magic",
	"skill", "speed", "luck", "defence", "resistance", "move", "mounted", "armoured", "items", "key", "faction",
	"role", "hold", "fleeing", "gone", "noncombat", "lord", "boss", "talk_key", "done", "behavior", "cls", "skills",
	"status"]

var uid := 0
var name := ""
var title := ""                  # the class shown to the player
var kind := ""                   # the base class, lower case: what the rules and the computer go by
var sheet := ""                  # map sprite
var team := ""                   # player, enemy, ally, npc, neutral
var pos := Vector2i.ZERO
var level := 1
var exp := 0
var hp := 1
var max_hp := 1
var strength := 0
var magic := 0
var skill := 0
var speed := 0
var luck := 0
var defence := 0
var resistance := 0
var growth: Array = []           # chance of +1 per level for each of the eight stats, percent
var move := 5
var mounted := false
var armoured := false
var items: Array = []            # item ids
var weapon = null                # the item in hand (a dictionary), or null
var key := ""                    # roster key, "" for everyone else
var faction := ""
var role := ""                   # the map mark this unit was placed by
var hold := false                # stands its ground until someone is in reach
var fleeing := false
var gone := false                # left the field alive
var noncombat := false
var lord := false
var boss := false
var talk_key := ""               # an enemy who can be talked round
var done := false
var behavior := "standard"
var cls := ""                    # class tree id, players only
var skills: Array = []           # skill ids (data/campaign.json skills); only promoted classes have any
var status := {}                 # ailment -> phases left (poison, weaken, hex, slow)

# where the screen draws it
var at := Vector2.ZERO
var facing := "down"


func alive() -> bool:
	return hp > 0 and not gone


func staff() -> bool:
	return weapon != null and weapon.type == "staff"


func to_dict() -> Dictionary:
	var out := {"x": pos.x, "y": pos.y, "growth": growth, "weapon": weapon.item_id if weapon != null else ""}
	for k in KEPT:
		out[k] = get(k)
	return out


func read_dict(d: Dictionary, goods: Dictionary) -> void:
	for k in KEPT:
		if d.has(k):                   # saves from before a field existed keep its default
			set(k, d[k])
	pos = Vector2i(d.x, d.y)
	growth = d.growth
	weapon = goods[d.weapon] if d.weapon != "" else null
