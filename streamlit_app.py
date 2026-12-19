import streamlit as st
import streamlit.components.v1 as components

import game_config
import game_def
import game_js

# -------------- refrence docs: --------------

# https://developer.mozilla.org/en-US/docs/Games/Techniques/Tilemaps

st.set_page_config(
    page_title="The Dungeon", page_icon="🗡️", initial_sidebar_state="collapsed"
)


def local_css(file_name):
    with open(file_name, encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


# ------------------------------------------------------------
#
#                        Callbacks
#
# ------------------------------------------------------------


def start_callback(endless):
    st.session_state["game"] = game_def.new_game(endless)


def menu_callback():
    del st.session_state["game"]


def move_callback(direction):
    game_def.move_player(st.session_state["game"], direction)


def potion_callback():
    game_def.drink_potion(st.session_state["game"])


def buy_callback(item):
    game_def.buy(st.session_state["game"], item)


def leave_shop_callback():
    game_def.leave_shop(st.session_state["game"])


# ------------------------------------------------------------
#
#                        Screens
#
# ------------------------------------------------------------


def intro_screen():
    col1, col2 = st.columns(2, gap="medium")
    with col1:
        st.image("graphics/other/dungeon_crawler.png")
        st.caption("The Dungeon: a streamlit dungeon crawler game")
    with col2:
        st.markdown(
            """
            Explore the depths of an ancient dungeon in the first streamlit-based
            dungeon crawler game! Defeat fearsome monsters, collect treasure and
            find the ladder on every floor.

            The **endless dungeon** is different every time and gets harder with every
            floor. The **classic dungeon** has two handmade floors.
            """
        )
        st.button(
            "Enter the endless dungeon",
            key="start",
            type="primary",
            on_click=start_callback,
            args=(True,),
            use_container_width=True,
        )
        st.button(
            "Classic dungeon",
            key="start_classic",
            on_click=start_callback,
            args=(False,),
            use_container_width=True,
        )
        st.audio("audio/intro.mp3", format="audio/mpeg")

    st.subheader("How to play")
    st.markdown(
        """
        - **Move:** arrow keys, WASD or the on-screen buttons
        - **Attack:** walk into a monster
        - **Trade:** walk into the merchant to spend your gold on potions and weapons
        - **Drink a potion:** Q or the 🧪 button. It takes a turn, so watch who is next to you
        - Monsters only act when you do, so take your time
        """
    )
    st.caption(
        "Create your own dungeon! Visit [GitHub](https://github.com/TomJohnH/streamlit-dungeon) "
        "and edit your levels with [The Dungeon editor](https://dungeon-editor.streamlit.app/)."
    )


def play_screen(game):
    st.markdown(game_def.render_hud(game), unsafe_allow_html=True)
    st.markdown(game_def.render_view(game), unsafe_allow_html=True)
    st.markdown(game_def.render_log(game), unsafe_allow_html=True)

    if game.shop_open:
        shop(game)
    else:
        controls()


def controls():
    # the keys become css classes (st-key-...) used by style.css and game_js.py
    with st.container(key="dpad"):
        st.button("▲", key="up", on_click=move_callback, args=("up",))
        st.button("◀", key="left", on_click=move_callback, args=("left",))
        st.button("🧪", key="potion", on_click=potion_callback)
        st.button("▶", key="right", on_click=move_callback, args=("right",))
        st.button("▼", key="down", on_click=move_callback, args=("down",))


def shop(game):
    with st.container(key="shop"):
        st.markdown(f"**Merchant:** What can I get you? You have 💰 {game.player.gold}")
        # the keys shop_1, shop_2, ... let game_js.py map them to the number keys
        for number, (item, label, price) in enumerate(game_def.shop_offers(game), start=1):
            st.button(
                f"[{number}] {label} for 💰 {price}",
                key=f"shop_{number}",
                on_click=buy_callback,
                args=(item,),
                disabled=game.player.gold < price,
                use_container_width=True,
            )
        st.button(
            "Leave (Esc)",
            key="leave",
            on_click=leave_shop_callback,
            use_container_width=True,
        )


def end_screen(game):
    if game.status == "won":
        st.header("🏆 You escaped the dungeon!")
        st.write("Thank you for playing. More content coming soon!")
    else:
        st.header("💀 You have been defeated")
        st.write(f"Your journey ended on floor {game.level_index + 1}. Killed by: {game.killed_by}.")

    st.markdown(game_def.render_summary(game), unsafe_allow_html=True)
    st.button(
        "Play again",
        key="restart",
        type="primary",
        on_click=start_callback,
        args=(game.endless,),
    )
    st.button("Main menu", key="menu", on_click=menu_callback)

    if game.status == "won":
        st.markdown(
            '<a class="coffee" href="https://www.buymeacoffee.com/tomjohn">'
            f'<img alt="" src="{game_config.local_image("other/coffe.png")}">Buy me a coffee</a>',
            unsafe_allow_html=True,
        )


def developer_options(game):
    """Cheats, only available when the app is opened with ?dev=1"""
    with st.sidebar:
        st.subheader("Developer options")
        game.god_mode = st.checkbox("God mode", value=game.god_mode)
        game.fly_mode = st.checkbox("Fly mode", value=game.fly_mode)
        st.caption(f"Player x: {game.player.x}, y: {game.player.y}")


# ------------------------------------------------------------
#
#                        Main
#
# ------------------------------------------------------------

local_css("style.css")

game = st.session_state.get("game")

# a game started before an update of the code does not fit the new version: start over
if not isinstance(game, game_def.Game):
    intro_screen()
elif game.status == "playing":
    if st.query_params.get("dev") == "1":
        developer_options(game)
    play_screen(game)
else:
    end_screen(game)

components.html(game_js.keyboard_script, height=0, width=0)
