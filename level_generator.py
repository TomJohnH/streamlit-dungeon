"""
Random levels. generate_level() returns the same structure as a level in
game_config.level_config, plus the grid of tile names under "tiles".
Coordinates are 1-based, like everywhere else in the game.
"""

import random
from collections import deque

import game_config

WIDTH, HEIGHT = 50, 38
ROOMS = (7, 10)
ROOM_WIDTH, ROOM_HEIGHT = (5, 11), (4, 7)
NEIGHBOURS = ((1, 0), (-1, 0), (0, 1), (0, -1))

HINTS = ["Strange", "What?", "So dark...", "Did you hear that?", "It smells here", "Monsters?"]


def generate_level(floor_number, rng=random):
    """Create a random level; a higher floor_number means stronger monsters and better loot."""
    while True:
        level = try_level(floor_number, rng)
        if level:
            return level


def try_level(floor_number, rng):
    rooms = place_rooms(rng)
    if len(rooms) < ROOMS[0]:
        return None

    floor = set()
    for room in rooms:
        floor.update(room_tiles(room))
    dig_corridors(rooms, floor, rng)
    widen_thin_walls(floor)

    # the ladder is in the room furthest from the start
    start = center(rooms[0])
    distance = distances(start, floor)
    end = max((center(room) for room in rooms[1:]), key=distance.get)

    tiles = draw_tiles(floor, rng)
    decor, fountains = decorate(rooms, tiles, rng)
    tiles[end[1] - 1][end[0] - 1] = "FL"

    taken = {start, end} | fountains
    obstacles = place_obstacles(rooms, tiles, floor, taken, rng)
    solid = {(o["x"], o["y"]) for o in obstacles}
    # things standing right behind an obstacle would be covered by it
    taken |= solid | {(x, y - i) for x, y in solid for i in (1, 2)}

    free_floor = floor - solid
    distance = distances(start, free_floor)
    if len(distance) != len(free_floor):
        return None  # should not happen, but never hand out a level that cannot be finished

    first_room = set(room_tiles(rooms[0]))
    spots = [p for room in rooms for p in room_tiles(room) if p not in taken]
    rng.shuffle(spots)

    def take(allowed=lambda p: True):
        """Pick a random free spot in a room."""
        spot = next(p for p in spots if allowed(p))
        spots.remove(spot)
        return {"x": spot[0], "y": spot[1]}

    def has_space_around(p):
        return around(*p) <= free_floor

    def far_from_start(p):
        return p not in first_room and distance[p] > 8

    level = {
        "tiles": tiles,
        "player_xy": {"x": start[0], "y": start[1]},
        "exit": {"x": end[0], "y": end[1]},
        "boxes": number(obstacles),
        "decor": number(decor),
        "torches": number(place_torches(rooms, tiles, rng)),
    }
    if rng.random() < game_config.merchant_chance:
        # merchants cannot be walked through, so they must not stand in a doorway
        priced = [name for name, weapon in game_config.weapons.items() if "price" in weapon]
        stock = ["potion"] + priced[: floor_number + 1]
        level["merchant"] = {**take(has_space_around), "stock": stock}

    level["chests"] = number(
        [{**take(), **chest_content(floor_number, rng)} for _ in range(rng.randint(3, 5))]
    )
    level["potions"] = number([take() for _ in range(rng.randint(2, 3))])
    level["bubbles"] = number([{**take(), "text": rng.choice(HINTS)} for _ in range(2)])
    level["monsters"] = number(
        [{**take(far_from_start), "type": name} for name in choose_monsters(floor_number, rng)]
    )
    return level


def number(items):
    """Turn a list into the {"1": item, ...} form used by the level config."""
    return {str(i): item for i, item in enumerate(items, start=1)}


# ------------------------------------------------------------
#
#                        Layout
#
# ------------------------------------------------------------


def place_rooms(rng):
    """Return a list of rooms (x, y, width, height) that keep a distance from each other."""
    rooms, target = [], rng.randint(*ROOMS)
    for _ in range(300):
        w, h = rng.randint(*ROOM_WIDTH), rng.randint(*ROOM_HEIGHT)
        # leave space for the walls: two tiles above, one on the other sides
        x, y = rng.randint(2, WIDTH - w), rng.randint(3, HEIGHT - h)
        if all(
            x + w + 3 <= rx or rx + rw + 3 <= x or y + h + 4 <= ry or ry + rh + 4 <= y
            for rx, ry, rw, rh in rooms
        ):
            rooms.append((x, y, w, h))
            if len(rooms) == target:
                break
    return rooms


def center(room):
    x, y, w, h = room
    return x + w // 2, y + h // 2


def room_tiles(room):
    x, y, w, h = room
    return [(x + i, y + j) for j in range(h) for i in range(w)]


def around(x, y):
    """The tile and its eight neighbours."""
    return {(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)}


def dig_corridors(rooms, floor, rng):
    """Connect every room to the closest one already connected, then add two loops."""

    def length(link):
        (ax, ay), (bx, by) = center(link[0]), center(link[1])
        return abs(ax - bx) + abs(ay - by)

    connected, waiting, links = [rooms[0]], rooms[1:], []
    while waiting:
        link = min(((a, b) for a in connected for b in waiting), key=length)
        links.append(link)
        connected.append(link[1])
        waiting.remove(link[1])
    links += [rng.sample(rooms, 2) for _ in range(2)]

    for a, b in links:
        (ax, ay), (bx, by) = center(a), center(b)
        corner_x, corner_y = rng.choice([(ax, by), (bx, ay)])
        floor.update((x, corner_y) for x in range(min(ax, bx), max(ax, bx) + 1))
        floor.update((corner_x, y) for y in range(min(ay, by), max(ay, by) + 1))


def widen_thin_walls(floor):
    """
    Remove walls too thin to be drawn: there must be at least three tiles between floors
    above each other and two between floors next to each other.
    """
    while True:
        gaps = set()
        for x, y in floor:
            for dx, dy, size in ((1, 0, 1), (0, 1, 1), (0, 1, 2)):
                if (x + dx * (size + 1), y + dy * (size + 1)) in floor:
                    gaps.update((x + dx * i, y + dy * i) for i in range(1, size + 1))
        if gaps <= floor:
            return
        floor |= gaps


def distances(start, floor):
    """Number of steps from start to every floor tile that can be reached."""
    found, queue = {start: 0}, deque([start])
    while queue:
        x, y = queue.popleft()
        for dx, dy in NEIGHBOURS:
            p = (x + dx, y + dy)
            if p in floor and p not in found:
                found[p] = found[(x, y)] + 1
                queue.append(p)
    return found


# ------------------------------------------------------------
#
#                        Looks
#
# ------------------------------------------------------------


def draw_tiles(floor, rng):
    return [
        [
            floor_tile(x, y, floor, rng) if (x, y) in floor else wall_tile(x, y, floor, rng)
            for x in range(1, WIDTH + 1)
        ]
        for y in range(1, HEIGHT + 1)
    ]


def floor_tile(x, y, floor, rng):
    """Floor gets a shadow next to the walls."""
    above = (x, y - 1) not in floor
    left, right = (x - 1, y) not in floor, (x + 1, y) not in floor
    if above and left != right:
        return "Floor_stain_nw" if left else "Floor_stain_ne"
    if above:
        return rng.choice(["FS", "floor_stain_2", "floor_stain_3"])
    if left != right:
        return "Floor_stain_w" if left else "Floor_stain_e"
    return "Edge_single_crack" if rng.random() < 0.01 else "FP"


def wall_tile(x, y, floor, rng):
    """
    A wall above the floor is a row of bricks with a ledge over it, a wall below the floor
    is just the edge of the floor, and walls on the sides are thin bars.
    """

    def is_floor(i, j):
        return (x + i, y + j) in floor

    def is_open(i):
        # floor, or the bricks above it
        return is_floor(i, 0) or is_floor(i, 1)

    if is_floor(0, 1):
        if is_floor(1, 0) != is_floor(-1, 0):
            return "Wall_inner_e" if is_floor(1, 0) else "Wall_inner_w"
        return "W"
    if is_floor(0, 2):
        if is_open(1) != is_open(-1):
            return "Wall_inner_se" if is_open(1) else "Wall_inner_sw"
        return "WON"
    if is_floor(0, -1):
        return rng.choice(["floor_edge_1", "floor_edge_2", "FE3"])
    if is_open(1):
        return "WOW"
    if is_open(-1):
        return "WOE"
    if is_floor(1, 2):
        return "WONW"
    if is_floor(-1, 2):
        return "WONE"
    return "E"


def decorate(rooms, tiles, rng):
    """
    Add fountains, flags, pipes and mud to the tiles.
    Returns a list of loose decorations and the positions of fountains.
    """
    fountain_color = rng.choice(["blue", "green", "red"])
    flag_color = rng.choice(["blue", "green", "red", "yellow"])
    decor, fountains = [], set()

    def tile(x, y):
        return tiles[y - 1][x - 1]

    def put(x, y, name):
        tiles[y - 1][x - 1] = name

    for index, room in enumerate(rooms):
        left, top, width, height = room

        if width >= 6 and height >= 5 and rng.random() < 0.6:
            # a patch of mud, away from the shadows along the walls
            w, h = rng.randint(3, width - 2), rng.randint(3, height - 2)
            x1 = rng.randint(left + 1, left + width - 1 - w)
            y1 = rng.randint(top + 1, top + height - 1 - h)
            for x, y in room_tiles((x1, y1, w, h)):
                side = "n" if y == y1 else "s" if y == y1 + h - 1 else ""
                side += "w" if x == x1 else "e" if x == x1 + w - 1 else ""
                name = f"floor_mud_{side or 'mid'}"
                if side in ("", "n", "s"):
                    name += rng.choice(["_1", "_2"])
                if tile(x, y) in ("FP", "Edge_single_crack"):
                    put(x, y, name)

        # places for wall decorations: plain bricks with plain bricks on both sides
        bricks = [
            x
            for x in range(left + 1, left + width - 1)
            if all(tile(x + i, top - 1) == "W" for i in (-1, 0, 1)) and tile(x, top - 2) == "WON"
        ]

        if index == 0:
            # the door the player came through
            x = center(room)[0]
            if x in bricks and x + 1 in bricks:
                decor.append({"text": "door_closed", "x": x, "y": top - 1, "z": x + 2})
                bricks = [b for b in bricks if not x - 1 <= b <= x + 2]
        elif bricks and rng.random() < 0.35:
            x = rng.choice(bricks)
            put(x, top - 2, "gargoyle_top_1")
            put(x, top - 1, f"wall_gargoyle_{fountain_color}_1")
            put(x, top, f"floor_gargoyle_{fountain_color}_basin")
            fountains.add((x, top))
            bricks = [b for b in bricks if abs(b - x) > 1]
        elif len(bricks) >= 3 and rng.random() < 0.6:
            for x in (bricks[0], bricks[-1]):
                put(x, top - 1, f"wall_flag_{flag_color}")
            bricks = bricks[1:-1]

        for x in bricks:
            if rng.random() < 0.15:
                name = rng.choice(game_config.wall_details)
                put(x, top - 1, name)
                if name == "wall_goo":
                    put(x, top, "floor_stain_goo")

        if rng.random() < 0.4:
            x, y = rng.choice(room_tiles(room))
            if tile(x, y) == "FP":
                decor.append({"text": "skull", "x": x, "y": y})

    return decor, fountains


def place_torches(rooms, tiles, rng):
    torches = []
    for room in rooms:
        x, y, w, _ = room
        # on plain bricks, and not on the entrance door in the middle of the first room
        bricks = [
            i
            for i in range(x, x + w)
            if tiles[y - 2][i - 1] == "W" and abs(i - center(room)[0]) > 1
        ]
        if bricks:
            torches.append({"text": "T", "x": rng.choice(bricks), "y": y - 1})
    return torches


def place_obstacles(rooms, tiles, floor, taken, rng):
    """Solid columns and crates, only where they cannot cut off a part of the level."""
    obstacles, taken = [], set(taken)
    for x, y, w, h in rooms:
        if w >= 7 and h >= 6 and rng.random() < 0.5:
            # a pair of columns with free space on all sides
            spots = [(x + 2, y + h - 3), (x + w - 3, y + h - 3)]
            names, free_tiles = ["column", "column"], 9
        else:
            # crates in the lower corners, with walls on two sides
            spots = [p for p in ((x, y + h - 1), (x + w - 1, y + h - 1)) if rng.random() < 0.4]
            names, free_tiles = [rng.choice(["BOX", "boxes_stacked"]) for _ in spots], 4

        for spot, name in zip(spots, names):
            free = around(*spot) & floor
            # plain floor is a part of the column image, so it looks wrong on mud
            on_mud = "mud" in tiles[spot[1] - 1][spot[0] - 1]
            if len(free) == free_tiles and not free & taken and not on_mud:
                obstacles.append({"text": name, "x": spot[0], "y": spot[1], "solid": True})
                taken |= free
    return obstacles


# ------------------------------------------------------------
#
#                        Content
#
# ------------------------------------------------------------


def chest_content(floor_number, rng):
    """Most chests have gold, some a weapon: {"weapon": name}."""
    if rng.random() >= game_config.chest_weapon_chance:
        return {}
    weapons = list(game_config.weapons)[1 : floor_number + 1]  # without the starting weapon
    return {"weapon": rng.choice(weapons)}


def choose_monsters(floor_number, rng):
    """Spend a budget, which grows with every floor, on monsters. Each costs its xp."""
    costs = {
        name: stats["xp"]
        for name, stats in game_config.monster_types.items()
        if stats["floors"][0] <= floor_number <= stats["floors"][1]
    }
    budget = game_config.monster_budget + game_config.monster_budget_per_floor * floor_number
    monsters = []
    while len(monsters) < game_config.max_monsters:
        affordable = [name for name, cost in costs.items() if cost <= budget]
        if not affordable:
            break
        monsters.append(rng.choice(affordable))
        budget -= costs[monsters[-1]]
    return monsters
