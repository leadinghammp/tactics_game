Architecture
Multi-layered game system with shared core engine, dual frontend implementations (Pygame dungeon crawler + Godot tactics RPG).
Core Modules (python/core/)
units.py
@dataclass Unit:
  uid: int
  name: str
  unit_class: str
  team: str
  x: int
  y: int
  level: int
  hp: int
  max_hp: int
  strength: int
  magic: int
  skill: int
  speed: int
  luck: int
  defence: int
  resistance: int
  exp: int = 0
  is_alive: bool = True
  moved: bool = False
  attacked: bool = False
  background: Optional[Background] = None
  family: FamilyNode = field(default_factory=...)
  combat_history: list[CombatRecord] = field(default_factory=list)
  support_points: dict[int, int] = field(default_factory=dict)
  weapon_ranks: dict[str, str] = field(default_factory=dict)
  inventory: list[dict] = field(default_factory=list)
  equipped: int = 0
  status: Optional[str] = None
  passive_used: dict[str, bool] = field(default_factory=dict)

  @property weapon() -> Optional[dict]
  @property is_done() -> bool
  def effective_atk() -> int
  def effective_def(physical=True) -> int
  def hit_rate() -> int
  def avoid() -> int
  def crit_rate() -> int
  def crit_avoid() -> int
  def can_double(target: Unit) -> bool
  def gain_exp(amount: int) -> list[str]
  def record_combat(opp: Unit, chapter: int, attacker: bool, dmg_dealt: int, dmg_taken: int, result: str)
  def kills() -> int
  def losses() -> int
  def rivals() -> list[str]
  def bio_lines() -> list[str]

def make_player_roster() -> list[Unit]
def make_enemy_roster(chapter: int) -> list[Unit]
unit_classes.py
@dataclass ClassDef:
  name: str
  sprite_key: str
  weapon_types: list[WeaponType]
  movement: int
  terrain: TerrainAffinity
  can_promote: bool
  promote_to: Optional[str]
  hp_cap: int = 60
  str_cap: int = 25
  mag_cap: int = 15
  skl_cap: int = 25
  spd_cap: int = 25
  lck_cap: int = 30
  def_cap: int = 25
  res_cap: int = 25
  trait: str = ""
  passive: dict = field(default_factory=dict)

CLASSES: dict[str, ClassDef]
CLASS_GROWTHS: dict[str, dict[str, int]]
combat.py
def weapon_triangle_bonus(atk_type: str, def_type: str) -> int

def build_forecast(attacker: Unit, defender: Unit, def_terrain_def: int = 0, def_terrain_avo: int = 0) -> dict:
  # Returns: {"hit": int, "dmg": int, "crit": int, "dbl": bool, "counter": dict, "can_counter": bool}

def _roll_strike(atk: Unit, dfd: Unit, forecast_hit: int, forecast_dmg: int, forecast_crit: int, chapter: int, result_log: list[str]) -> tuple[int, bool]:
  # Returns: (damage_dealt, target_alive)

def resolve_combat(attacker: Unit, defender: Unit, def_terrain_def: int, def_terrain_avo: int, chapter: int) -> dict:
  # Returns: {"log": list[str], "exp_attacker": int, "exp_defender": int, "attacker_alive": bool, "defender_alive": bool}

def apply_exp(unit: Unit, amount: int) -> list[str]
map_engine.py
@dataclass TerrainDef:
  name: str
  tile_id: int
  passable_foot: bool = True
  passable_mount: bool = True
  move_cost_foot: int = 1
  move_cost_mount: int = 1
  def_bonus: int = 0
  avo_bonus: int = 0
  heal_pct: int = 0
  is_capture: bool = False
  blocks_los: bool = False
  is_chest: bool = False
  is_door: bool = False

TERRAIN: dict[str, TerrainDef]
TILE_COLORS: dict[str, tuple]

@dataclass Objective:
  kind: str  # "capture" | "rout" | "seize" | "survive" | "protect"
  target: object
  label: str

@dataclass ChapterMap:
  width: int
  height: int
  grid: list[list[str]]
  name: str
  bgm: str = ""
  chests: dict[tuple, dict] = field(default_factory=dict)
  objectives: list[Objective] = field(default_factory=list)
  capture_tiles: list[tuple] = field(default_factory=list)

  def ter(x: int, y: int) -> TerrainDef
  def in_bounds(x: int, y: int) -> bool
  def reachable(unit: Unit, all_units: list[Unit]) -> set[tuple]:
    # BFS pathfinding, returns all reachable tiles within movement budget
  def attack_range_from(tiles: set[tuple], rng_min: int, rng_max: int, exclude: set[tuple]) -> set[tuple]
  def check_objectives(player_units: list[Unit], enemy_units: list[Unit]) -> Optional[str]:
    # Returns "victory" | "defeat" | None

def build_chapter(chapter_id: int) -> ChapterMap

def _ch1() -> ChapterMap  # Chapter 1: The Tide Turns
def _ch2() -> ChapterMap  # Chapter 2: A Kingdom's Shadow
def _ch3() -> ChapterMap  # Chapter 3: The Sunken Pass
def _ch4() -> ChapterMap  # Chapter 4: Embers of Ostwall
def _ch5() -> ChapterMap  # Chapter 5: The Frozen Vale
save_state.py
class SaveState:
  slot: int
  chapter: int
  turn: int
  roster: list[Unit]
  play_time: int  # seconds

  def save(slot: int = 0)
  @classmethod
  def load(cls, slot: int = 0) -> Optional[SaveState]
  @classmethod
  def list_saves(cls) -> list[dict]
  def chapter_complete(next_chapter: int)

def _unit_to_dict(u: Unit) -> dict
def _unit_from_dict(d: dict) -> Unit
Generator Backend (python/generators/)
dungeon_generator.py
TILE_EMPTY = 0
TILE_FLOOR = 1
TILE_WALL = 2
TILE_DOOR = 3
TILE_STAIRS = 4
TILE_CHEST = 5

@dataclass Rect:
  x: int
  y: int
  w: int
  h: int
  def center() -> (int, int)
  def intersects(o: Rect) -> bool
  def shrink(n: int) -> Rect

@dataclass Room:
  rect: Rect
  connections: list[int] = field(default_factory=list)
  enemies: list[dict] = field(default_factory=list)
  items: list[dict] = field(default_factory=list)
  visited: bool = False
  room_id: int = 0

@dataclass DungeonLevel:
  width: int
  height: int
  tiles: list[list[int]]
  rooms: list[Room]
  player_start: tuple[int, int]
  stairs_pos: tuple[int, int]
  doors: list[tuple[int, int]]
  depth: int

ENEMY_TYPES: dict[str, dict]
ITEM_TABLE: dict[str, dict]
TIER_THRESHOLDS: list[int]
TIER_MULT: list[float]

def tier_for_depth(depth: int) -> int
def scale_item(base_item: dict, tier: int) -> dict
def make_grid(w: int, h: int) -> list[list[int]]
def carve_room(grid: list[list[int]], rect: Rect)
def carve_walls(grid: list[list[int]], rect: Rect)
def carve_corridor(grid: list[list[int]], a: tuple, b: tuple) -> tuple
def find_door_pos(grid: list[list[int]], a_center: tuple, b_center: tuple) -> tuple
def bsp_split(rect: Rect, depth: int = 0, min_size: int = 8) -> list[Rect]
def place_room_in_leaf(leaf: Rect, padding: int = 2) -> Optional[Rect]
def spawn_enemies(room: Room, depth: int) -> list[dict]
def spawn_items(room: Room, depth: int) -> list[dict]
def generate_level(width: int = 64, height: int = 64, depth: int = 1, seed: Optional[int] = None) -> DungeonLevel
def level_to_dict(level: DungeonLevel) -> dict
combat_system.py
SLOTS = ["weapon", "offhand", "body", "head", "boots", "ring"]
STAT_KEYS = ["hp", "max_hp", "atk", "def", "speed", "magic", "xp", "level"]
BASE_STATS = {...}
LEVEL_XP = [0, 10, 25, 50, 90, 150, 240, 360, 500, 700, 1000]

@dataclass Item:
  id: int
  type: str
  tier: int
  slot: str
  stats: dict[str, int] = field(default_factory=dict)
  name: str = ""
  x: int = -1
  y: int = -1
  def display_name() -> str

@dataclass Character:
  name: str
  char_type: str
  stats: dict[str, int] = field(default_factory=...)
  equipped: dict[str, Optional[Item]] = field(default_factory=...)
  inventory: list[Item] = field(default_factory=list)
  x: int = 0
  y: int = 0
  facing: str = "s"
  alive: bool = True
  status_effects: list[str] = field(default_factory=list)

  def effective_stat(key: str) -> int
  def equip(item: Item) -> Optional[Item]
  def add_item(item: Item) -> bool
  def level_up() -> bool

def roll_hit(atk: int, def_val: int) -> bool
def calc_damage(atk: int, def_val: int) -> int
def do_attack(attacker: Character, defender: Character) -> dict:
  # Returns: {"hit": bool, "dmg": int, "crit": bool}

def award_xp(player: Character, xp: int) -> bool
def item_from_dict(d: dict) -> Item
def char_to_dict(c: Character) -> dict
def enemy_from_dict(d: dict) -> Character
def get_facing(dx: int, dy: int) -> str
def manhattan(a: tuple, b: tuple) -> int
def pathfind_step(pos: tuple, target: tuple, grid: list[list[int]], max_dist: int = 20) -> tuple

DIRS_8 = {...}
db_manager.py
DB_PATH = Path(...) / "godot" / "assets" / "dungeon.db"
SQL_PATH = Path(...) / "godot" / "assets" / "dungeon.sql"

def get_conn(path: Optional[Path] = None) -> sqlite3.Connection
def init_db(path: Optional[Path] = None) -> sqlite3.Connection
def row_to_dict(row: sqlite3.Row) -> dict
def rows_to_list(rows: list[sqlite3.Row]) -> list[dict]

def get_rarity(conn: sqlite3.Connection, rarity_id: int) -> dict
def roll_rarity(conn: sqlite3.Connection, min_id: int = 1, max_id: int = 3, depth: int = 1) -> dict

def get_item_type(conn: sqlite3.Connection, item_type_id: int) -> dict
def get_item_description(conn: sqlite3.Connection, item_type_id: int, rarity_id: int) -> dict
def create_item_instance(conn: sqlite3.Connection, item_type_id: int, rarity_id: int, x: int = -1, y: int = -1) -> dict
def all_item_types(conn: sqlite3.Connection) -> list[dict]

def get_enemy_type(conn: sqlite3.Connection, name: str) -> dict
def all_enemy_types(conn: sqlite3.Connection) -> list[dict]
def eligible_enemies(conn: sqlite3.Connection, depth: int) -> list[dict]
def build_enemy_instance(conn: sqlite3.Connection, enemy_name: str, depth: int, x: int = 0, y: int = 0) -> dict
def equip_enemy(conn: sqlite3.Connection, enemy_type_id: int, depth: int) -> dict

def roll_loot(conn: sqlite3.Connection, enemy_instance: dict, depth: int) -> list[dict]

def get_all_bindings(conn: sqlite3.Connection) -> list[dict]
def remap_binding(conn: sqlite3.Connection, action: str, primary_key: int, alt_key: Optional[int] = None)

def save_player(conn: sqlite3.Connection, player_dict: dict, depth: int, seed: int)
def load_player(conn: sqlite3.Connection) -> Optional[dict]
game_server.py
class GameState:
  player: Character
  levels: dict[int, dict]
  current_depth: int
  level: DungeonLevel
  enemies: list[dict]
  items_on_floor: list[Item]
  log: list[str]
  fog: list[list[bool]]
  fov_radius: int

  def load_level(depth: int, seed: Optional[int] = None) -> dict
  def update_fov()
  def try_move(dx: int, dy: int) -> bool
  def _drop_loot(enemy_data: dict)
  def _pick_items()
  def ai_turn()
  def equip_item(item_id: int) -> bool
  def use_item(item_id: int) -> bool
  def state_snapshot() -> dict

def run_server()
Frontend 1: Pygame Dungeon Crawler
pygame_launcher.py
SCREEN_W, SCREEN_H = 1280, 720
TILE_PX = 16
ISO_X, ISO_Y = 16, 8
FPS = 60

RARITY_COLORS: dict[int, tuple]
TILE_FALLBACK_COLORS: dict[int, tuple]
MOVE_KEYS: dict[int, tuple]
SLOT_ORDER: list[str]

class AssetCache:
  _cache: dict
  _pil_available: bool

  def _load_path(path: Path) -> Optional[pygame.Surface]
  def tile(tile_type: int, size: int = TILE_PX) -> pygame.Surface
  def entity(entity_type: str, facing: str = "s", frame: int = 0, target_size: int = 28) -> pygame.Surface
  def _try_load_strip(entity_type: str, facing: str, frame: int, target_size: int) -> Optional[pygame.Surface]
  def _entity_fallback(entity_type: str, size: int) -> pygame.Surface
  def item_icon(item_name: str, rarity_id: int = 1, size: int = 14) -> pygame.Surface

def tile_to_screen(tx: int, ty: int, cam_x: float, cam_y: float, iso: bool, tile_px: int) -> tuple[int, int]
def screen_to_tile(sx: int, sy: int, cam_x: float, cam_y: float, iso: bool, tile_px: int) -> tuple[int, int]

class Panel:
  rect: pygame.Rect
  font: pygame.freetype.Font
  surf: pygame.Surface
  BG = (20, 20, 30, 210)
  BORDER = (80, 80, 100)
  TEXT = (220, 220, 220)
  DIM = (100, 100, 120)

  def _background()
  def text(txt: str, x: int, y: int, color: tuple = None, size: int = 11)
  def blit_to(target: pygame.Surface)

class HUDPanel(Panel):
  def draw(state: dict)

class LogPanel(Panel):
  def draw(log_lines: list[str])

class InventoryPanel(Panel):
  assets: AssetCache
  selected: int = -1
  scroll_off: int = 0

  def draw(inventory: list[dict])
  def scroll(direction: int, inventory: list[dict])
  def move_selection(direction: int, inventory: list[dict])
  def selected_item(inventory: list[dict]) -> Optional[dict]

class TooltipPanel(Panel):
  def draw(item: dict)

class ControlsPanel(Panel):
  BINDS: list[tuple[str, str]]
  def draw()

class PygameRenderer:
  screen: pygame.Surface
  clock: pygame.time.Clock
  font: pygame.freetype.Font
  assets: AssetCache
  gs: GameState
  iso: bool = False
  tile_px: int = TILE_PX
  cam_x: float = 0.0
  cam_y: float = 0.0
  anim_tick: int = 0
  anim_frame: int = 0
  show_inv: bool = False
  show_controls: bool = False
  sel_iid: int = -1
  hud: HUDPanel
  log_panel: LogPanel
  inv_panel: InventoryPanel
  tooltip: TooltipPanel
  ctrl_panel: ControlsPanel

  def run()
  def _smooth_camera(state: dict, dt: float)
  def _handle_event(event: pygame.event.Event, state: dict) -> dict | str | None
  def _render(state: dict)
  def _draw_tiles(tiles: list, fog_grid: list)
  def _draw_floor_items(items: list, fog_grid: list)
  def _draw_enemies(enemies: list)
  def _draw_player(player: dict)
  def _draw_fog(fog_grid: list)

GODOT_CANDIDATES: list[str]

def launch_godot()
def check_assets() -> list[str]
def main()
Asset Pipeline (python/asset_pipeline/)
sprite_generator.py
SPRITE_SIZE = 16
DIRECTIONS = ["n", "ne", "e", "se", "s", "sw", "w", "nw"]
PALETTE: dict[str, list[tuple]]
TIERS: dict[int, str]
TIER_COLORS: dict[int, tuple]

def pixel(draw: ImageDraw.ImageDraw, x: int, y: int, color: tuple)
def lerp_color(a: tuple, b: tuple, t: float) -> tuple
def draw_character_frame(draw: ImageDraw.ImageDraw, direction: str, frame: int, char_type: str = "player")
def generate_character_spritesheet(path: Path, char_type: str = "player") -> Path
def generate_tile(tile_type: str, variant: int = 0) -> PIL.Image
def generate_item_sprite(item_type: str, tier: int = 1) -> PIL.Image
def generate_all_assets(output_dir: str) -> str
iso_tileset.py
TILE_W = 32
TILE_H = 16
ISO_DEPTH = 8

def make_iso_floor(color_top: tuple, color_side: Optional[tuple] = None, size: tuple = (32, 24)) -> PIL.Image
def make_iso_wall(color_top: tuple, color_front: tuple, color_right: tuple, size: tuple = (32, 32)) -> PIL.Image
def make_iso_door(open_pct: float = 0.0) -> PIL.Image
def build_iso_tileset(output_dir: str) -> list[str]
def generate_vfx_sprites(output_dir: str)
def make_minimap(level_dict: dict, fov_mask: list[list[bool]], output_path: str, scale: int = 2) -> str
run_pipeline.py
def run(output_root: str)
Frontend 2: Tactics Mode (Fire Emblem-style)
tactics_mode.py
class TacticsGame:
  screen: pygame.Surface
  clock: pygame.time.Clock
  font_sm: pygame.freetype.Font
  font_md: pygame.freetype.Font
  font_lg: pygame.freetype.Font
  assets: AssetRegistry
  sprites: SpriteCache
  save: SaveState
  chapter: int
  turn: int
  chapter_start_time: float
  tmap: ChapterMap
  units: list[Unit]
  cam_x: float
  cam_y: float
  cursor_x: int
  cursor_y: int
  cursor_blink: float
  phase: Phase
  selected: Optional[Unit]
  move_tiles: set[tuple]
  attack_tiles: set[tuple]
  pre_move_pos: tuple
  _hover_path: list[tuple]
  _confirm_pos: Optional[tuple]
  _pre_panel_phase: Phase
  panel_unit: Optional[Unit]
  inv_cursor: int
  forecast_a: Optional[Unit]
  forecast_d: Optional[Unit]
  level_up_msgs: list[str]
  level_up_timer: int
  chapter_result: str
  save_cursor: int
  log: list[str]
  anim_tick: int
  _title_sel: int
  _key_map: dict[str, list[int]]
  _ctrl_cursor: int
  _ctrl_binding: Optional[str]
  _lvl_cursor: int
  flash_unit: Optional[Unit]
  flash_timer: int
  combat_anim: Optional[CombatAnimator]
  _post_combat_callback: Optional[callable]
  _enemy_queue: list[Unit]
  _pending_after_enemy: bool

  def _init_fonts()
  @property TILE() -> int
  @property MAP_OFF_X() -> int
  def _load_chapter(chap: int)
  def player_units() -> list[Unit]
  def enemy_units() -> list[Unit]
  def unit_at(x: int, y: int) -> Optional[Unit]
  def t2s(tx: int, ty: int) -> tuple[int, int]
  def s2t(sx: int, sy: int) -> tuple[int, int]
  def _scroll_to(tx: int, ty: int)

  def _end_turn(team: str)
  def _end_player_turn()
  def _end_enemy_turn()
  def _log(msg: str)
  def _check_objectives()

  def _do_combat(attacker: Unit, defender: Unit, _after_enemy: bool = False)
  def _run_enemy_turn()
  def _process_next_enemy()

  def handle_event(ev: pygame.event.Event) -> bool
  def open_settings_menu()
  def _key(k: int) -> bool
  def _key_title(k: int) -> bool
  def _new_game()
  def _key_level_select(k: int) -> bool
  def _key_controls(k: int) -> bool
  def _key_load(k: int) -> bool
  def _key_save(k: int) -> bool
  def _advance_chapter()
  def _begin_save()
  @staticmethod
  def _scroll_cursor(cur: int, n: int, k: int) -> int
  def _bound(action: str, k: int) -> bool
  def _key_inv(k: int) -> bool
  def _confirm_at(tx: int, ty: int)
  def _cancel()
  def _open_panel(phase: Phase, *, condition: bool = True)
  def _uid_name(uid: int) -> str
  def _open_stat()
  def _open_bio()
  def _open_family()
  def _open_inv()
  def _dismiss_level_up()

  def draw()
  def _draw_map()
  def _build_path(start: tuple, end: tuple) -> list[tuple]
  def _draw_highlights()
  def _draw_move_arrow(path: list[tuple], T: int)
  def _draw_confirm_window(dest: tuple, T: int)
  def _draw_units()
  def _draw_cursor()
  def _draw_left_panel()
  def _draw_log()
  def _make_centered_panel(pw: int, ph: int) -> Panel
  def _draw_menu_button(rect: pygame.Rect, label: str, selected: bool, font=None)
  def _draw_stat(u: Unit)
  def _draw_bio(u: Unit)
  def _draw_family(u: Unit)
  def _draw_inventory(u: Unit)
  def _draw_combat_anim()
  def _draw_forecast()
  def _draw_level_up()
  def _draw_chapter_end()
  def _draw_title()
  def _draw_level_select()
  def _draw_controls()
  def _draw_load()
  def _draw_save()
  def _draw_save_slots(title: str)
  def _draw_full_overlay(title: str, sub: str, col: tuple)

  def run()

def launch_tactics(save: Optional[SaveState] = None)
def launch_tactics_with_save(slot: int = 0)
ui_constants.py
SW, SH = 1440, 900
TILE_BASE = 60
FPS = 60
MAP_OFF_X_BASE = 270

_zoom = lambda s: min(s.get_width()/SW, s.get_height()/SH)
_panel_w = lambda s: max(150, int(MAP_OFF_X_BASE * _zoom(s)))

def _tile(screen: pygame.Surface, map_w: int = 20, map_h: int = 14) -> int
def _alpha_rect(surf: pygame.Surface, color: tuple, rect: pygame.Rect)
def _hp_color(pct: float) -> tuple
def _wrap(text: str, max_chars: int) -> list[str]

C: dict[str, tuple]
TEAM_COLOR: dict[str, tuple]
TEAM_DIM: dict[str, tuple]

class Phase(Enum):
  TITLE, LOAD, LEVEL_SELECT, CONTROLS
  IDLE, SELECTED, MOVED, FORECAST
  STAT, INVENTORY, BIO, FAMILY
  LEVEL_UP, COMBAT_ANIM, ENEMY
  CHAPTER_END, SAVE, VICTORY, DEFEAT

DEFAULT_KEYS: dict[str, list[int]]
ACTION_LABELS: dict[str, str]
CHAPTER_IDS: list[int]
ui_sfx.py
class ChiptuneEngine:
  RATE = 44100
  SIZE = -16
  CHANNELS = 2
  _sounds: dict[str, pygame.mixer.Sound | None]
  _enabled: bool

  def __init__()
  def play(name: str, vol: float = 1.0)
  def _make(wave: ndarray, amp: float = 0.4) -> pygame.mixer.Sound
  def _build_all()

SFX: ChiptuneEngine | None = None
ui_panel.py
class SpriteCache:
  assets: AssetRegistry
  _fb: dict
  _scaled: dict

  def unit(unit: Unit, anim: str = "walk", frame: int = 0, tile_size: int = 48) -> pygame.Surface
  def tile_surf(ter_key: str, tile_size: int = 60) -> Optional[pygame.Surface]
  def cursor(frame: int, tile_size: int = 48) -> Optional[pygame.Surface]
  def range_tile(kind: str, tile_size: int = 48) -> Optional[pygame.Surface]
  def _sc(key: str, surf: pygame.Surface, w: int, h: int) -> pygame.Surface
  def _fb_(team: str, size: int) -> pygame.Surface

class Panel:
  rect: pygame.Rect
  fsm: pygame.freetype.Font
  fmd: pygame.freetype.Font
  flg: pygame.freetype.Font
  surf: pygame.Surface
  _LH: dict[str, int]

  def begin()
  def txt(text: str, x: int, y: int, color=None, size: str = "md") -> int
  def rule(y: int) -> int
  def bar(x: int, y: int, w: int, h: int, pct: float, col: tuple)
  def blit(screen: pygame.Surface)
ui_combat_animator.py
class CombatAnimator:
  SPRITE_SCALE = 4
  PAD = 40
  SLIDE_SPEED = 8
  BAR_W = 180
  BAR_H = 16
  ANIM_FPS = 8
  _ORDER = ["INTRO", "CLASH", "RECOIL", "COUNTER", "RECOIL2", "DBL", "RECOIL3", "OUTRO"]

  atk: Unit
  dfd: Unit
  fc: dict
  assets: AssetRegistry
  fmd: pygame.freetype.Font
  flg: pygame.freetype.Font
  atk_hp: float
  atk_hp_disp: float
  atk_hp_ghost: float
  dfd_hp: float
  dfd_hp_disp: float
  dfd_hp_ghost: float
  _hits: list[tuple[str, int, int]]
  _state: str
  _t: float
  _alpha: int
  done: bool
  log: list[str]
  _miss_flash: int
  _crit_flash: int
  _atk_x: float
  _dfd_x: float
  _atk_x0: float
  _dfd_x0: float
  _positions_set: bool
  _atk_shake: int
  _dfd_shake: int
  _atk_anim: str
  _dfd_anim: str
  _atk_flip: bool
  _dfd_flip: bool
  _anim_tick: int
  _sprite_frame: int
  _damage_numbers: list[list]

  def _advance()
  def update()
  def _apply_hit(hit_idx: int)
  def draw(screen: pygame.Surface, font_sm: pygame.freetype.Font)
  def _draw_combatant(surf: pygame.Surface, unit: Unit, x: int, team: str, font_sm: pygame.freetype.Font, anim: str, flip: bool, shake: int)
ui_logger.py
def _setup() -> logging.Logger
ILOG: logging.Logger
def _ilog(event: str, detail: str = "", level=logging.DEBUG, phase=None, caller: str = "")
Graphics Module
python/graphics/assets.py
SPRITE_SHEET_PATHS: list[Path]
TILE_SHEET_PATHS: list[Path]

SPRITE_WALK_FRAME_X: list[int]
SPRITE_ATTACK_FRAME_X: list[int]
SPRITE_ROW_Y_CENTER: int
SPRITE_ROW_H: int

SPRITE_KEY_MAP: dict[str, tuple[int, int]]
ANIM_FRAMES: dict[str, int]

TILE_WIDTH = 120
TILE_HEIGHT = 120
TILE_COLS = 9
TILE_ROWS = 5
TOTAL_TILES = 45

TILE_ID_RANGES: dict[str, tuple[int, int]]
NAMED_TILES: dict[str, int]

class AssetRegistry:
  _sprite_sheet: Optional[pygame.Surface]
  _tile_sheet: Optional[pygame.Surface]
  _cache: dict[str, pygame.Surface]

  def _init_sprite_sheet(override: Optional[str])
  def _init_tile_sheet(override: Optional[str])
  def get_sprite_frame(sprite_key: str, anim: str = "walk", frame: int = 0) -> Optional[pygame.Surface]
  def get_tile(tile_id: int, scale: int = 1) -> Optional[pygame.Surface]
  def get_tile_by_name(tile_name: str, scale: int = 1) -> Optional[pygame.Surface]
  def get_cursor(frame: int = 0) -> Optional[pygame.Surface]
  def get_range_tile(kind: str = "blue_half") -> Optional[pygame.Surface]
  def get_grid_overlay(tile_size: int = 32) -> Optional[pygame.Surface]
  def get_effect(name: str = "CriticalHit", frame: int = 0) -> Optional[pygame.Surface]
  @staticmethod
  def list_sprites() -> list[str]
  @staticmethod
  def list_animations() -> list[str]
  @staticmethod
  def get_frame_count(anim: str) -> int
  @staticmethod
  def list_tile_names() -> list[str]
  @staticmethod
  def get_tile_ranges() -> dict[str, tuple[int, int]]
  def clear_cache()
  def get_cache_stats() -> dict
Call Tree: Main Entry Points
Pygame Dungeon Crawler Entry
pygame_launcher.main()
  ├── check_assets() -> list[str]
  ├── init_db(db_override) -> sqlite3.Connection
  ├── GameState()
  │   ├── GameState.load_level(depth, seed)
  │   │   ├── generate_level(64, 64, depth, seed) -> DungeonLevel
  │   │   └── level_to_dict(lvl) -> dict
  ├── PygameRenderer(gs)
  │   ├── pygame.init()
  │   ├── AssetCache()
  │   │   ├── try PIL.Image import
  │   │   └── _load_path() -> pygame.Surface | None
  │   └── PygameRenderer._init_fonts()
  └── PygameRenderer.run()
      └── loop:
          ├── handle_event(pygame.event.Event) -> dict | str | None
          │   ├── _handle_event() -> dict | str | None
          │   │   ├── try_move(dx, dy) -> bool
          │   │   ├── ai_turn()
          │   │   ├── equip_item(iid) -> bool
          │   │   ├── use_item(iid) -> bool
          │   │   └── snapshot()
          ├── _smooth_camera(state, dt)
          └── _render(state)
              ├── _draw_tiles(tiles_data, fog_grid)
              ├── _draw_floor_items(floor_items, fog_grid)
              ├── _draw_enemies(enemies)
              ├── _draw_player(player_data)
              ├── _draw_fog(fog_grid)
              ├── hud.draw(state) -> HUDPanel
              ├── log_panel.draw(log_lines) -> LogPanel
              ├── inv_panel.draw(inventory) -> InventoryPanel
              └── ctrl_panel.draw() -> ControlsPanel
Tactics Mode Entry
tactics_mode.launch_tactics(save=None)
  └── TacticsGame(save).run()
      ├── TacticsGame.__init__(save)
      │   ├── pygame.mixer.pre_init(...)
      │   ├── pygame.init()
      │   ├── pygame.freetype.init()
      │   ├── ChiptuneEngine() -> _ui_sfx.SFX
      │   ├── AssetRegistry()
      │   │   ├── _init_sprite_sheet(override)
      │   │   │   └── pygame.image.load(path).convert_alpha()
      │   │   └── _init_tile_sheet(override)
      │   │       └── pygame.image.load(path).convert_alpha()
      │   ├── SpriteCache(assets)
      │   ├── SaveState() or SaveState.load(slot)
      │   └── _load_chapter(chapter)
      │       ├── build_chapter(chapter) -> ChapterMap
      │       ├── make_player_roster() -> list[Unit]
      │       └── make_enemy_roster(chapter) -> list[Unit]
      └── loop:
          ├── handle_event(pygame.event.Event) -> bool
          │   ├── _key(k) -> bool
          │   │   ├── _key_title(k) -> bool
          │   │   │   └── _new_game()
          │   │   ├── _key_level_select(k) -> bool
          │   │   │   └── _load_chapter(chap)
          │   │   ├── _key_controls(k) -> bool
          │   │   ├── _key_load(k) -> bool
          │   │   │   └── SaveState.load(slot)
          │   │   ├── _key_save(k) -> bool
          │   │   │   ├── SaveState.save(slot)
          │   │   │   └── _advance_chapter()
          │   │   ├── _key_inv(k) -> bool
          │   │   ├── _confirm_at(tx, ty)
          │   │   │   ├── unit_at(tx, ty) -> Optional[Unit]
          │   │   │   ├── ChapterMap.reachable(u, all_units) -> set[tuple]
          │   │   │   ├── ChapterMap.attack_range_from(...)
          │   │   │   ├── _build_path(start, end) -> list[tuple]
          │   │   │   └── _do_combat(attacker, defender, _after_enemy=False)
          │   │   │       ├── build_forecast(attacker, defender, ...) -> dict
          │   │   │       └── CombatAnimator(attacker, defender, fc, assets, ...)
          │   │   │           └── _on_done()
          │   │   │               ├── resolve_combat(attacker, defender, ...)
          │   │   │               └── apply_exp(attacker, exp) -> list[str]
          │   │   └── _cancel()
          ├── process_next_enemy() [only when phase == Phase.ENEMY]
          │   ├── ChapterMap.reachable(e, self.units)
          │   └── _do_combat(e, best_target, _after_enemy=True)
          └── draw()
              ├── _draw_title() | _draw_load() | _draw_save() | ... [phase-dependent]
              ├── _draw_map()
              │   ├── tmap.ter(tx, ty) -> TerrainDef
              │   └── sprites.tile_surf(ter_key, T) -> pygame.Surface
              ├── _draw_highlights()
              │   ├── _draw_move_arrow(path, T)
              │   └── _draw_confirm_window(dest, T)
              ├── _draw_units()
              │   └── sprites.unit(u, anim, frame, T) -> pygame.Surface
              ├── _draw_cursor()
              │   └── sprites.cursor(frame, T) -> pygame.Surface
              ├── _draw_left_panel()
              ├── _draw_log()
              ├── _draw_stat(u) | _draw_bio(u) | _draw_family(u) | _draw_inventory(u) [if panel open]
              ├── _draw_forecast() [if Phase.FORECAST]
              │   └── build_forecast(a, d, ...)
              ├── _draw_combat_anim() [if Phase.COMBAT_ANIM]
              │   ├── CombatAnimator.update()
              │   │   └── _apply_hit(hit_idx)
              │   │       └── SFX.play(name, vol)
              │   └── CombatAnimator.draw(screen, font_sm)
              │       └── _draw_combatant(...)
              ├── _draw_level_up() [if Phase.LEVEL_UP]
              ├── _draw_chapter_end() [if Phase.CHAPTER_END]
              └── _draw_full_overlay(...) [if Phase.VICTORY | DEFEAT]
Dependency Graph
pygame_launcher.py (DUNGEON CRAWLER)
  ├── core/units.py, core/combat.py
  ├── generators/dungeon_generator.py
  ├── generators/combat_system.py
  ├── generators/db_manager.py
  └── generators/game_server.py

tactics_mode.py (TACTICS RPG)
  ├── core/units.py
  ├── core/unit_classes.py
  ├── core/combat.py
  ├── core/map_engine.py
  ├── core/save_state.py
  ├── graphics/assets.py
  ├── ui_constants.py
  ├── ui_sfx.py
  ├── ui_panel.py
  ├── ui_combat_animator.py
  │   └── ui_constants.py
  └── ui_logger.py

Asset Pipeline
  ├── asset_pipeline/sprite_generator.py → godot/assets/sprites/
  ├── asset_pipeline/iso_tileset.py → godot/assets/sprites/iso/
  └── asset_pipeline/run_pipeline.py (orchestrator)

Database
  └── generators/db_manager.py → godot/assets/dungeon.db
Data Flow: Combat Resolution
TacticsGame._do_combat(attacker: Unit, defender: Unit) -> CombatAnimator
  └── build_forecast(attacker, defender, terrain_def, terrain_avo) -> dict[forecast]
      ├── attacker.hit_rate() -> int
      ├── defender.avoid() -> int
      ├── attacker.effective_atk() -> int
      ├── defender.effective_def() -> int
      ├── attacker.crit_rate() -> int
      ├── defender.crit_avoid() -> int
      └── dw.range check + attacker.can_double(defender) -> bool
  
  └── CombatAnimator(attacker, defender, forecast, ...)
      └── CombatAnimator._on_done() [async callback after animation]
          └── resolve_combat(attacker, defender, terrain_def, terrain_avo, chapter) -> dict[result]
              ├── _roll_strike(atk, dfd, hit%, dmg, crit%, chapter, log) x 1-4 [depending on double/counter]
              │   ├── roll hit (random 1-100 vs hit%)
              │   ├── roll crit (if hit)
              │   ├── apply passive (Lethality, Sol, etc.)
              │   └── damage target.hp -= dmg
              ├── attacker.record_combat(defender, chapter, True, a_dmg, d_dmg, result)
              └── defender.record_combat(attacker, chapter, False, d_dmg, a_dmg, result)
          
          └── apply_exp(attacker, exp_amount) -> list[str]
              ├── attacker.exp += exp_amount
              └── while attacker.exp >= 100:
                  ├── attacker.level += 1
                  ├── roll CLASS_GROWTHS[unit_class] for each stat
                  └── return ["STR", "SPD", ...] & "Reached Level X"
Entry Points
bash# Pygame dungeon crawler
python pygame_launcher.py [--seed 42] [--depth 3] [--db path/to/dungeon.db]

# Launch Godot from pygame
python pygame_launcher.py --godot

# Tactics mode from pygame
python pygame_launcher.py --tactics

# Direct tactics launch
python tactics_mode.py

# Asset generation
cd python/asset_pipeline
python run_pipeline.py --out ../../godot/assets