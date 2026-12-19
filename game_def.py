"""Game rules and rendering. Nothing here depends on streamlit."""

import csv
import json
import random
from dataclasses import dataclass, field
from pathlib import Path

import game_config
import level_generator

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
    weapon: str = game_config.player_stats["weapon"]
    potions: int = game_config.player_stats["potions"]
    gold: int = 0
    xp: int = 0
    level: int = 1

    @property
    def damage(self):
        """Min and max damage per hit with the current weapon and level."""
        bonus = (self.level - 1) * game_config.level_up_damage
        low, high = game_config.weapons[self.weapon]["damage"]
        return low + bonus, high + bonus

    @property
    def xp_needed(self):
        return self.level * game_config.xp_per_level


@dataclass
class Monster:
    x: int
    y: int
    type: str
    power: float = 1  # multiplies health and damage
    hp: int = 0
    max_hp: int = 0
    disguised: bool = False
    energy: float = 0  # collects speed every turn; each action costs 1

    def __post_init__(self):
        self.hp = self.max_hp = round(self.stats["hp"] * self.power)
        self.disguised = self.stats.get("disguise", False)

    @property
    def stats(self):
        return game_config.monster_types[self.type]

    @property
    def damage(self):
        low, high = self.stats["damage"]
        return round(low * self.power), round(high * self.power)


@dataclass
class Game:
    """A whole playthrough. Coordinates are 1-based, like in the level config."""

    player: Player = field(default_factory=Player)
    status: str = "playing"  # "playing", "dead" or "won"
    endless: bool = False  # random levels without end, or the handmade ones
    level_index: int = 0
    level_data: dict = field(default_factory=dict)
    tiles: list = field(default_factory=list)
    monsters: list = field(default_factory=list)
    solid: set = field(default_factory=set)  # tiles taken by columns and crates
    chests: dict = field(default_factory=dict)  # position -> weapon inside, or None for gold
    opened_chests: set = field(default_factory=set)
    potions: set = field(default_factory=set)
    visible: set = field(default_factory=set)  # tiles the player sees now
    explored: set = field(default_factory=set)  # tiles seen so far on this level
    shop_open: bool = False
    log: list = field(default_factory=list)
    bubble: str = ""
    steps: int = 0
    kills: int = 0
    killed_by: str = ""
    god_mode: bool = False
    fly_mode: bool = False

    @property
    def merchant(self):
        """Position of the merchant, or None if there is none on this level."""
        data = self.level_data.get("merchant")
        return (data["x"], data["y"]) if data else None

    @property
    def floor_label(self):
        floor = self.level_index + 1
        return str(floor) if self.endless else f"{floor}/{len(game_config.level_order)}"

    def say(self, message):
        self.log.append(message)


LEVELS = json.loads(game_config.level_config)


def new_game(endless=False):
    game = Game(endless=endless)
    load_level(game, 0)
    if endless:
        game.say("The door locks behind you. How deep can you go?")
    else:
        game.say("You enter the dungeon. Find the ladder down.")
    return game


def load_level(game, level_index):
    """Put the player at the start of a level and fill it with monsters and items."""
    game.level_index = level_index
    if game.endless:
        data = level_generator.generate_level(level_index + 1)
        game.tiles = data["tiles"]
        power = 1 + game_config.monster_growth * level_index
    else:
        data = LEVELS[game_config.level_order[level_index]]
        with open(Path(__file__).parent / data["level_csv"], newline="") as f:
            game.tiles = list(csv.reader(f))
        power = 1
    game.level_data = data
    game.player.x, game.player.y = data["player_xy"]["x"], data["player_xy"]["y"]
    game.monsters = [
        Monster(m["x"], m["y"], m["type"], power) for m in data["monsters"].values()
    ]
    game.solid = {(b["x"], b["y"]) for b in data["boxes"].values() if b.get("solid")}
    game.opened_chests = set()
    game.chests = {(c["x"], c["y"]): c.get("weapon") for c in data["chests"].values()}
    game.potions = {(p["x"], p["y"]) for p in data["potions"].values()}
    game.explored = set()
    update_vision(game)


# ------------------------------------------------------------
#
#                        Fog of war
#
# ------------------------------------------------------------


def line_is_clear(game, x1, y1, x2, y2):
    """True if no wall stands between two tiles (Bresenham's line)."""
    dx, dy = abs(x2 - x1), -abs(y2 - y1)
    step_x, step_y = (1 if x1 < x2 else -1), (1 if y1 < y2 else -1)
    error = dx + dy
    while (x1, y1) != (x2, y2):
        doubled = 2 * error
        if doubled >= dy:
            error += dy
            x1 += step_x
        if doubled <= dx:
            error += dx
            y1 += step_y
        if (x1, y1) != (x2, y2) and not is_floor(game, x1, y1):
            return False
    return True


def update_vision(game):
    """Work out which tiles the player sees and remember them as explored."""
    px, py, radius = game.player.x, game.player.y, game_config.view_radius
    floor = {(px, py)}
    for y in range(py - radius, py + radius + 1):
        for x in range(px - radius, px + radius + 1):
            in_radius = (x - px) ** 2 + (y - py) ** 2 <= radius * (radius + 1)
            # check both ways, so that seeing is mutual
            if in_radius and is_floor(game, x, y) and (
                line_is_clear(game, px, py, x, y) or line_is_clear(game, x, y, px, py)
            ):
                floor.add((x, y))

    # walls are seen together with the floor next to them; those above it are two tiles high
    walls = {
        (x + dx, y + dy)
        for x, y in floor
        for dx in (-1, 0, 1)
        for dy in (-2, -1, 0, 1)
        if not is_floor(game, x + dx, y + dy)
    }
    game.visible = floor | walls
    game.explored |= game.visible


# ------------------------------------------------------------
#
#                        Turns
#
# ------------------------------------------------------------


def in_map(game, x, y):
    return 1 <= y <= len(game.tiles) and 1 <= x <= len(game.tiles[y - 1])


def is_floor(game, x, y):
    return in_map(game, x, y) and game_config.tileset_movable[game.tiles[y - 1][x - 1]]


def is_walkable(game, x, y):
    return is_floor(game, x, y) and (x, y) not in game.solid


def monster_at(game, x, y):
    return next((m for m in game.monsters if (m.x, m.y) == (x, y)), None)


def move_player(game, direction):
    """
    Play one turn: attack the monster in the given direction, or step there.
    Walking into a wall does not use up the turn.
    """
    if game.status != "playing" or game.shop_open:
        return

    player = game.player
    dx, dy = DIRECTIONS[direction]
    x, y = player.x + dx, player.y + dy
    monster = monster_at(game, x, y)

    if monster and monster.disguised:
        monster.disguised = False
        game.bubble = "A mimic!"
        game.say(f"The chest has teeth! It is a {monster.stats['name']}!")
    elif monster:
        game.bubble = ""
        attack_monster(game, monster)
    elif (x, y) == game.merchant:
        # talking to the merchant does not use up the turn
        game.bubble = ""
        game.shop_open = True
        return
    elif is_walkable(game, x, y) or (game.fly_mode and in_map(game, x, y)):
        game.bubble = ""
        player.x, player.y = x, y
        game.steps += 1
        update_vision(game)
        if enter_tile(game):
            return  # changed level or finished the game
    else:
        return

    monsters_turn(game)


def drink_potion(game):
    """Heal the player. Uses up a turn, so it is risky next to a monster."""
    player = game.player
    if game.status != "playing" or game.shop_open:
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
    gold = random.randint(*monster.stats["gold"])
    game.player.gold += gold
    game.say(f"You defeat the {name}! +{monster.stats['xp']} XP, +{gold} gold")
    gain_xp(game, monster.stats["xp"])


def gain_xp(game, xp):
    player = game.player
    player.xp += xp
    while player.xp >= player.xp_needed:
        player.xp -= player.xp_needed
        player.level += 1
        player.max_hp += game_config.level_up_hp
        player.hp += game_config.level_up_hp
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
        weapon = game.chests.pop(position)
        game.opened_chests.add(position)
        if weapon and is_better_weapon(player, weapon):
            player.weapon = weapon
            name = game_config.weapons[weapon]["name"]
            game.bubble = f"{name}!"
            game.say(f"You open a chest and find a {name}!")
        else:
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
        if game.endless or game.level_index + 1 < len(game_config.level_order):
            load_level(game, game.level_index + 1)
            game.say(f"You climb down to floor {game.level_index + 1}.")
        else:
            game.status = "won"
        return True
    return False


# ---------------- merchant ----------------


def is_better_weapon(player, weapon):
    return sum(game_config.weapons[weapon]["damage"]) > sum(
        game_config.weapons[player.weapon]["damage"]
    )


def shop_offers(game):
    """
    Return (item, label, price) for everything the merchant can sell to the player:
    potions and at most two weapons, the cheapest ones better than the current.
    """
    offers = []
    for item in game.level_data["merchant"]["stock"]:
        if len(offers) == 3:
            break
        if item == "potion":
            label = f"Health potion (+{game_config.potion_heal} HP)"
            offers.append((item, label, game_config.potion_price))
        elif is_better_weapon(game.player, item):
            weapon = game_config.weapons[item]
            low, high = weapon["damage"]
            bonus = (game.player.level - 1) * game_config.level_up_damage
            label = f"{weapon['name']} ({low + bonus}-{high + bonus} damage)"
            offers.append((item, label, weapon["price"]))
    return offers


def buy(game, item):
    price = next((p for i, _, p in shop_offers(game) if i == item), None)
    if not game.shop_open or price is None or game.player.gold < price:
        return
    game.player.gold -= price
    if item == "potion":
        game.player.potions += 1
        game.say("You buy a health potion.")
    else:
        game.player.weapon = item
        game.say(f"You buy a {game_config.weapons[item]['name']}.")


def leave_shop(game):
    game.shop_open = False


# ---------------- monsters ----------------


def monsters_turn(game):
    """Every monster near the player attacks if it is next to them, otherwise it moves."""
    player = game.player
    for monster in game.monsters:
        distance = max(abs(player.x - monster.x), abs(player.y - monster.y))
        if monster.disguised or distance > game_config.monster_sight:
            continue
        monster.energy += monster.stats["speed"]
        while monster.energy >= 1:
            monster.energy -= 1
            dx, dy = player.x - monster.x, player.y - monster.y
            if abs(dx) + abs(dy) == 1:
                monster.energy = 0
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
    damage = random.randint(*monster.damage)
    game.player.hp = max(0, game.player.hp - damage)
    game.say(f"The {name} hits you for {damage}.")
    if game.player.hp == 0:
        game.status = "dead"
        game.killed_by = name


def move_monster(game, monster, dx, dy):
    """Step towards the player (dx, dy away) if they are in sight, or in a random direction."""
    steps = list(DIRECTIONS.values())
    random.shuffle(steps)
    sees_player = (monster.x, monster.y) in game.visible
    if sees_player and random.random() < monster.stats["chase"]:
        # only steps that bring the monster closer
        steps = [(sx, sy) for sx, sy in steps if sx * dx + sy * dy > 0]
    else:
        steps = steps[:1]

    for sx, sy in steps:
        x, y = monster.x + sx, monster.y + sy
        taken = ((game.player.x, game.player.y), game.merchant)
        occupied = (x, y) in taken or monster_at(game, x, y)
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

    def in_view(x, y):
        # sprites can be up to two tiles big, so include a margin left of and below the view
        return left - 2 <= x < left + width and top <= y < top + height + 2

    def position(x, y, span=1):
        # sprites stand on the bottom edge of their tile and may stick out above it
        return (
            f"left:{(x - left) * 100 / width:.3f}%;"
            f"bottom:{(top + height - 1 - y) * 100 / height:.3f}%;"
            f"width:{span * 100 / width:.3f}%"
        )

    def sprite(src, x, y, span=1, css_class=""):
        # places seen before, but not in sight now, are dimmed
        dim = "" if (x, y) in game.visible else " dim"
        return f'<img class="sprite{dim} {css_class}" alt="" src="{src}" style="{position(x, y, span)}">'

    html = ['<div class="view">']

    for y in range(top, min(top + height, len(game.tiles) + 1)):
        for x in range(left, min(left + width, len(game.tiles[0]) + 1)):
            tile = game.tiles[y - 1][x - 1]
            if tile != "E" and (x, y) in game.explored:
                html.append(sprite(tileset[tile], x, y))

    def seen(x, y):
        return in_view(x, y) and (x, y) in game.explored

    def layer(name):
        """Sprites of a layer from the level config, as (y, html)."""
        for item in data.get(name, {}).values():
            x, y = item["x"], item["y"]
            span = max(1, item.get("z", x) - x)
            # wide sprites may start on a tile without floor, so any of their tiles will do
            if in_view(x, y) and any((x + i, y) in game.explored for i in range(span)):
                yield y, sprite(tileset[item["text"]], x, y, span)

    # things lying on the floor or hanging on the walls
    html += [image for _, image in layer("decor")]
    for image, positions, css_class in (
        (game_config.empty_chest_img, game.opened_chests, ""),
        (game_config.chest_img, game.chests, ""),
        (game_config.potion_img, game.potions, "potion"),
    ):
        html += [sprite(image, x, y, css_class=css_class) for x, y in sorted(positions) if seen(x, y)]
    html += [image for _, image in layer("voids")]

    # things standing on the floor: those closer to the viewer cover the ones behind them
    standing = [*layer("boxes"), *layer("torches")]
    if game.merchant and seen(*game.merchant):
        standing.append((game.merchant[1], sprite(game_config.merchant_img, *game.merchant)))
    for monster in game.monsters:
        x, y = monster.x, monster.y
        if monster.disguised:
            # drawn like a real chest, also when it is out of sight
            if seen(x, y):
                standing.append((y, sprite(game_config.chest_img, x, y)))
        elif (x, y) in game.visible:
            image = game_config.local_image(monster.stats["image"])
            size = monster.stats.get("size", 1)
            style = position(x - (size - 1) / 2, y, size)
            standing.append((y, f'<img class="sprite" alt="" src="{image}" style="{style}">'))
            if monster.hp < monster.max_hp:
                health = monster.hp * 100 / monster.max_hp
                bar = f'<div style="width:{health:.0f}%"></div>'
                standing.append((y, f'<div class="monster-hp" style="{position(x, y)}">{bar}</div>'))
    standing.append((player.y, sprite(game_config.player_img, player.x, player.y)))
    html += [image for _, image in sorted(standing, key=lambda item: item[0])]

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
    weapon = game_config.weapons[player.weapon]
    low, high = player.damage
    return (
        '<div class="hud">'
        f'<div class="hp-bar"><div style="width:{health:.0f}%"></div>'
        f"<span>❤️ {player.hp}/{player.max_hp}</span></div>"
        f'<span><img alt="{weapon["name"]}" src="{game_config.local_image(weapon["image"])}"> {low}-{high}</span>'
        f"<span>💰 {player.gold}</span>"
        f"<span>🧪 {player.potions}</span>"
        f"<span>⭐ Lvl {player.level} ({player.xp}/{player.xp_needed})</span>"
        f"<span>Floor {game.floor_label}</span>"
        "</div>"
    )


def render_log(game, lines=3):
    messages = "".join(f"<div>{message}</div>" for message in game.log[-lines:])
    return f'<div class="log">{messages}</div>'


def render_summary(game):
    stats = {
        "Floor": game.floor_label,
        "Level": game.player.level,
        "Weapon": game_config.weapons[game.player.weapon]["name"],
        "Kills": game.kills,
        "Gold": game.player.gold,
        "Steps": game.steps,
    }
    cells = "".join(f"<div><b>{value}</b>{name}</div>" for name, value in stats.items())
    return f'<div class="summary">{cells}</div>'
