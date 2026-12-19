import base64
import mimetypes
from functools import lru_cache
from pathlib import Path

GRAPHICS_DIR = Path(__file__).parent / "graphics"


@lru_cache(maxsize=None)
def local_image(path):
    """
    Return a file from the graphics folder as a data URI usable in <img src="...">.

    Args:
        path (str): Path relative to the graphics folder, e.g. "tileset/box.png".
                    File names are case-sensitive on streamlit.app (Linux).
    """
    mime_type = mimetypes.guess_type(path)[0]
    encoded = base64.b64encode((GRAPHICS_DIR / path).read_bytes()).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"


# ---------------- levels configuration ----------------

level_config = """
{   
    "level1": {
        "level_csv": "level1.csv",
        "player_xy": {
            "x":4,
            "y":5
            },
        "exit":{
            "x":33,
            "y":4
        },
        "monsters": {
            "monster1":{"x":42,"y":30,"type":"skeleton"},
            "monster2":{"x":24,"y":22,"type":"imp"},
            "monster3":{"x":40,"y":12,"type":"mimic"},
            "monster4":{"x":6,"y":15,"type":"imp"},
            "monster5":{"x":26,"y":34,"type":"skeleton"},
            "monster6":{"x":41,"y":20,"type":"skeleton"}
            },
        "boxes": {
            "box1":{"text":"BOX", "x":4, "y":17, "z":4},
            "box2":{"text":"BOX", "x":6, "y":3, "z":6},
            "box3":{"text":"BOX", "x":37, "y":29, "z":37}
        },
        "voids": {
            "void1":{"text":"DR", "x":47, "y":13, "z":49},
            "void2":{"text":"DR", "x":19, "y":23, "z":21},
            "void3":{"text":"DR", "x":16, "y":11, "z":18},
            "void4":{"text":"DR", "x":40, "y":37, "z":42}
        },
        "torches": {
            "torch1":{"text":"T", "x":21, "y":5},
            "torch2":{"text":"T", "x":18, "y":25},
            "torch3":{"text":"T", "x":22, "y":25},
            "torch4":{"text":"T", "x":46, "y":30},
            "torch5":{"text":"T", "x":33, "y":13}
        }, 
        "bubbles": {
            "bubble1":{"text":"What?", "x":7, "y":5},
            "bubble2":{"text":"Strange", "x":16, "y":11},
            "bubble3":{"text":"Monsters?", "x":14, "y":7},
            "bubble4":{"text":"box (ツ)", "x":10, "y":6}
        },
        "potions": {
            "potion1":{"x":28, "y":29},
            "potion2":{"x":40, "y":28}
        },
        "chests": {
            "chest1":{"x":18, "y":6},
            "chest2":{"x":20, "y":25, "weapon":"short_sword"}
        },
        "merchant": {"x":45, "y":30, "stock":["potion", "steel_sword"]}
    },
    "level2": {
        "level_csv": "level2.csv",
        "player_xy": {
            "x":4,
            "y":5
            },
        "exit":{
            "x":24,
            "y":5
        },
        "monsters": {
            "monster1":{"x":4,"y":28,"type":"skeleton"},
            "monster2":{"x":17,"y":13,"type":"skeleton"},
            "monster3":{"x":17,"y":21,"type":"imp"},
            "monster4":{"x":24,"y":27,"type":"skeleton"},
            "monster5":{"x":10,"y":27,"type":"mimic"},
            "monster6":{"x":24,"y":7,"type":"ogre"},
            "monster7":{"x":13,"y":22,"type":"imp"},
            "monster8":{"x":30,"y":28,"type":"skeleton"},
            "monster9":{"x":30,"y":11,"type":"ogre"},
            "monster10":{"x":20,"y":31,"type":"skeleton"}
            },
        "boxes": {
            "box1":{"text":"BOX", "x":10, "y":6, "z":10}
        },
        "voids": {
            "void1":{"text":"DR", "x":25, "y":26, "z":27},
            "void2":{"text":"DR", "x":25, "y":6, "z":27}
        },
        "torches": {
            "torch1":{"text":"T", "x":3, "y":19},
            "torch2":{"text":"T", "x":21, "y":11}
        }, 
        "bubbles": {
            "bubble1":{"text":"What?", "x":7, "y":7},
            "bubble2":{"text":"Strange", "x":11, "y":11},
            "bubble3":{"text":"Monsters?", "x":13, "y":3},
            "bubble5":{"text":"box (ツ)", "x":10, "y":6}
        },
        "potions": {
            "potion1":{"x":18, "y":3},
            "potion2":{"x":10, "y":28},
            "potion3":{"x":28, "y":19}
        },
        "chests": {
            "chest1":{"x":4, "y":14},
            "chest2":{"x":4, "y":30},
            "chest3":{"x":30, "y":5},
            "chest4":{"x":30, "y":14},
            "chest5":{"x":30, "y":30}
        },
        "merchant": {"x":20, "y":19, "stock":["potion", "steel_sword", "war_hammer"]}
    }
}
"""

# levels in the order they are played; add a name here (and its config above) to extend the game
level_order = ["level1", "level2"]

# ---------------- balance ----------------

player_stats = {
    "hp": 20,
    "weapon": "dagger",
    "potions": 0,
}

# damage: min, max per hit. Weapons without a price cannot be sold by a merchant
weapons = {
    "dagger": {"name": "Dagger", "image": "tileset/weapon_dagger_steel.png", "damage": (2, 5)},
    "short_sword": {"name": "Short sword", "image": "tileset/weapon_sword_small.png", "damage": (3, 6)},
    "steel_sword": {"name": "Steel sword", "image": "tileset/weapon_sword_steel.png", "damage": (4, 8), "price": 35},
    "war_hammer": {"name": "War hammer", "image": "tileset/weapon_hammer.png", "damage": (6, 10), "price": 70},
}

potion_price = 12

# bonuses for gaining an experience level; level n needs n * xp_per_level xp to advance
xp_per_level = 10
level_up_hp = 5
level_up_damage = 1

potion_heal = 10
chest_gold = (5, 20)

# chase: chance to step towards the player when they can be seen (otherwise the monster wanders)
# speed: actions per turn; 2 moves two tiles, 0.5 acts every other turn (never more than one attack per turn)
# gold: min, max dropped when defeated
# optional - size: sprite width in tiles, disguise: looks like a chest until touched
monster_types = {
    "skeleton": {"name": "Skeleton", "image": "other/monster.gif", "hp": 8, "damage": (2, 5), "xp": 5, "gold": (2, 6), "chase": 0.6, "speed": 1},
    "imp": {"name": "Imp", "image": "other/imp.gif", "hp": 4, "damage": (1, 3), "xp": 3, "gold": (1, 4), "chase": 0.8, "speed": 2},
    "mimic": {"name": "Mimic", "image": "other/mimic.png", "hp": 10, "damage": (2, 5), "xp": 8, "gold": (10, 20), "chase": 0.3, "speed": 1, "disguise": True},
    "ogre": {"name": "Ogre", "image": "tileset/monster_ogre.png", "hp": 20, "damage": (4, 8), "xp": 15, "gold": (15, 25), "chase": 0.9, "speed": 0.5, "size": 2},
}

# monsters further away than this (in tiles, on either axis) do not act
monster_sight = 8

# fog of war: how far the player (and the monsters chasing them) can see, in tiles
view_radius = 7

# ---------------- camera ----------------

# size of the visible part of the map in tiles; keep in sync with aspect-ratio in style.css
view_width = 21
view_height = 13

# ---------------- tilset dictionary ----------------

tileset = {
    "@": local_image("other/player.gif"),
    "W": local_image("tileset/wall_center.png"),  # wall
    "FP": local_image("tileset/floor_plain.png"),  # floor_plain
    "CAT": local_image("other/cat.gif"),  # cat
    "M": local_image("other/monster.gif"),  # monster, skeleton
    "FS": local_image("tileset/floor_stain_1.png"),
    "E": "data:image/gif;base64,R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw==",
    "FE3": local_image("tileset/floor_edge_3.png"),  # floor_edge_3
    "WON": local_image("tileset/Wall_outer_n.png"),  # Wall_outer_n
    "WOE": local_image("tileset/Wall_outer_e.png"),  # Wall_outer_e
    "WONE": local_image("tileset/Wall_outer_ne.png"),  # Wall_outer_ne
    "WOW": local_image("tileset/Wall_outer_w.png"),  # Wall_outer_w
    "WONW": local_image("tileset/Wall_outer_nw.png"),  # wall_outer_nw
    "WFR": local_image("tileset/Wall_front_right.png"),  # wall front right
    "WTR": local_image("tileset/wall_top_right.png"),  # wall top right
    # "DK": local_image("tileset/wall_missing_brick_2.png"),  # darkness
    "WMB": local_image("tileset/wall_missing_brick_2.png"),  # wall missing brick 1
    "BOX": local_image("tileset/box.png"),  # box
    "DR": local_image("tileset/darkness_right.png"),  # darkenss right
    "DB": local_image("tileset/darkness_bottom.png"),  # darkness bottom
    "T": local_image("other/torch.gif"),  # torch
    "FMN1": local_image("tileset/floor_mud_n_1.png"),  # floor_mud_n_1
    "FMN2": local_image("tileset/floor_mud_n_2.png"),  # floor_mud_n_2
    "FMNE": local_image("tileset/floor_mud_ne.png"),  # floor_mud_ne
    "CGOF": local_image("tileset/chest_golden_open_full.png"),  # chest_golden_open_full
    "CGOO": local_image("tileset/chest_open_empty.png"),  # chest_open_empty
    "FL": local_image("tileset/Floor_ladder.png"),  # Floor_ladder
}

tileset_movable = {
    "@": True,
    "W": False,
    "FP": True,  # floor_plain
    "CAT": True,
    "M": True,  # monster, skeleton
    "FS": True,
    "E": False,
    "FE3": False,  # floor_edge_3
    "WON": False,  # wall outer n
    "WOE": False,  # wall outer e
    "WONE": False,  # wall outer ne
    "WOW": False,  # wall outer w
    "WONW": False,  # wall_outer_nw
    "WFR": False,  # wall front right
    "WTR": False,  # wall top right
    "DK": False,  # darkness
    "WMB": False,  # wall missing brick
    "BOX": False,  # box
    "DR": False,  # darkenss right
    "DB": False,  # darkness bottom
    "T": False,  # torch
    "FMN1": True,  # floor mud n1
    "FMN2": True,
    "FMNE": True,  # floor mud ne
    "FL": True,
}

player_img = local_image("other/player.gif")
chest_img = local_image("tileset/chest_golden_open_full.png")
merchant_img = local_image("tileset/npc_merchant.png")
potion_img = local_image("tileset/flask_big_red.png")
