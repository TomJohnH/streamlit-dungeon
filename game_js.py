# Streamlit has no keyboard events, so key presses are translated into clicks on the
# on-screen buttons. Buttons are looked up on every press because streamlit may recreate them.
keyboard_script = """<script>
const parentWindow = window.parent;
const doc = parentWindow.document;

const KEY_TO_BUTTON = {
  ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down',
  KeyA: 'left', KeyD: 'right', KeyW: 'up', KeyS: 'down',
  KeyQ: 'potion',
  Digit1: 'shop_1', Digit2: 'shop_2', Digit3: 'shop_3', Escape: 'leave',
};
const MIN_DELAY_MS = 80;
let lastPress = 0;

function onKeyDown(event) {
  if (event.ctrlKey || event.metaKey || event.altKey) return;
  if (event.target.closest && event.target.closest('input, textarea, audio')) return;

  const name = KEY_TO_BUTTON[event.code];
  const button = name && doc.querySelector('.st-key-' + name + ' button');
  if (!button) return;

  event.preventDefault();
  const now = performance.now();
  if (now - lastPress < MIN_DELAY_MS) return;
  lastPress = now;
  button.click();
}

// replace the listener left over from a previous run of this script
if (parentWindow.dungeonKeyListener) {
  doc.removeEventListener('keydown', parentWindow.dungeonKeyListener);
}
parentWindow.dungeonKeyListener = onKeyDown;
doc.addEventListener('keydown', onKeyDown);
</script>"""
