Game Architecture — Complete Reference

Project Structure

python/
├── core/
│   ├── units.py
│   ├── unit_classes.py
│   ├── combat.py
│   ├── map_engine.py
│   ├── save_state.py
│   ├── weather.py (NEW)
│   ├── logistics.py (NEW)
│   ├── expedition.py (NEW)
│   ├── diplomacy.py (NEW)
│   └── terrain_dynamics.py (NEW)
├── generators/
│   ├── dungeon_generator.py
│   ├── combat_system.py
│   ├── db_manager.py
│   └── game_server.py
├── graphics/
│   └── assets.py
├── asset_pipeline/
│   ├── sprite_generator.py
│   ├── iso_tileset.py
│   └── run_pipeline.py
├── ui_constants.py
├── ui_panel.py
├── ui_sfx.py
├── ui_combat_animator.py
├── ui_expedition_panel.py (NEW)
├── ui_recruitment_panel.py (NEW)
├── ui_terrain_panel.py (NEW)
├── ui_logger.py
├── tactics_mode.py
└── pygame_launcher.py


Core Modules (python/core/)

python/core/units.py

python@dataclass Unit:
  uid: int, name: str, unit_class: str, team: str, x: int, y: int, level: int
  hp: int, max_hp: int, strength: int, magic: int, skill: int, speed: int, luck: int, defence: int, resistance: int
  exp: int = 0, is_alive: bool = True, moved: bool = False, attacked: bool = False
  background: Background | None = None, family: FamilyNode = FamilyNode(uid)
  combat_history: list[CombatRecord] = field(default_factory=list)
  support_points: dict[int, int] = field(default_factory=dict)
  support_tiers: dict[int, SupportTier] = field(default_factory=dict)
  weapon_ranks: dict[str, str] = field(default_factory=dict)
  inventory: list[dict] = field(default_factory=list), equipped: int = 0
  status: str | None = None, passive_used: dict[str, bool] = field(default_factory=dict)
  learned_skills: list[LearnedSkill] = field(default_factory=list)
  chapter_fallen: int | None = None
  supply: Supply = field(default_factory=lambda: Supply(amount=100))
  
  @property weapon() -> dict | None
  @property is_done() -> bool
  effective_atk() -> int
  effective_def(physical: bool = True) -> int
  hit_rate() -> int, avoid() -> int
  crit_rate() -> int, crit_avoid() -> int
  can_double(target: Unit) -> bool
  gain_exp(amount: int) -> list[str]
  record_combat(opp: Unit, chapter: int, attacker: bool, dmg_dealt: int, dmg_taken: int, result: str) -> None
  kills() -> int, losses() -> int
  rivals() -> list[str], bio_lines() -> list[str]
  support_dialogue(other_uid: int, tier: int) -> str

@dataclass CombatRecord:
  opponent_uid: int, opponent_name: str, chapter: int
  attacker: bool, damage_dealt: int, damage_taken: int, result: str

@dataclass FamilyNode:
  uid: int, parent_uids: list[int] = field(default_factory=list)
  child_uids: list[int] = field(default_factory=list)
  spouse_uid: int | None = None, siblings: list[int] = field(default_factory=list)

@dataclass Background:
  origin: str, motivation: str, secret: str, full_bio: str

@dataclass SupportTier:
  uid_other: int, tier: int, seen: bool = False
  dialogue_pool: list[str] = field(default_factory=list)

@dataclass LearnedSkill:
  name: str, level_learned: int, effect: str, cooldown: int = 0, max_cooldown: int = 3

def make_player_roster() -> list[Unit]
def make_enemy_roster(chapter: int) -> list[Unit]

python/core/unit_classes.py

python@dataclass ClassDef:
  name: str, sprite_key: str, weapon_types: list[WeaponType], movement: int
  terrain: TerrainAffinity, can_promote: bool, promote_to: str | None
  hp_cap: int = 60, str_cap: int = 25, mag_cap: int = 15, skl_cap: int = 25, spd_cap: int = 25
  lck_cap: int = 30, def_cap: int = 25, res_cap: int = 25
  trait: str = "", passive: dict = field(default_factory=dict)

CLASSES: dict[str, ClassDef]
CLASS_GROWTHS: dict[str, dict[str, int]]
SKILL_LEARN_TREE: dict[str, list[dict]]
CONSUMABLE_EFFECTS: dict[str, dict]
CONSUMABLE_DESCRIPTIONS: dict[str, str]
FORGE_IMPROVEMENTS: dict[str, dict]

python/core/combat.py

pythondef weapon_triangle_bonus(atk_type: str, def_type: str) -> int

def build_forecast(attacker: Unit, defender: Unit, def_terrain_def: int = 0,
                   def_terrain_avo: int = 0, weather_effect: dict | None = None) -> dict
  # Returns: {"hit": int, "dmg": int, "crit": int, "dbl": bool, "counter": dict, "can_counter": bool}

def _roll_strike(atk: Unit, dfd: Unit, forecast_hit: int, forecast_dmg: int,
                 forecast_crit: int, chapter: int, result_log: list[str]) -> tuple[int, bool]

def resolve_combat(attacker: Unit, defender: Unit, def_terrain_def: int,
                   def_terrain_avo: int, chapter: int, weather_effect: dict | None = None) -> dict
  # Returns: {"log": list[str], "exp_attacker": int, "exp_defender": int, "attacker_alive": bool, "defender_alive": bool}

def apply_exp(unit: Unit, amount: int) -> list[str]

python/core/map_engine.py

python@dataclass TerrainDef:
  name: str, tile_id: int, passable_foot: bool = True, passable_mount: bool = True
  move_cost_foot: int = 1, move_cost_mount: int = 1
  def_bonus: int = 0, avo_bonus: int = 0, heal_pct: int = 0
  is_capture: bool = False, blocks_los: bool = False, is_chest: bool = False, is_door: bool = False

@dataclass Objective:
  kind: str, target: object, label: str

@dataclass ChapterMap:
  width: int, height: int, grid: list[list[str]], name: str
  bgm: str = "", chests: dict[tuple, dict] = field(default_factory=dict)
  objectives: list[Objective] = field(default_factory=list)
  capture_tiles: list[tuple] = field(default_factory=list)
  
  ter(x: int, y: int) -> TerrainDef
  in_bounds(x: int, y: int) -> bool
  reachable(unit: Unit, all_units: list[Unit]) -> set[tuple]
  attack_range_from(tiles: set[tuple], rng_min: int, rng_max: int, exclude: set[tuple]) -> set[tuple]
  check_objectives(player_units: list[Unit], enemy_units: list[Unit]) -> str | None

TERRAIN: dict[str, TerrainDef]
TILE_COLORS: dict[str, tuple]

def build_chapter(chapter_id: int) -> ChapterMap
def _ch1() -> ChapterMap
def _ch2() -> ChapterMap
def _ch3() -> ChapterMap
def _ch4() -> ChapterMap
def _ch5() -> ChapterMap

python/core/save_state.py

pythonclass SaveState:
  slot: int, chapter: int, turn: int, roster: list[Unit], play_time: int
  permadeath_enabled: bool, casualties: list[dict]
  forge_materials: int, forged_weapons: list[dict]
  expeditions_system: ExpeditionSystem
  weather_state: dict, supply_state: dict, diplomacy_state: dict
  
  save(slot: int = 0) -> None
  load(slot: int = 0) -> SaveState | None
  list_saves() -> list[dict]
  chapter_complete(next_chapter: int) -> None

def _unit_to_dict(u: Unit) -> dict
def _unit_from_dict(d: dict) -> Unit
def add_casualty(save: SaveState, unit: Unit, chapter: int) -> None

python/core/weather.py (NEW)

pythonclass WeatherType(Enum):
  CLEAR = "clear", RAIN = "rain", FOG = "fog", SNOW = "snow", STORM = "storm", HAIL = "hail"

@dataclass WeatherEffect:
  type: WeatherType, fov_modifier: int, hit_modifier: int, avoid_modifier: int
  str_modifier: int, def_modifier: int, movement_cost_multiplier: float, weapon_durability_loss: float
  description: str, visibility_description: str

WEATHER_EFFECTS: dict[WeatherType, WeatherEffect]

class WeatherSystem:
  current_weather: WeatherType, turns_remaining: int, turn_count: int
  
  __init__(initial_weather: WeatherType = CLEAR) -> None
  advance_turn() -> None
  _change_weather() -> None
  get_effect() -> WeatherEffect
  apply_to_unit(unit: Unit) -> dict
  to_dict() -> dict
  from_dict(data: dict) -> WeatherSystem

python/core/logistics.py (NEW)

python@dataclass Supply:
  amount: int, max_amount: int = 100, used_this_turn: bool = False
  
  is_provisioned() -> bool
  consume(amount: int = 1) -> bool
  resupply(amount: int = 50) -> int

@dataclass SupplyDepot:
  x: int, y: int, supplies: int = 500, faction: str = "neutral", is_captured: bool = False
  
  resupply_unit(unit: Unit) -> int

class SupplyLineManager:
  depots: list[SupplyDepot], supply_routes: list[tuple[int, int, int, int]]
  
  add_depot(depot: SupplyDepot) -> None
  add_route(x1: int, y1: int, x2: int, y2: int) -> None
  get_nearest_depot(x: int, y: int, faction: str = "player") -> SupplyDepot | None
  resupply_all_units(units: list[Unit]) -> None
  apply_supply_penalties(unit: Unit) -> dict

python/core/expedition.py (NEW)

pythonclass ExpeditionDifficulty(Enum):
  EASY = 1, NORMAL = 2, HARD = 3, NIGHTMARE = 4

@dataclass ExpeditionFloor:
  floor_num: int, enemy_count: int, enemy_types: list[str]
  boss_present: bool = False, boss_name: str | None = None
  treasure_chance: float = 0.6, trap_chance: float = 0.3

@dataclass ExpeditionReward:
  item_name: str, item_type: str, rarity: int
  bonus_gold: int = 0, bonus_exp: int = 0, bonus_supplies: int = 0

@dataclass ExpeditionParticipant:
  unit: Unit, unit_id: int, hp_at_start: int, status_at_start: str | None
  casualties: int = 0, exp_gained: int = 0, wounded: bool = False

@dataclass Expedition:
  id: int, name: str, description: str, location: str
  difficulty: ExpeditionDifficulty, dungeon_depth: int, required_level: int, time_cost: int
  base_rewards: list[ExpeditionReward], enemy_types: list[str]
  floors: list[ExpeditionFloor] = field(default_factory=list)
  completed: bool = False, times_completed: int = 0
  participants: list[ExpeditionParticipant] = field(default_factory=list)
  current_floor: int = 0, expedition_in_progress: bool = False
  
  generate_rewards() -> list[dict]
  generate_floors() -> None

@dataclass ExpeditionResult:
  expedition_id: int, success: bool, floors_cleared: int
  casualties: list[dict], rewards: list[dict]
  total_gold: int, total_exp: int, total_supplies: int
  messages: list[str] = field(default_factory=list)

class ExpeditionSystem:
  available_expeditions: list[Expedition], current_expedition: Expedition | None
  expedition_results: list[ExpeditionResult]
  
  __init__() -> None
  _setup_expeditions() -> None
  get_available_expeditions(player_level: int) -> list[Expedition]
  start_expedition(expedition: Expedition, participants: list[Unit]) -> Expedition
  advance_expedition_floor() -> ExpeditionResult | None
  _simulate_floor_combat(floor_num: int) -> None
  complete_expedition(expedition: Expedition) -> ExpeditionResult
  to_dict() -> dict
  from_dict(data: dict) -> ExpeditionSystem

python/core/diplomacy.py (NEW)

python@dataclass Faction:
  name: str, color: tuple, leader: str, ideology: str

@dataclass FactionRelation:
  faction_a: str, faction_b: str, reputation: int
  
  is_allied() -> bool
  is_hostile() -> bool
  is_neutral() -> bool

class DiplomacySystem:
  factions: dict[str, Faction], relations: dict[str, FactionRelation]
  recruitment_offers: list[dict]
  
  __init__() -> None
  _setup_relations() -> None
  _get_relation(f1: str, f2: str) -> FactionRelation | None
  adjust_reputation(f1: str, f2: str, delta: int) -> None
  can_recruit_unit(unit: Unit, player_faction: str = "Elaris") -> bool
  create_recruitment_offer(unit: Unit, recruit_bonus: int = 50) -> dict
  attempt_recruitment(unit: Unit, offer: dict) -> bool
  get_status_message(f1: str, f2: str) -> str

python/core/terrain_dynamics.py (NEW)

pythonclass TerrainChange(Enum):
  DESTROYED = "destroyed", FLOODED = "flooded", BURNING = "burning", FROZEN = "frozen"

@dataclass TileState:
  x: int, y: int, base_terrain: str
  current_state: TerrainChange | None = None, fire_turns: int = 0
  
  is_passable() -> bool

class TerrainDynamicsSystem:
  width: int, height: int, tiles: dict[tuple[int, int], TileState]
  
  __init__(map_width: int, map_height: int) -> None
  init_from_map(base_grid: list[list[str]]) -> None
  destroy_wall(x: int, y: int) -> bool
  start_fire(x: int, y: int, duration: int = 3) -> None
  spread_fire() -> list[tuple[int, int]]
  flood_area(center_x: int, center_y: int, radius: int = 3) -> list[tuple[int, int]]
  freeze_water(x: int, y: int) -> bool
  advance_turn() -> None
  get_terrain_display(x: int, y: int) -> tuple[str, tuple]
  check_tile_damage(unit: Unit) -> int


Generator Modules (python/generators/)

python/generators/dungeon_generator.py

python@dataclass Rect:
  x: int, y: int, w: int, h: int
  center() -> tuple[int, int], intersects(o: Rect) -> bool, shrink(n: int) -> Rect

@dataclass Room:
  rect: Rect, connections: list[int] = field(default_factory=list)
  enemies: list[dict] = field(default_factory=list)
  items: list[dict] = field(default_factory=list)
  visited: bool = False, room_id: int = 0

@dataclass DungeonLevel:
  width: int, height: int, tiles: list[list[int]], rooms: list[Room]
  player_start: tuple[int, int], stairs_pos: tuple[int, int]
  doors: list[tuple[int, int]], depth: int

ENEMY_TYPES: dict[str, dict], ITEM_TABLE: dict[str, dict]
TIER_THRESHOLDS: list[int], TIER_MULT: list[float]

def tier_for_depth(depth: int) -> int
def scale_item(base_item: dict, tier: int) -> dict
def make_grid(w: int, h: int) -> list[list[int]]
def carve_room(grid: list[list[int]], rect: Rect) -> None
def carve_walls(grid: list[list[int]], rect: Rect) -> None
def carve_corridor(grid: list[list[int]], a: tuple, b: tuple) -> tuple
def find_door_pos(grid: list[list[int]], a_center: tuple, b_center: tuple) -> tuple
def bsp_split(rect: Rect, depth: int = 0, min_size: int = 8) -> list[Rect]
def place_room_in_leaf(leaf: Rect, padding: int = 2) -> Rect | None
def spawn_enemies(room: Room, depth: int) -> list[dict]
def spawn_items(room: Room, depth: int) -> list[dict]
def generate_level(width: int = 64, height: int = 64, depth: int = 1, seed: int | None = None) -> DungeonLevel
def level_to_dict(level: DungeonLevel) -> dict

python/generators/combat_system.py

pythonSLOTS: list[str] = ["weapon", "offhand", "body", "head", "boots", "ring"]
STAT_KEYS: list[str] = ["hp", "max_hp", "atk", "def", "speed", "magic", "xp", "level"]
BASE_STATS: dict, LEVEL_XP: list[int]

@dataclass Item:
  id: int, type: str, tier: int, slot: str
  stats: dict[str, int] = field(default_factory=dict)
  name: str = "", x: int = -1, y: int = -1
  
  display_name() -> str

@dataclass Character:
  name: str, char_type: str, stats: dict[str, int] = field(default_factory=dict)
  equipped: dict[str, Item | None] = field(default_factory=dict)
  inventory: list[Item] = field(default_factory=list)
  x: int = 0, y: int = 0, facing: str = "s"
  alive: bool = True, status_effects: list[str] = field(default_factory=list)
  
  effective_stat(key: str) -> int
  equip(item: Item) -> Item | None
  add_item(item: Item) -> bool
  level_up() -> bool

def roll_hit(atk: int, def_val: int) -> bool
def calc_damage(atk: int, def_val: int) -> int
def do_attack(attacker: Character, defender: Character) -> dict
def award_xp(player: Character, xp: int) -> bool
def item_from_dict(d: dict) -> Item
def char_to_dict(c: Character) -> dict
def enemy_from_dict(d: dict) -> Character
def get_facing(dx: int, dy: int) -> str
def manhattan(a: tuple, b: tuple) -> int
def pathfind_step(pos: tuple, target: tuple, grid: list[list[int]], max_dist: int = 20) -> tuple

DIRS_8: dict

python/generators/db_manager.py

pythonDB_PATH: Path, SQL_PATH: Path

def get_conn(path: Path | None = None) -> sqlite3.Connection
def init_db(path: Path | None = None) -> sqlite3.Connection
def row_to_dict(row: sqlite3.Row) -> dict
def rows_to_list(rows: list[sqlite3.Row]) -> list[dict]

def get_rarity(conn: sqlite3.Connection, rarity_id: int) -> dict
def roll_rarity(conn: sqlite3.Connection, min_id: int = 1, max_id: int = 3, depth: int = 1) -> dict

def get_item_type(conn: sqlite3.Connection, item_type_id: int) -> dict
def get_item_description(conn: sqlite3.Connection, item_type_id: int, rarity_id: int) -> dict
def create_item_instance(conn: sqlite3.Connection, item_type_id: int, rarity_id: int,
                         x: int = -1, y: int = -1) -> dict
def all_item_types(conn: sqlite3.Connection) -> list[dict]

def get_enemy_type(conn: sqlite3.Connection, name: str) -> dict
def all_enemy_types(conn: sqlite3.Connection) -> list[dict]
def eligible_enemies(conn: sqlite3.Connection, depth: int) -> list[dict]
def build_enemy_instance(conn: sqlite3.Connection, enemy_name: str, depth: int,
                        x: int = 0, y: int = 0) -> dict
def equip_enemy(conn: sqlite3.Connection, enemy_type_id: int, depth: int) -> dict

def roll_loot(conn: sqlite3.Connection, enemy_instance: dict, depth: int) -> list[dict]

def get_all_bindings(conn: sqlite3.Connection) -> list[dict]
def remap_binding(conn: sqlite3.Connection, action: str, primary_key: int,
                 alt_key: int | None = None) -> None

def save_player(conn: sqlite3.Connection, player_dict: dict, depth: int, seed: int) -> None
def load_player(conn: sqlite3.Connection) -> dict | None

python/generators/game_server.py

pythonclass GameState:
  player: Character, levels: dict[int, dict], current_depth: int
  level: DungeonLevel, enemies: list[dict], items_on_floor: list[Item]
  log: list[str], fog: list[list[bool]], fov_radius: int
  
  load_level(depth: int, seed: int | None = None) -> dict
  update_fov() -> None
  try_move(dx: int, dy: int) -> bool
  _drop_loot(enemy_data: dict) -> None
  _pick_items() -> None
  ai_turn() -> None
  equip_item(item_id: int) -> bool
  use_item(item_id: int) -> bool
  state_snapshot() -> dict

def run_server() -> None


UI Modules (python/)

python/ui_constants.py

pythonSW, SH = 1440, 900
TILE_BASE = 60, FPS = 60
MAP_OFF_X_BASE = 270

class Phase(Enum):
  TITLE, LOAD, LEVEL_SELECT, CONTROLS
  IDLE, SELECTED, MOVED, FORECAST
  STAT, INVENTORY, BIO, FAMILY
  LEVEL_UP, COMBAT_ANIM, ENEMY
  CHAPTER_END, SAVE, VICTORY, DEFEAT
  EXPEDITION_MENU, EXPEDITION_PREP, EXPEDITION_IN_PROGRESS, EXPEDITION_RESULTS
  RECRUITMENT, RECRUITMENT_RESULT, SUPPORT_VIEW
  TARGET_CONSUMABLE, TARGET_WARP, FORGE_MENU, CASUALTY_REPORT

C: dict[str, tuple] = {...color definitions...}
TEAM_COLOR: dict[str, tuple], TEAM_DIM: dict[str, tuple]
WEATHER_COLORS: dict[str, tuple]
DEFAULT_KEYS: dict[str, list[int]]
ACTION_LABELS: dict[str, str]
CHAPTER_IDS: list[int]
CONSUMABLE_DESCRIPTIONS: dict[str, str]
RARITY_COLORS: dict[int, tuple]

python/ui_panel.py

pythonclass Panel:
  rect: pygame.Rect, fsm: pygame.freetype.Font, fmd: pygame.freetype.Font
  flg: pygame.freetype.Font, surf: pygame.Surface
  
  begin() -> None
  txt(text: str, x: int, y: int, color: tuple | None = None, size: str = "md") -> int
  rule(y: int) -> int
  bar(x: int, y: int, w: int, h: int, pct: float, col: tuple) -> None
  blit(screen: pygame.Surface) -> None

class SpriteCache:
  assets: AssetRegistry, _fb: dict, _scaled: dict
  
  unit(unit: Unit, anim: str = "walk", frame: int = 0, tile_size: int = 48) -> pygame.Surface
  tile_surf(ter_key: str, tile_size: int = 60) -> pygame.Surface | None
  cursor(frame: int, tile_size: int = 48) -> pygame.Surface | None
  range_tile(kind: str, tile_size: int = 48) -> pygame.Surface | None
  _sc(key: str, surf: pygame.Surface, w: int, h: int) -> pygame.Surface
  _fb_(team: str, size: int) -> pygame.Surface

python/ui_sfx.py

pythonclass ChiptuneEngine:
  RATE = 44100, SIZE = -16, CHANNELS = 2
  _sounds: dict[str, pygame.mixer.Sound | None], _enabled: bool
  
  __init__() -> None
  play(name: str, vol: float = 1.0) -> None
  _make(wave: ndarray, amp: float = 0.4) -> pygame.mixer.Sound
  _build_all() -> None

SFX: ChiptuneEngine | None = None

python/ui_combat_animator.py

pythonclass CombatAnimator:
  SPRITE_SCALE = 4, PAD = 40, SLIDE_SPEED = 8, BAR_W = 180, BAR_H = 16, ANIM_FPS = 8
  
  atk: Unit, dfd: Unit, fc: dict, assets: AssetRegistry, fmd: pygame.freetype.Font, flg: pygame.freetype.Font
  atk_hp: float, dfd_hp: float, _hits: list[tuple], _state: str, done: bool, log: list[str]
  
  _advance() -> None
  update() -> None
  _apply_hit(hit_idx: int) -> None
  draw(screen: pygame.Surface, font_sm: pygame.freetype.Font) -> None
  _draw_combatant(surf: pygame.Surface, unit: Unit, x: int, team: str,
                  font_sm: pygame.freetype.Font, anim: str, flip: bool, shake: int) -> None

python/ui_expedition_panel.py (NEW)

pythonclass ExpeditionBrowser(Panel):
  expeditions: list[Expedition], selected_idx: int
  
  draw(player_level: int = 1) -> None
  select_next() -> None
  select_prev() -> None
  get_selected(player_level: int) -> Expedition | None

class ExpeditionPrep(Panel):
  selected_units: list[Unit], unit_cursor: int
  
  draw(expedition: Expedition, available_units: list[Unit]) -> None
  toggle_unit(unit: Unit) -> None
  move_cursor(delta: int, max_units: int) -> None

class ExpeditionProgress(Panel):
  draw(expedition: Expedition) -> None

class ExpeditionResults(Panel):
  scroll_offset: int
  
  draw(result: ExpeditionResult) -> None

python/ui_recruitment_panel.py (NEW)

pythonclass RecruitmentOffer(Panel):
  draw(unit: Unit, offer: dict, player_faction: str = "Elaris") -> None

class RecruitmentResult(Panel):
  draw(unit: Unit, success: bool, offer: dict) -> None

python/ui_terrain_panel.py (NEW)

pythonclass TerrainStatus(Panel):
  draw(terrain_dynamics: TerrainDynamicsSystem, cursor_x: int, cursor_y: int) -> None

python/ui_logger.py

pythondef _setup() -> logging.Logger
ILOG: logging.Logger
def _ilog(event: str, detail: str = "", level=logging.DEBUG, phase=None, caller: str = "") -> None


Tactics Mode (python/tactics_mode.py)

pythonclass TacticsGame:
  screen: pygame.Surface, clock: pygame.time.Clock
  font_sm: pygame.freetype.Font, font_md: pygame.freetype.Font, font_lg: pygame.freetype.Font
  assets: AssetRegistry, sprites: SpriteCache, save: SaveState
  chapter: int, turn: int, chapter_start_time: float
  
  # Game state
  tmap: ChapterMap, units: list[Unit], cam_x: float, cam_y: float
  cursor_x: int, cursor_y: int, cursor_blink: float
  phase: Phase, selected: Unit | None, move_tiles: set[tuple], attack_tiles: set[tuple]
  panel_unit: Unit | None, inv_cursor: int
  forecast_a: Unit | None, forecast_d: Unit | None
  level_up_msgs: list[str], level_up_timer: int
  chapter_result: str, save_cursor: int, log: list[str]
  
  # New systems
  weather_system: WeatherSystem
  supply_manager: SupplyLineManager
  expedition_system: ExpeditionSystem
  diplomacy: DiplomacySystem
  terrain_dynamics: TerrainDynamicsSystem
  combat_anim: CombatAnimator | None
  
  # Expedition state
  expedition_browser: ExpeditionBrowser | None
  expedition_prep: ExpeditionPrep | None
  expedition_progress: ExpeditionProgress | None
  expedition_results: ExpeditionResults | None
  _current_expedition: Expedition | None
  _current_expedition_result: ExpeditionResult | None
  _expedition_selected_units: list[Unit]
  
  # Recruitment state
  recruitment_panel: RecruitmentOffer
  recruitment_result_panel: RecruitmentResult
  _recruitment_unit: Unit | None
  _recruitment_offer: dict | None
  
  # Terrain state
  terrain_status_panel: TerrainStatus
  
  ────────────────────────────────────────────────────────────────────────
  CORE TACTICS METHODS
  ────────────────────────────────────────────────────────────────────────
  
  __init__(save: SaveState | None = None) -> None
  _load_chapter(chap: int) -> None
  player_units() -> list[Unit]
  enemy_units() -> list[Unit]
  unit_at(x: int, y: int) -> Unit | None
  t2s(tx: int, ty: int) -> tuple[int, int]
  s2t(sx: int, sy: int) -> tuple[int, int]
  _scroll_to(tx: int, ty: int) -> None
  
  _end_turn(team: str) -> None
  _end_player_turn() -> None
  _end_enemy_turn() -> None
  _log(msg: str) -> None
  _check_objectives() -> None
  
  _do_combat(attacker: Unit, defender: Unit, _after_enemy: bool = False) -> None
  _run_enemy_turn() -> None
  _process_next_enemy() -> None
  
  ────────────────────────────────────────────────────────────────────────
  EXPEDITION METHODS (NEW)
  ────────────────────────────────────────────────────────────────────────
  
  _setup_supply_system() -> None
  _open_expedition_browser() -> None
  _open_expedition_prep(expedition: Expedition) -> None
  _start_expedition(expedition: Expedition, units: list[Unit]) -> None
  _advance_expedition_floor() -> None
  _claim_expedition_rewards(result: ExpeditionResult) -> None
  
  ────────────────────────────────────────────────────────────────────────
  RECRUITMENT METHODS (NEW)
  ────────────────────────────────────────────────────────────────────────
  
  _check_recruitment_opportunity(unit: Unit) -> None
  _show_recruitment_offer(unit: Unit, offer: dict) -> None
  _attempt_recruitment() -> bool
  
  ────────────────────────────────────────────────────────────────────────
  TERRAIN DYNAMICS METHODS (NEW)
  ────────────────────────────────────────────────────────────────────────
  
  _destroy_wall_at(x: int, y: int) -> bool
  _start_fire(x: int, y: int) -> None
  _flood_area(x: int, y: int, radius: int = 2) -> None
  _apply_terrain_damage() -> None
  
  ────────────────────────────────────────────────────────────────────────
  INPUT & CONTROL
  ────────────────────────────────────────────────────────────────────────
  
  handle_event(ev: pygame.event.Event) -> bool
  _key(k: int) -> bool
  _key_title(k: int) -> bool
  _key_level_select(k: int) -> bool
  _key_controls(k: int) -> bool
  _key_load(k: int) -> bool
  _key_save(k: int) -> bool
  _key_inv(k: int) -> bool
  _key_support_view(k: int) -> bool
  _key_target_consumable(k: int) -> bool
  _key_target_warp(k: int) -> bool
  _key_forge_menu(k: int) -> bool
  _key_casualty_report(k: int) -> bool
  _key_expedition_menu(k: int) -> bool
  _key_expedition_prep(k: int) -> bool
  _key_expedition_progress(k: int) -> bool
  _key_recruitment(k: int) -> bool
  _key_recruitment_result(k: int) -> bool
  
  _bound(action: str, k: int) -> bool
  _confirm_at(tx: int, ty: int) -> None
  _cancel() -> None
  _open_panel(phase: Phase, condition: bool = True) -> None
  _uid_name(uid: int) -> str
  _open_stat() -> None
  _open_bio() -> None
  _open_family() -> None
  _open_inv() -> None
  _dismiss_level_up() -> None
  
  ────────────────────────────────────────────────────────────────────────
  RENDERING
  ────────────────────────────────────────────────────────────────────────
  
  draw() -> None
  _draw_map() -> None
  _build_path(start: tuple, end: tuple) -> list[tuple]
  _draw_highlights() -> None
  _draw_move_arrow(path: list[tuple], T: int) -> None
  _draw_confirm_window(dest: tuple, T: int) -> None
  _draw_units() -> None
  _draw_cursor() -> None
  _draw_left_panel() -> None
  _draw_log() -> None
  _make_centered_panel(pw: int, ph: int) -> Panel
  _draw_menu_button(rect: pygame.Rect, label: str, selected: bool, font=None) -> None
  _draw_stat(u: Unit) -> None
  _draw_bio(u: Unit) -> None
  _draw_family(u: Unit) -> None
  _draw_inventory(u: Unit) -> None
  _draw_support_view(u: Unit) -> None
  _draw_forge(u: Unit) -> None
  _draw_combat_anim() -> None
  _draw_forecast() -> None
  _draw_level_up() -> None
  _draw_chapter_end() -> None
  _draw_title() -> None
  _draw_level_select() -> None
  _draw_controls() -> None
  _draw_load() -> None
  _draw_save() -> None
  _draw_save_slots(title: str) -> None
  _draw_full_overlay(title: str, sub: str, col: tuple) -> None
  _draw_casualty_report() -> None
  _draw_expedition_menu() -> None
  _draw_expedition_prep() -> None
  _draw_expedition_progress() -> None
  _draw_expedition_results() -> None
  _draw_recruitment_offer() -> None
  _draw_recruitment_result() -> None
  _draw_terrain_status() -> None
  
  ────────────────────────────────────────────────────────────────────────
  SUPPORT & SKILL SYSTEMS (NEW)
  ────────────────────────────────────────────────────────────────────────
  
  _get_support_partners(unit: Unit) -> list[tuple[Unit, SupportTier]]
  _view_support_dialogue(unit_a: Unit, unit_b: Unit) -> None
  _activate_skill(attacker: Unit, defender: Unit, skill: LearnedSkill) -> dict
  _open_support_view() -> None
  
  ────────────────────────────────────────────────────────────────────────
  CONSUMABLES & ITEMS (NEW)
  ────────────────────────────────────────────────────────────────────────
  
  _use_consumable(item: dict, user: Unit) -> None
  _apply_consumable_spell(item: dict, target_unit: Unit, user: Unit) -> None
  _apply_warp_spell(item: dict, dest_tile: tuple, user: Unit) -> None
  _draw_durability_warning(unit: Unit, x: int, y: int) -> None
  
  ────────────────────────────────────────────────────────────────────────
  FORGE & UPGRADES (NEW)
  ────────────────────────────────────────────────────────────────────────
  
  _open_forge_menu() -> None
  _forge_weapon(weapon: dict, improvement: str, cost: int) -> bool
  
  ────────────────────────────────────────────────────────────────────────
  MAIN LOOP
  ────────────────────────────────────────────────────────────────────────
  
  run() -> None

def launch_tactics(save: SaveState | None = None) -> None
def launch_tactics_with_save(slot: int = 0) -> None


Dungeon Crawler (python/pygame_launcher.py)

pythonclass AssetCache:
  _cache: dict, _pil_available: bool
  
  _load_path(path: Path) -> pygame.Surface | None
  tile(tile_type: int, size: int = 16) -> pygame.Surface
  entity(entity_type: str, facing: str = "s", frame: int = 0, target_size: int = 28) -> pygame.Surface
  _try_load_strip(entity_type: str, facing: str, frame: int, target_size: int) -> pygame.Surface | None
  _entity_fallback(entity_type: str, size: int) -> pygame.Surface
  item_icon(item_name: str, rarity_id: int = 1, size: int = 14) -> pygame.Surface

def tile_to_screen(tx: int, ty: int, cam_x: float, cam_y: float, iso: bool, tile_px: int) -> tuple[int, int]
def screen_to_tile(sx: int, sy: int, cam_x: float, cam_y: float, iso: bool, tile_px: int) -> tuple[int, int]

class Panel:
  rect: pygame.Rect, font: pygame.freetype.Font, surf: pygame.Surface
  BG = (20, 20, 30, 210), BORDER = (80, 80, 100), TEXT = (220, 220, 220), DIM = (100, 100, 120)
  
  _background() -> None
  text(txt: str, x: int, y: int, color: tuple = None, size: int = 11) -> None
  blit_to(target: pygame.Surface) -> None

class HUDPanel(Panel): draw(state: dict) -> None
class LogPanel(Panel): draw(log_lines: list[str]) -> None

class InventoryPanel(Panel):
  assets: AssetCache, selected: int = -1, scroll_off: int = 0
  
  draw(inventory: list[dict]) -> None
  scroll(direction: int, inventory: list[dict]) -> None
  move_selection(direction: int, inventory: list[dict]) -> None
  selected_item(inventory: list[dict]) -> dict | None

class TooltipPanel(Panel): draw(item: dict) -> None
class ControlsPanel(Panel): draw() -> None

class PygameRenderer:
  screen: pygame.Surface, clock: pygame.time.Clock, font: pygame.freetype.Font
  assets: AssetCache, gs: GameState, iso: bool = False, tile_px: int = 16
  cam_x: float = 0.0, cam_y: float = 0.0, anim_tick: int = 0, anim_frame: int = 0
  show_inv: bool = False, show_controls: bool = False, sel_iid: int = -1
  hud: HUDPanel, log_panel: LogPanel, inv_panel: InventoryPanel
  tooltip: TooltipPanel, ctrl_panel: ControlsPanel
  
  run() -> None
  _smooth_camera(state: dict, dt: float) -> None
  _handle_event(event: pygame.event.Event, state: dict) -> dict | str | None
  _render(state: dict) -> None
  _draw_tiles(tiles: list, fog_grid: list) -> None
  _draw_floor_items(items: list, fog_grid: list) -> None
  _draw_enemies(enemies: list) -> None
  _draw_player(player: dict) -> None
  _draw_fog(fog_grid: list) -> None

def launch_godot() -> None
def check_assets() -> list[str]
def main() -> None


Graphics Module (python/graphics/assets.py)

pythonSPRITE_SHEET_PATHS: list[Path], TILE_SHEET_PATHS: list[Path]
SPRITE_WALK_FRAME_X: list[int], SPRITE_ATTACK_FRAME_X: list[int]
SPRITE_ROW_Y_CENTER: int, SPRITE_ROW_H: int
SPRITE_KEY_MAP: dict[str, tuple[int, int]], ANIM_FRAMES: dict[str, int]

TILE_WIDTH = 120, TILE_HEIGHT = 120, TILE_COLS = 9, TILE_ROWS = 5, TOTAL_TILES = 45
TILE_ID_RANGES: dict[str, tuple[int, int]], NAMED_TILES: dict[str, int]

class AssetRegistry:
  _sprite_sheet: pygame.Surface | None, _tile_sheet: pygame.Surface | None
  _cache: dict[str, pygame.Surface]
  
  _init_sprite_sheet(override: str | None) -> None
  _init_tile_sheet(override: str | None) -> None
  get_sprite_frame(sprite_key: str, anim: str = "walk", frame: int = 0) -> pygame.Surface | None
  get_tile(tile_id: int, scale: int = 1) -> pygame.Surface | None
  get_tile_by_name(tile_name: str, scale: int = 1) -> pygame.Surface | None
  get_cursor(frame: int = 0) -> pygame.Surface | None
  get_range_tile(kind: str = "blue_half") -> pygame.Surface | None
  get_grid_overlay(tile_size: int = 32) -> pygame.Surface | None
  get_effect(name: str = "CriticalHit", frame: int = 0) -> pygame.Surface | None
  list_sprites() -> list[str]
  list_animations() -> list[str]
  get_frame_count(anim: str) -> int
  list_tile_names() -> list[str]
  get_tile_ranges() -> dict[str, tuple[int, int]]
  clear_cache() -> None
  get_cache_stats() -> dict


Dependency Graph

CORE LAYER (python/core/)
├── units.py (Unit, Background, FamilyNode, CombatRecord, LearnedSkill, SupportTier, Supply)
├── unit_classes.py (ClassDef, growths, skills, consumables, forging)
├── combat.py (resolve_combat, build_forecast) [depends: units, unit_classes]
├── map_engine.py (ChapterMap, TerrainDef, Objective) [depends: units, combat]
├── save_state.py [depends: units, expedition, weather, logistics, diplomacy]
├── weather.py (WeatherSystem, WeatherEffect) [NEW]
├── logistics.py (Supply, SupplyDepot, SupplyLineManager) [NEW]
├── expedition.py (Expedition, ExpeditionSystem) [NEW]
├── diplomacy.py (Faction, FactionRelation, DiplomacySystem) [NEW]
└── terrain_dynamics.py (TerrainDynamicsSystem, TileState) [NEW]

GENERATOR LAYER (python/generators/) [depends: core]
├── dungeon_generator.py (DungeonLevel, Room, Rect)
├── combat_system.py (Item, Character)
├── db_manager.py (database operations)
└── game_server.py (GameState)

GRAPHICS LAYER (python/graphics/) [depends: core]
└── assets.py (AssetRegistry)

UI LAYER (python/) [depends: core, generators, graphics]
├── ui_constants.py (Phase enum, colors, keys)
├── ui_panel.py (Panel, SpriteCache)
├── ui_sfx.py (ChiptuneEngine)
├── ui_combat_animator.py (CombatAnimator)
├── ui_expedition_panel.py (ExpeditionBrowser, Prep, Progress, Results) [NEW]
├── ui_recruitment_panel.py (RecruitmentOffer, Result) [NEW]
├── ui_terrain_panel.py (TerrainStatus) [NEW]
├── ui_logger.py (logging)
└── tactics_mode.py (TacticsGame) [depends: all above]

ENTRY POINTS
├── python/pygame_launcher.py (PygameRenderer, dungeon crawler)
└── python/tactics_mode.py::launch_tactics() (TacticsGame, tactics RPG)


Call Tree: Complete Execution Paths

Entry: Tactics Mode (python/tactics_mode.py::launch_tactics())

tactics_mode.py::launch_tactics(save: SaveState | None = None)
└── TacticsGame(save: SaveState | None = None).__init__()
    ├── pygame.init(), pygame.freetype.init()
    ├── ChiptuneEngine() → ui_sfx.py::ChiptuneEngine()
    ├── AssetRegistry() → graphics/assets.py::AssetRegistry.__init__()
    │   ├── _init_sprite_sheet(override: str | None)
    │   └── _init_tile_sheet(override: str | None)
    ├── SpriteCache(assets: AssetRegistry) → ui_panel.py::SpriteCache.__init__()
    ├── SaveState() | SaveState.load(slot: int)
    ├── WeatherSystem(initial_weather: WeatherType) → core/weather.py
    ├── SupplyLineManager() → core/logistics.py
    │   └── _setup_supply_system()
    │       └── add_depot(depot: SupplyDepot)
    ├── ExpeditionSystem() → core/expedition.py
    │   └── _setup_expeditions()
    ├── DiplomacySystem() → core/diplomacy.py
    │   └── _setup_relations()
    ├── TerrainDynamicsSystem(width: int, height: int) → core/terrain_dynamics.py
    │   └── init_from_map(base_grid: list[list[str]])
    ├── ExpeditionBrowser(rect, fsm, fmd, flg, expeditions) → ui_expedition_panel.py
    ├── ExpeditionPrep(rect, fsm, fmd, flg) → ui_expedition_panel.py
    ├── RecruitmentOffer(rect, fsm, fmd, flg) → ui_recruitment_panel.py
    ├── RecruitmentResult(rect, fsm, fmd, flg) → ui_recruitment_panel.py
    ├── TerrainStatus(rect, fsm, fmd, flg) → ui_terrain_panel.py
    └── _load_chapter(chap: int)
        ├── build_chapter(chapter_id: int) → core/map_engine.py
        ├── make_player_roster() → core/units.py
        ├── make_enemy_roster(chapter: int) → core/units.py
        └── terrain_dynamics.init_from_map(tmap.grid)

    └── TacticsGame.run() [main loop]
        ├── handle_event(ev: pygame.event.Event) -> bool
        │   └── _key(k: int) -> bool [dispatcher]
        │       ├── [EXPEDITION_MENU] _key_expedition_menu(k: int)
        │       │   ├── expedition_browser.select_next() | select_prev()
        │       │   ├── _open_expedition_prep(expedition)
        │       │   └── _open_expedition_browser()
        │       ├── [EXPEDITION_PREP] _key_expedition_prep(k: int)
        │       │   ├── expedition_prep.move_cursor(delta, len(available))
        │       │   ├── expedition_prep.toggle_unit(unit)
        │       │   └── _start_expedition(expedition, selected_units)
        │       │       └── expedition_system.start_expedition(exp, units) → core/expedition.py
        │       ├── [EXPEDITION_IN_PROGRESS] _key_expedition_progress(k: int)
        │       │   └── _advance_expedition_floor()
        │       │       └── expedition_system.advance_expedition_floor() → core/expedition.py
        │       │           ├── _simulate_floor_combat(floor_num: int)
        │       │           └── complete_expedition(expedition) → returns ExpeditionResult
        │       │               └── _claim_expedition_rewards(result)
        │       ├── [RECRUITMENT] _key_recruitment(k: int)
        │       │   └── _attempt_recruitment() -> bool
        │       │       └── diplomacy.attempt_recruitment(unit, offer) → core/diplomacy.py
        │       │           └── unit.team = "player"
        │       ├── [RECRUITMENT_RESULT] _key_recruitment_result(k: int)
        │       │   └── phase = IDLE
        │       ├── [SUPPORT_VIEW] _key_support_view(k: int)
        │       │   └── _view_support_dialogue(unit_a, unit_b)
        │       ├── [TARGET_CONSUMABLE] _key_target_consumable(k: int)
        │       │   └── _apply_consumable_spell(item, target_unit, user)
        │       ├── [TARGET_WARP] _key_target_warp(k: int)
        │       │   └── _apply_warp_spell(item, dest_tile, user)
        │       ├── [FORGE_MENU] _key_forge_menu(k: int)
        │       │   └── _forge_weapon(weapon, improvement, cost) -> bool
        │       ├── [CASUALTY_REPORT] _key_casualty_report(k: int)
        │       │   └── phase = prior_phase
        │       ├── [IDLE/SELECTED/etc.] default handlers
        │       │   ├── _confirm_at(tx, ty)
        │       │   │   ├── unit_at(tx, ty) -> Unit | None
        │       │   │   ├── tmap.reachable(u, all_units) -> set[tuple]
        │       │   │   ├── tmap.attack_range_from(tiles, rng_min, rng_max, exclude) -> set[tuple]
        │       │   │   └── _do_combat(attacker, defender, _after_enemy=False)
        │       │   │       ├── build_forecast(attacker, defender, terrain_def, terrain_avo, weather_mods) → core/combat.py
        │       │   │       ├── CombatAnimator(attacker, defender, forecast, assets, ...) → ui_combat_animator.py
        │       │   │       └── _on_done() [async callback]
        │       │   │           ├── resolve_combat(attacker, defender, terrain_def, terrain_avo, chapter, weather_effect) → core/combat.py
        │       │   │           │   ├── _roll_strike(atk, dfd, hit%, dmg, crit%, chapter, log) [1-4 times]
        │       │   │           │   ├── attacker.record_combat(defender, chapter, True, a_dmg, d_dmg, result) → core/units.py
        │       │   │           │   └── defender.record_combat(attacker, chapter, False, d_dmg, a_dmg, result)
        │       │   │           ├── apply_exp(attacker, exp_amount) → core/combat.py
        │       │   │           │   └── attacker.gain_exp(amount) → core/units.py
        │       │   │           └── _check_recruitment_opportunity(defender)
        │       │   │               └── _show_recruitment_offer(unit, offer)
        │       │   └── _cancel()
        │       └── Hotkeys (E, R, O, P, etc.)
        │           ├── [E] _open_expedition_browser()
        │           ├── [O] _start_fire(cursor_x, cursor_y)
        │           │   └── terrain_dynamics.start_fire(x, y, duration=3) → core/terrain_dynamics.py
        │           ├── [P] _flood_area(cursor_x, cursor_y, radius=2)
        │           │   └── terrain_dynamics.flood_area(center_x, center_y, radius) → core/terrain_dynamics.py
        │           └── [R] resupply from depot
        │               └── supply_manager.get_nearest_depot(x, y, faction) → core/logistics.py
        │
        ├── _process_next_enemy() [if phase == ENEMY]
        │   ├── tmap.reachable(e, all_units)
        │   ├── _apply_terrain_damage()
        │   │   └── terrain_dynamics.check_tile_damage(unit) → core/terrain_dynamics.py
        │   └── _do_combat(e, best_target, _after_enemy=True)
        │
        └── draw()
            ├── _draw_map()
            │   ├── tmap.ter(tx, ty) → core/map_engine.py
            │   ├── terrain_dynamics.get_terrain_display(tx, ty) → core/terrain_dynamics.py
            │   └── [render terrain with hazards: fire, flooded, etc.]
            ├── _draw_highlights()
            │   ├── _draw_move_arrow(path: list[tuple], T: int)
            │   └── _draw_confirm_window(dest: tuple, T: int)
            ├── _draw_units()
            │   └── sprites.unit(u, anim, frame, tile_size) → ui_panel.py::SpriteCache
            ├── _draw_cursor()
            │   └── sprites.cursor(frame, tile_size) → ui_panel.py::SpriteCache
            ├── _draw_left_panel()
            │   └── Panel.txt(), rule(), bar() [display turn, weather, unit info, objectives]
            ├── _draw_log() [display log messages]
            ├── [OVERLAY RENDERING - phase-dependent]
            │   ├── Phase.STAT → _draw_stat(u) [show unit stats + skills]
            │   ├── Phase.INVENTORY → _draw_inventory(u) [show inventory + durability]
            │   ├── Phase.BIO → _draw_bio(u)
            │   ├── Phase.FAMILY → _draw_family(u)
            │   ├── Phase.SUPPORT_VIEW → _draw_support_view(u) [show bonds, list partners]
            │   ├── Phase.FORGE_MENU → _draw_forge(u) [show weapon improvements]
            │   ├── Phase.FORECAST → _draw_forecast()
            │   │   ├── Panel.txt(), bar() [display hit%, dmg, crit%]
            │   │   ├── build_forecast(forecast_a, forecast_d, ...) [already called]
            │   │   └── weather.get_effect() → core/weather.py [show weather modifiers]
            │   ├── Phase.COMBAT_ANIM → _draw_combat_anim()
            │   │   ├── combat_anim.update() → ui_combat_animator.py
            │   │   │   └── _apply_hit(hit_idx)
            │   │   │       └── SFX.play(name, vol) → ui_sfx.py
            │   │   └── combat_anim.draw(screen, font_sm)
            │   │       └── _draw_combatant(surf, unit, x, team, font_sm, anim, flip, shake)
            │   ├── Phase.LEVEL_UP → _draw_level_up()
            │   ├── Phase.CHAPTER_END → _draw_chapter_end()
            │   ├── Phase.CASUALTY_REPORT → _draw_casualty_report()
            │   ├── Phase.EXPEDITION_MENU → _draw_expedition_menu()
            │   │   └── expedition_browser.draw(player_level)
            │   ├── Phase.EXPEDITION_PREP → _draw_expedition_prep()
            │   │   └── expedition_prep.draw(expedition, available_units)
            │   ├── Phase.EXPEDITION_IN_PROGRESS → _draw_expedition_progress()
            │   │   └── expedition_progress.draw(expedition)
            │   ├── Phase.EXPEDITION_RESULTS → _draw_expedition_results()
            │   │   └── expedition_results.draw(result)
            │   ├── Phase.RECRUITMENT → _draw_recruitment_offer()
            │   │   └── recruitment_panel.draw(unit, offer, player_faction)
            │   ├── Phase.RECRUITMENT_RESULT → _draw_recruitment_result()
            │   │   └── recruitment_result_panel.draw(unit, success, offer)
            │   ├── Phase.VICTORY → _draw_full_overlay("VICTORY", "The throne is yours!", C["gold"])
            │   └── Phase.DEFEAT → _draw_full_overlay("DEFEAT", "Your lord has fallen.", C["red"])
            │
            └── _draw_terrain_status()
                └── terrain_status_panel.draw(terrain_dynamics, cursor_x, cursor_y)

Entry: Dungeon Crawler (python/pygame_launcher.py::main())

pygame_launcher.main()
├── check_assets() -> list[str]
├── init_db(db_override: Path | None) → generators/db_manager.py
│   └── get_conn(path) → sqlite3.Connection
├── GameState() → generators/game_server.py
│   └── load_level(depth: int, seed: int | None)
│       ├── generate_level(64, 64, depth, seed) → generators/dungeon_generator.py
│       │   ├── make_grid(w, h) -> list[list[int]]
│       │   ├── bsp_split(rect, depth=0, min_size=8) -> list[Rect]
│       │   ├── place_room_in_leaf(leaf, padding=2) -> Rect | None
│       │   ├── carve_room(grid, rect), carve_walls(grid, rect)
│       │   ├── spawn_enemies(room, depth) -> list[dict]
│       │   └── spawn_items(room, depth) -> list[dict]
│       └── level_to_dict(level) -> dict
├── PygameRenderer(gs: GameState) → pygame_launcher.py
│   ├── pygame.init(), pygame.display.set_mode()
│   ├── AssetCache() → pygame_launcher.py
│   │   ├── _load_path(path) -> pygame.Surface | None
│   │   ├── _try_load_strip(entity_type, facing, frame, target_size) -> pygame.Surface | None
│   │   └── _entity_fallback(entity_type, size) -> pygame.Surface
│   ├── HUDPanel(rect, font), LogPanel(rect, font), InventoryPanel(assets)
│   ├── TooltipPanel(rect, font), ControlsPanel(rect, font)
│   └── PygameRenderer.run() [main loop]
│       ├── event loop:
│       │   ├── pygame.event.get()
│       │   └── _handle_event(event, state) -> dict | str | None
│       │       ├── try_move(dx: int, dy: int) -> bool
│       │       │   ├── update_fov()
│       │       │   ├── ai_turn()
│       │       │   └── state_snapshot() -> dict
│       │       ├── equip_item(item_id: int) -> bool
│       │       └── use_item(item_id: int) -> bool
│       ├── _smooth_camera(state, dt)
│       └── _render(state)
│           ├── _draw_tiles(tiles_data, fog_grid)
│           ├── _draw_floor_items(floor_items, fog_grid)
│           ├── _draw_enemies(enemies)
│           ├── _draw_player(player_data)
│           ├── _draw_fog(fog_grid)
│           ├── hud.draw(state) -> HUDPanel
│           ├── log_panel.draw(log_lines) -> LogPanel
│           ├── inv_panel.draw(inventory) -> InventoryPanel
│           │   └── scroll(direction, inventory) | move_selection(direction, inventory)
│           ├── tooltip.draw(item) -> TooltipPanel
│           └── ctrl_panel.draw() -> ControlsPanel


System Integration: Data Flow Diagrams

Expedition Flow

tactics_mode.py::_open_expedition_browser()
  ↓ [display] expedition_browser.draw(player_level)
  ↓ [user selects]
tactics_mode.py::_open_expedition_prep(expedition)
  ↓ [display] expedition_prep.draw(expedition, available_units)
  ↓ [user toggles units]
tactics_mode.py::_start_expedition(expedition, units)
  ↓ expedition_system.start_expedition(expedition, units) → core/expedition.py
  ↓ [phase = EXPEDITION_IN_PROGRESS]
tactics_mode.py::_advance_expedition_floor()
  ↓ expedition_system.advance_expedition_floor() → core/expedition.py
    ├── _simulate_floor_combat(floor_num)
    └── if (current_floor >= dungeon_depth): complete_expedition(exp)
        ↓ generate_rewards() → core/expedition.py
        ↓ returns ExpeditionResult
  ↓ [phase = EXPEDITION_RESULTS]
tactics_mode.py::_claim_expedition_rewards(result)
  ├── add items to roster[0].inventory
  ├── save.forge_materials += result.total_gold
  └── unit.supply.amount += share of result.total_supplies

Recruitment Flow

tactics_mode.py::_do_combat(attacker, defender, _after_enemy)
  ├── resolve_combat(attacker, defender, ...)
  │   └── defender.is_alive = False
  └── _on_done() [async callback]
      └── _check_recruitment_opportunity(defender)
          ↓ diplomacy.can_recruit_unit(unit) → core/diplomacy.py
            [if True]
            ↓ create_recruitment_offer(unit, recruit_bonus) → core/diplomacy.py
            ↓ _show_recruitment_offer(unit, offer)
              ↓ [phase = RECRUITMENT]
              ↓ [display] recruitment_panel.draw(unit, offer, player_faction)
              ↓ [user confirm/cancel]
              ↓ _key_recruitment(k)
                ↓ _attempt_recruitment()
                  ↓ diplomacy.attempt_recruitment(unit, offer) → core/diplomacy.py
                    [if success]
                    ├── unit.team = "player"
                    ├── unit.hp = max(1, unit.max_hp // 3)
                    ├── unit.status = None
                    └── roster.append(unit)
                  ↓ phase = RECRUITMENT_RESULT
                  ↓ [display] recruitment_result_panel.draw(unit, success, offer)

Terrain Dynamics Flow

tactics_mode.py::_key(k)
  ├── [O] _start_fire(cursor_x, cursor_y)
  │   └── terrain_dynamics.start_fire(x, y, duration=3) → core/terrain_dynamics.py
  │       └── tiles[(x,y)].current_state = BURNING
  └── [P] _flood_area(cursor_x, cursor_y, radius=2)
      └── terrain_dynamics.flood_area(center_x, center_y, radius) → core/terrain_dynamics.py
          └── tiles[(x,y)].current_state = FLOODED

tactics_mode.py::_end_turn("enemy")
  ├── terrain_dynamics.advance_turn() → core/terrain_dynamics.py
  │   └── for tile in tiles: if BURNING: fire_turns -= 1
  └── terrain_dynamics.spread_fire() → core/terrain_dynamics.py
      └── for burning_tile in tiles: spawn new BURNING to neighbors

tactics_mode.py::_process_next_enemy()
  └── _apply_terrain_damage()
      ├── for unit in units:
      │   ├── dmg = terrain_dynamics.check_tile_damage(unit) → core/terrain_dynamics.py
      │   └── unit.hp -= dmg
      └── terrain_dynamics.spread_fire()

tactics_mode.py::_draw_map()
  └── for (tx, ty) in tmap:
      ├── ter_display, col = terrain_dynamics.get_terrain_display(tx, ty) → core/terrain_dynamics.py
      └── [render tile with hazard color/effect]

Weather System Flow

core/combat.py::build_forecast(attacker, defender, def_terrain_def, def_terrain_avo, weather_effect)
  ├── weather_hit = weather_effect.get("hit", 0)
  ├── weather_avoid = weather_effect.get("avoid", 0)
  ├── weather_str = weather_effect.get("str", 0)
  ├── weather_def = weather_effect.get("def", 0)
  └── atk_hit = attacker.hit_rate() + weather_hit + ... [apply modifiers]

tactics_mode.py::_end_turn(team="enemy")
  └── weather_system.advance_turn() → core/weather.py
      ├── turn_count += 1
      ├── turns_remaining -= 1
      └── if turns_remaining <= 0: _change_weather()

tactics_mode.py::_draw_left_panel()
  └── weather = weather_system.get_effect() → core/weather.py
      └── Panel.txt(f"Weather: {weather.description}", ..., WEATHER_COLORS[...])

tactics_mode.py::_draw_forecast()
  └── weather = weather_system.get_effect()
      └── Panel.txt(f"Weather: {weather.description}", ...)
          Panel.txt(f"  Hit {weather.hit_modifier:+d}%", ...)

Supply System Flow

tactics_mode.py::_setup_supply_system()
  ├── supply_manager.add_depot(SupplyDepot(x=2, y=6, faction="player"))
  └── supply_manager.add_depot(SupplyDepot(x=15, y=3, faction="enemy"))

tactics_mode.py::_end_turn(team="enemy")
  └── supply_manager.resupply_all_units(units) → core/logistics.py
      ├── for unit in units:
      │   ├── depot = get_nearest_depot(unit.x, unit.y, unit.team)
      │   ├── if distance <= 3:
      │   │   └── depot.resupply_unit(unit) → core/logistics.py
      │   │       └── unit.supply.amount += given
      │   └── unit.hp += unit.max_hp // 10
      └── [log resupply]

tactics_mode.py::_do_combat(attacker, defender)
  ├── atk_supply = supply_manager.apply_supply_penalties(attacker) → core/logistics.py
  │   └── [calculate stat penalties based on supply.amount/max_amount]
  ├── if atk_supply.get("can_attack") == False:
  │   └── _log(f"{attacker.name} has no supplies — cannot attack!")
  └── [after resolve_combat]
      └── attacker.supply.consume(2) → core/logistics.py

tactics_mode.py::_draw_left_panel()
  ├── supply_pct = u.supply.amount / u.supply.max_amount
  ├── col = C["green"] if supply_pct > 0.5 else C["gold"] if supply_pct > 0.25 else C["red"]
  └── Panel.txt(f"Supply: {u.supply.amount}/{u.supply.max_amount}", ..., col)


Save/Load Serialization

SaveState.save(slot: int = 0)
├── data = {
│   "slot": slot,
│   "chapter": self.chapter,
│   "turn": self.turn,
│   "play_time": self.play_time,
│   "permadeath_enabled": self.permadeath_enabled,
│   "casualties": self.casualties,
│   "forge_materials": self.forge_materials,
│   "forged_weapons": self.forged_weapons,
│   "expeditions": self.expeditions_system.to_dict() → core/expedition.py,
│   "weather": self.weather_state,
│   "supply": self.supply_state,
│   "diplomacy": self.diplomacy_state,
│   "roster": [_unit_to_dict(u) for u in self.roster] → core/units.py,
│ }
└── path.write_text(json.dumps(data, indent=2))

SaveState.load(slot: int = 0) -> SaveState
├── data = json.loads(path.read_text())
├── s = SaveState()
├── s.chapter = data["chapter"]
├── s.turn = data["turn"]
├── s.expeditions_system = ExpeditionSystem.from_dict(data.get("expeditions", {})) → core/expedition.py
├── s.weather_system = WeatherSystem.from_dict(data.get("weather", {})) → core/weather.py
├── s.roster = [_unit_from_dict(u) for u in data["roster"]] → core/units.py
└── return s


Phase State Transitions

IDLE
├─ [confirm] → SELECTED (select unit)
│   ├─ [confirm] → MOVED (move unit)
│   │   ├─ [confirm] → FORECAST (attack preview)
│   │   │   ├─ [confirm] → COMBAT_ANIM → IDLE
│   │   │   └─ [cancel] → MOVED
│   │   ├─ [cancel] → SELECTED
│   │   └─ [I] → INVENTORY
│   ├─ [Tab] → STAT
│   ├─ [I] → INVENTORY
│   ├─ [B] → BIO
│   ├─ [F] → FAMILY
│   ├─ [S] → SUPPORT_VIEW
│   ├─ [F] → FORGE_MENU
│   ├─ [E] → EXPEDITION_MENU
│   └─ [cancel] → IDLE
├─ EXPEDITION_MENU
│   ├─ [up/down] (select expedition)
│   ├─ [confirm] → EXPEDITION_PREP
│   │   ├─ [up/down] (select units)
│   │   ├─ [space] (toggle unit)
│   │   ├─ [confirm] → EXPEDITION_IN_PROGRESS
│   │   │   ├─ [confirm] → advance floor
│   │   │   │   └─ (all floors done) → EXPEDITION_RESULTS
│   │   │   │       └─ [confirm] → IDLE
│   │   │   └─ [cancel] → abort expedition → IDLE
│   │   └─ [cancel] → EXPEDITION_MENU
│   └─ [cancel] → IDLE
├─ RECRUITMENT [triggered by weakened enemy]
│   ├─ [confirm] → RECRUITMENT_RESULT
│   │   └─ [confirm] → IDLE
│   └─ [cancel] → IDLE
└─ [TURN_END] → ENEMY → (all enemies done) → IDLE

[COMBAT_ANIM] → _on_done() → check_objectives() → (victory/defeat) → CHAPTER_END


Quick Reference: New System Hotkeys

KeyFunctionPhaseFileEOpen expedition browserIDLEtactics_mode.pyOStart fire (terrain)IDLEtactics_mode.pyPFlood area (terrain)IDLEtactics_mode.pyRResupply from depotIDLEtactics_mode.pySpaceToggle unit in prepEXPEDITION_PREPtactics_mode.pySView support relationshipsSELECTEDtactics_mode.pyFOpen forge menuSELECTEDtactics_mode.pyTabShow unit stats (+ skills)IDLEtactics_mode.py


End of Architecture Reference