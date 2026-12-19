"""Game rules and rendering. Nothing here depends on streamlit."""

import csv
import json
import random
from dataclasses import dataclass, field
from pathlib import Path

import game_config

DIRECTIONS = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}


# ------------------------------------------------------------
#
#                        Game state
#
# ------------------------------------------------------------


@dataclass
class Player:
    x: int = 0
    y: int = 0
    hp: int = game_config.player_stats["hp"]
    max_hp: int = game_config.player_stats["hp"]
    damage: tuple = game_config.player_stats["damage"]
    potions: int = game_config.player_stats["potions"]
    gold: int = 0
    xp: int = 0
    level: int = 1

    @property
    def xp_needed(self):
        return self.level * game_config.xp_per_level


@dataclass
class Monster:
    x: int
    y: int
    type: str
    hp: int

    @property
    def stats(self):
        return game_config.monster_types[self.type]


@dataclass
class Game:
    """A whole playthrough. Coordinates are 1-based, like in the level config."""

    player: Player = field(default_factory=Player)
    status: str = "playing"  # "playing", "dead" or "won"
    level_index: int = 0
    tiles: list = field(default_factory=list)
    monsters: list = field(default_factory=list)
    chests: set = field(default_factory=set)
    potions: set = field(default_factory=set)
    log: list = field(default_factory=list)
    bubble: str = ""
    steps: int = 0
    kills: int = 0
    killed_by: str = ""
    god_mode: bool = False
    fly_mode: bool = False

    @property
    def level_data(self):
        return LEVELS[game_config.level_order[self.level_index]]

    def say(self, message):
        self.log.append(message)


LEVELS = json.loads(game_config.level_config)


def new_game():
    game = Game()
    load_level(game, 0)
    game.say("You enter the dungeon. Find the ladder down.")
    return game


def load_level(game, level_index):
    """Put the player at the start of a level and fill it with monsters and items."""
    game.level_index = level_index
    data = game.level_data
    with open(Path(__file__).parent / data["level_csv"], newline="") as f:
        game.tiles = list(csv.reader(f))
    game.player.x, game.player.y = data["player_xy"]["x"], data["player_xy"]["y"]
    game.monsters = [
        Monster(m["x"], m["y"], m["type"], game_config.monster_types[m["type"]]["hp"])
        for m in data["monsters"].values()
    ]
    game.chests = {(c["x"], c["y"]) for c in data["chests"].values()}
    game.potions = {(p["x"], p["y"]) for p in data["potions"].values()}


# ------------------------------------------------------------
#
#                        Turns
#
# ------------------------------------------------------------


def in_map(game, x, y):
    return 1 <= y <= len(game.tiles) and 1 <= x <= len(game.tiles[y - 1])


def is_walkable(game, x, y):
    return in_map(game, x, y) and game_config.tileset_movable[game.tiles[y - 1][x - 1]]


def monster_at(game, x, y):
    return next((m for m in game.monsters if (m.x, m.y) == (x, y)), None)


def move_player(game, direction):
    """
    Play one turn: attack the monster in the given direction, or step there.
    Walking into a wall does not use up the turn.
    """
    if game.status != "playing":
        return

    player = game.player
    dx, dy = DIRECTIONS[direction]
    x, y = player.x + dx, player.y + dy
    monster = monster_at(game, x, y)

    if monster:
        game.bubble = ""
        attack_monster(game, monster)
    elif is_walkable(game, x, y) or (game.fly_mode and in_map(game, x, y)):
        game.bubble = ""
        player.x, player.y = x, y
        game.steps += 1
        if enter_tile(game):
            return  # changed level or finished the game
    else:
        return

    monsters_turn(game)


def drink_potion(game):
    """Heal the player. Uses up a turn, so it is risky next to a monster."""
    player = game.player
    if game.status != "playing":
        return
    if player.potions == 0:
        game.say("You have no potions left.")
        return
    if player.hp >= player.max_hp:
        game.say("You are already at full health.")
        return

    healed = min(game_config.potion_heal, player.max_hp - player.hp)
    player.potions -= 1
    player.hp += healed
    game.bubble = f"+{healed} hp"
    game.say(f"You drink a potion and recover {healed} HP.")
    monsters_turn(game)


def attack_monster(game, monster):
    damage = random.randint(*game.player.damage)
    monster.hp -= damage
    name = monster.stats["name"]
    if monster.hp > 0:
        game.say(f"You hit the {name} for {damage}.")
        return

    game.monsters.remove(monster)
    game.kills += 1
    game.say(f"You defeat the {name}! +{monster.stats['xp']} XP")
    gain_xp(game, monster.stats["xp"])


def gain_xp(game, xp):
    player = game.player
    player.xp += xp
    while player.xp >= player.xp_needed:
        player.xp -= player.xp_needed
        player.level += 1
        player.max_hp += game_config.level_up_hp
        player.hp += game_config.level_up_hp
        player.damage = tuple(d + game_config.level_up_damage for d in player.damage)
        game.bubble = "Level up!"
        game.say(f"Level up! You are now level {player.level}: more health, stronger hits.")


def enter_tile(game):
    """Pick up items and use exits. Returns True if the level or the game has ended."""
    player, data = game.player, game.level_data
    position = (player.x, player.y)

    for bubble in data["bubbles"].values():
        if (bubble["x"], bubble["y"]) == position:
            game.bubble = bubble["text"]

    if position in game.chests:
        game.chests.remove(position)
        gold = random.randint(*game_config.chest_gold)
        player.gold += gold
        game.bubble = f"+{gold} gold"
        game.say(f"You open a chest and find {gold} gold.")

    if position in game.potions:
        game.potions.remove(position)
        player.potions += 1
        game.bubble = "A potion!"
        game.say("You pick up a health potion.")

    if position == (data["exit"]["x"], data["exit"]["y"]):
        if game.level_index + 1 < len(game_config.level_order):
            load_level(game, game.level_index + 1)
            game.say(f"You climb down to floor {game.level_index + 1}.")
        else:
            game.status = "won"
        return True
    return False


def monsters_turn(game):
    """Every monster near the player attacks if it is next to them, otherwise it moves."""
    player = game.player
    for monster in game.monsters:
        dx, dy = player.x - monster.x, player.y - monster.y
        if max(abs(dx), abs(dy)) > game_config.monster_sight:
            continue
        if abs(dx) + abs(dy) == 1:
            attack_player(game, monster)
            if game.status == "dead":
                return
        else:
            move_monster(game, monster, dx, dy)


def attack_player(game, monster):
    name = monster.stats["name"]
    if game.god_mode:
        game.say(f"The {name} cannot hurt you.")
        return
    damage = random.randint(*monster.stats["damage"])
    game.player.hp = max(0, game.player.hp - damage)
    game.say(f"The {name} hits you for {damage}.")
    if game.player.hp == 0:
        game.status = "dead"
        game.killed_by = name


def move_monster(game, monster, dx, dy):
    """Step towards the player (dx, dy away), or in a random direction."""
    steps = list(DIRECTIONS.values())
    random.shuffle(steps)
    if random.random() < monster.stats["chase"]:
        # only steps that bring the monster closer
        steps = [(sx, sy) for sx, sy in steps if sx * dx + sy * dy > 0]
    else:
        steps = steps[:1]

    for sx, sy in steps:
        x, y = monster.x + sx, monster.y + sy
        occupied = (x, y) == (game.player.x, game.player.y) or monster_at(game, x, y)
        if is_walkable(game, x, y) and not occupied:
            monster.x, monster.y = x, y
            return


# ------------------------------------------------------------
#
#                        Rendering
#
# ------------------------------------------------------------


def camera_origin(position, view_size, map_size):
    """First visible column (or row): centered on the player, but kept inside the map."""
    return max(1, min(position - view_size // 2, map_size - view_size + 1))


def render_view(game):
    """Return the HTML for the part of the level around the player."""
    width, height = game_config.view_width, game_config.view_height
    player, data, tileset = game.player, game.level_data, game_config.tileset
    left = camera_origin(player.x, width, len(game.tiles[0]))
    top = camera_origin(player.y, height, len(game.tiles))

    def visible(x, y):
        # sprites can be up to two tiles big, so include a margin left of and below the view
        return left - 2 <= x < left + width and top <= y < top + height + 2

    def position(x, y, span=1):
        # sprites stand on the bottom edge of their tile and may stick out above it
        return (
            f"left:{(x - left) * 100 / width:.3f}%;"
            f"bottom:{(top + height - 1 - y) * 100 / height:.3f}%;"
            f"width:{span * 100 / width:.3f}%"
        )

    def sprite(src, x, y, span=1, css_class="sprite"):
        return f'<img class="{css_class}" alt="" src="{src}" style="{position(x, y, span)}">'

    html = ['<div class="view">']

    for y in range(top, min(top + height, len(game.tiles) + 1)):
        for x in range(left, min(left + width, len(game.tiles[0]) + 1)):
            tile = game.tiles[y - 1][x - 1]
            if tile != "E":
                html.append(sprite(tileset[tile], x, y))

    for x, y in sorted(game.chests):
        if visible(x, y):
            html.append(sprite(game_config.chest_img, x, y))
    for x, y in sorted(game.potions):
        if visible(x, y):
            html.append(sprite(game_config.potion_img, x, y, css_class="sprite potion"))

    for layer in ("boxes", "voids", "torches"):
        for item in data[layer].values():
            if visible(item["x"], item["y"]):
                span = max(1, item.get("z", item["x"]) - item["x"])
                html.append(sprite(tileset[item["text"]], item["x"], item["y"], span))

    for monster in game.monsters:
        if visible(monster.x, monster.y):
            image = game_config.local_image(monster.stats["image"])
            html.append(sprite(image, monster.x, monster.y))
            if monster.hp < monster.stats["hp"]:
                health = monster.hp * 100 / monster.stats["hp"]
                html.append(
                    f'<div class="monster-hp" style="{position(monster.x, monster.y)}">'
                    f'<div style="width:{health:.0f}%"></div></div>'
                )

    html.append(sprite(game_config.player_img, player.x, player.y))

    if game.bubble:
        # a 5 tiles wide box above the player (below, when too close to the top)
        x = max(left, min(player.x - 2, left + width - 5))
        y = player.y - 2 if player.y - top >= 3 else player.y + 2
        html.append(
            f'<div class="bubble" style="{position(x, y, 5)}"><span>{game.bubble}</span></div>'
        )

    html.append("</div>")
    return "".join(html)


def render_hud(game):
    player = game.player
    health = player.hp * 100 / player.max_hp
    return (
        '<div class="hud">'
        f'<div class="hp-bar"><div style="width:{health:.0f}%"></div>'
        f"<span>❤️ {player.hp}/{player.max_hp}</span></div>"
        f"<span>💰 {player.gold}</span>"
        f"<span>🧪 {player.potions}</span>"
        f"<span>⭐ Lvl {player.level} ({player.xp}/{player.xp_needed} XP)</span>"
        f"<span>Floor {game.level_index + 1}/{len(game_config.level_order)}</span>"
        "</div>"
    )


def render_log(game, lines=3):
    messages = "".join(f"<div>{message}</div>" for message in game.log[-lines:])
    return f'<div class="log">{messages}</div>'


def render_summary(game):
    stats = {
        "Floor": f"{game.level_index + 1}/{len(game_config.level_order)}",
        "Level": game.player.level,
        "Kills": game.kills,
        "Gold": game.player.gold,
        "Steps": game.steps,
    }
    cells = "".join(f"<div><b>{value}</b>{name}</div>" for name, value in stats.items())
    return f'<div class="summary">{cells}</div>'
