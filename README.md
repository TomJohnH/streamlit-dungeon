# Streamlit Dungeon Crawler

Explore the depths of an ancient dungeon in the first streamlit-based dungeon crawler game! Navigate through dangerous traps, defeat fearsome monsters and uncover the secrets of the DuNgeOn. With intuitive controls and beautiful graphics, this game will keep you entertained for hours. Experience the thrill of adventure as you progress through levels and uncover powerful treasures. Join the adventure today and become the hero of the dungeon!

## Technical side

Streamlit recalculates whole app in response to user input. This feature can be used to create interactive applications, such as a dungeon crawler game, where the user interacts with the page and the page updates in real-time to reflect the changes.

[dungeon.streamlit.app](https://dungeon.streamlit.app)

## How to play

Move with the arrow keys, WASD or the on-screen buttons. Walk into a monster to attack it, press Q to drink a potion, and find the ladder on every floor. Monsters only act when you do. Walk into the merchant to spend gold on potions and weapons (number keys buy, Esc leaves).

Open the app with `?dev=1` in the address to get the developer options (god mode and fly mode).

The endless dungeon is random and gets harder with every floor, the classic one has two handmade floors. To add a handmade level, put its csv file in the main folder, add its config to `level_config` in `game_config.py` and its name to `level_order`. Balance settings are in the same file.

**Change log:**

19.12.2026
- endless dungeon with random levels that get harder with every floor (`level_generator.py`)
- many more tiles, monsters and weapons from the tileset
- fog of war: you only see what is in your line of sight
- merchant and weapons, so gold is finally useful
- new monster types: fast imps, mimics disguised as chests and a slow but strong ogre
- turn-based combat: walk into monsters to attack them, monsters have health
- potions, experience levels and multiple floors
- camera follows the player, so the game is faster and no longer needs auto-scrolling
- new start and end screens, status bar, message log, WASD and on-screen controls
- developer options are hidden behind `?dev=1`

11.05.2023
- working on procedurally generated levels

27.04.2023
- major refactor in progress

24.04.2023
- Level2 beta-tests are now live

14.04.2023
- Updated to streamlit 1.21.0

12.03.2023
- additional developer options available: god mode and fly mode. God mode gives the player 999 hp, fly mode ignores walls

09.03.2023
- added aggressive monsters - monsters are pursuing the player
- refactored almost whole code

18.02.2023
- ongoing modularization and code refactoring

01.02.2023
- added intro audio
- now you can gather gold

31.01.2023
- new enemy added - mimic

29.01.2023
- added intro screen
- added damage mechanics

28.01.2023
- completely new engine - WIP
