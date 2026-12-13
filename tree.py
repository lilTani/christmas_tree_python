#!/usr/bin/env python3
"""Animated Christmas scene. Press Ctrl+C to stop."""

import os
import random
import shutil
import sys
import time

WIDTH, HEIGHT = 79, 28
CENTER = WIDTH // 2    # the tree, trunk, star and greeting share this column
TREE_TOP = 8           # rows above this are Santa's sky
FRAME_DELAY = 0.12
GROW_SPEED = 2         # frames needed to build one row of the tree
SNOW_COUNT = 55

RESET = "\033[0m"


def color(code):
    return f"\033[1;38;5;{code}m"


WHITE, YELLOW, GOLD, RED = color(255), color(226), color(220), color(196)
GREEN, DARKGREEN, BLUE = color(46), color(34), color(39)
CYAN, PINK, MAGENTA, ORANGE = color(51), color(213), color(201), color(208)
BROWN, SKIN = color(130), color(223)
LIGHTS = [RED, YELLOW, BLUE, PINK, CYAN, ORANGE, WHITE]
ORNAMENTS = {"o": RED, "@": GOLD, "&": MAGENTA}

# Only plain keyboard characters are used, so every one is exactly one
# column wide and the picture stays aligned in any terminal font.

# half-width of each tree row (three tiers); rows are always symmetrical
TIERS = [1, 2, 3, 4, 5, 3, 4, 5, 6, 7, 6, 7, 8, 9, 10, 11]


def make_tree():
    """Build a symmetrical, decorated tree."""
    rng = random.Random(7)  # fixed seed: same decorations every run
    rows = []
    for half in TIERS:
        body = [rng.choice("^^^^~~vv**o@&") for _ in range(2 * half - 1)]
        rows.append("/" + "".join(body) + "\\")
    return rows


TREE = make_tree()

SLEIGH = [
    r"      __*",
    r"     /__\ ",
    r" _._ ('o')",
    r"[#|+](>~<)_/)",
    r"\__________/",
    r" '-'----'-'",
]

REINDEER = [
    r"    \|/",
    r"    (o>",
    r"\___//",
    r" (__)",
]

# galloping legs
LEGS = [r" /  \ ", r" |  | ", r" \  / ", r" |  | "]

# presents on either side of the trunk
GIFTS = [
    r" _._   _._",
    r"[_|_] [_|_]",
]

MESSAGE = "* Merry Christmas from Santa! *"


def put(canvas, x, y, char, colour):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        canvas[y][x] = (char, colour)


def draw_sprite(canvas, lines, x, y, pick_colour):
    """Draw a multi-line sprite; leading spaces stay transparent."""
    for row, line in enumerate(lines):
        start = len(line) - len(line.lstrip())
        for col in range(start, len(line)):
            char = line[col]
            put(canvas, x + col, y + row, char, pick_colour(char, row, col))


def sleigh_colour(char, row, col):
    if row < 2:
        return WHITE if char in "*_" else RED
    if row in (2, 3) and col < 5:  # presents in the sleigh
        return {"#": GREEN, "+": BLUE, "|": GOLD}.get(char, MAGENTA)
    if row == 2:
        return SKIN
    if row == 3:
        return WHITE if char in ">~<" else RED
    return RED if row == 4 else GOLD


def reindeer_colour(char, row, col):
    if row == 0:
        return GOLD                # antlers
    if char == "@":
        return RED                 # Rudolph's nose
    return WHITE if char == "o" else BROWN


def gift_colour(char, row, col):
    return RED if col < 6 else BLUE


def draw_sleigh(canvas, t):
    """Santa flies in from the sky, then keeps circling across it."""
    x = t % (WIDTH + 50) - 36
    y = min(0, t // 5 - 6)         # glide down on arrival
    y += 1 if t % 12 < 6 else 0    # gentle up-and-down
    draw_sprite(canvas, SLEIGH, x, y, sleigh_colour)

    for i, offset in enumerate((16, 27)):
        deer = REINDEER + [LEGS[(t // 2 + i) % len(LEGS)]]
        if i == 1:
            deer = [line.replace(">", "@") for line in deer]
        draw_sprite(canvas, deer, x + offset, y, reindeer_colour)

    for col in [13, 14, 15, 22, 23, 24, 25, 26]:  # reins
        put(canvas, x + col, y + 2, "~", GOLD)


def draw_tree(canvas, frame):
    """Build the tree from the trunk upwards, then add the star."""
    built = frame // GROW_SPEED    # rows finished so far
    bottom = TREE_TOP + len(TREE)  # first trunk row

    for row in range(min(built, 2)):
        for col, char in enumerate("|||||"):
            put(canvas, CENTER - 2 + col, bottom + 1 - row, char, BROWN)

    rows = max(0, min(built - 2, len(TREE)))
    for row in range(len(TREE) - rows, len(TREE)):
        line = TREE[row]
        left = CENTER - len(line) // 2
        for col, char in enumerate(line):
            if col == 0 or col == len(line) - 1:
                colour = GREEN
            elif char in ORNAMENTS:
                # baubles shimmer now and then
                shine = (frame + row * 3 + col) % 17 == 0
                colour = WHITE if shine else ORNAMENTS[char]
            elif char == "*":
                # fairy lights change colour
                colour = LIGHTS[(frame // 3 + row * 2 + col) % len(LIGHTS)]
            else:
                colour = GREEN if (row + col) % 4 == 0 else DARKGREEN
            put(canvas, left + col, TREE_TOP + row, char, colour)

    if rows == len(TREE):
        star_colour = YELLOW if frame % 6 < 3 else WHITE
        put(canvas, CENTER, TREE_TOP - 1, "*", star_colour)


def new_flake(anywhere=False):
    return {
        "x": random.uniform(0, WIDTH - 1),
        "y": random.uniform(0, HEIGHT - 1) if anywhere else 0.0,
        "speed": random.uniform(0.2, 0.6),
        "char": random.choice("..'**"),
    }


def move_snow(flakes):
    for i, flake in enumerate(flakes):
        flake["y"] += flake["speed"]
        flake["x"] = (flake["x"] + random.uniform(-0.3, 0.3)) % WIDTH
        if flake["y"] >= HEIGHT:
            flakes[i] = new_flake()


def render(frame, flakes):
    canvas = [[(" ", "")] * WIDTH for _ in range(HEIGHT)]

    # snow goes first, so it falls behind everything else
    for flake in flakes:
        put(canvas, int(flake["x"]), int(flake["y"]), flake["char"], WHITE)

    draw_tree(canvas, frame)

    # once the tree is complete: presents, greeting and Santa
    since_done = frame - (len(TREE) + 2) * GROW_SPEED
    if since_done >= 0:
        for x in (CENTER - 15, CENTER + 5):
            draw_sprite(canvas, GIFTS, x, TREE_TOP + len(TREE), gift_colour)

        left = CENTER - len(MESSAGE) // 2
        for i, char in enumerate(MESSAGE):
            put(canvas, left + i, HEIGHT - 1, char,
                [RED, WHITE, GREEN][((i + frame) // 2) % 3])

        draw_sleigh(canvas, since_done)

    return "\n".join(
        "".join(colour + char for char, colour in row) + RESET + "\033[K"
        for row in canvas
    )


def main():
    if os.name == "nt":
        os.system("")  # enables ANSI colours on Windows

    flakes = [new_flake(anywhere=True) for _ in range(SNOW_COUNT)]

    # use a separate blank screen (nothing else visible) and hide the cursor
    sys.stdout.write("\033[?1049h\033[?25l\033[2J")
    try:
        frame, last_size = 0, None
        while True:
            size = shutil.get_terminal_size()
            if size != last_size:
                sys.stdout.write("\033[2J")  # wipe leftovers after a resize
                last_size = size

            sys.stdout.write("\033[H")
            if size.columns < WIDTH or size.lines < HEIGHT:
                # drawing into a small window would scroll and repeat the tree
                sys.stdout.write(
                    f"\033[2JEnlarge the window to {WIDTH}x{HEIGHT} "
                    f"(now {size.columns}x{size.lines})"
                )
            else:
                sys.stdout.write(render(frame, flakes))
                move_snow(flakes)
                frame += 1

            sys.stdout.flush()
            time.sleep(FRAME_DELAY)
    except KeyboardInterrupt:
        pass
    finally:
        # restore the cursor and the original screen
        sys.stdout.write(RESET + "\033[?25h\033[?1049l")
        sys.stdout.flush()


if __name__ == "__main__":
    main()