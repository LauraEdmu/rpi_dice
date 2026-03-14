#!/usr/bin/env python3
"""
Graphical OLED dice roller for SH1107 128x128 SPI display.

What it does:
- asks in the terminal which die to roll
- shows a stylised rolling/tumbling animation on the OLED
- reveals the result clearly with custom bitmap text/digits
- returns to an idle screen showing the last result in a larger badge

Pins used:
    GND -> 6
    VCC -> 1 (3V3)
    SCL -> 23 (GPIO11 / SPI SCLK)
    SDA -> 19 (GPIO10 / SPI MOSI)
    RES -> 22 (GPIO25)
    DC  -> 18 (GPIO24)
    CS  -> 24 (GPIO8 / CE0)
"""

from luma.core.interface.serial import spi
from luma.oled.device import sh1107
from luma.core.render import canvas

import math
import random
import time


# ---------------------------------------------------------------------
# Display setup
# ---------------------------------------------------------------------

def create_display():
    serial = spi(
        port=0,
        device=0,
        gpio_DC=24,
        gpio_RST=25,
        bus_speed_hz=4_000_000,
    )

    device = sh1107(
        serial,
        width=128,
        height=128,
    )

    return device


# ---------------------------------------------------------------------
# Custom bitmap font (5x7)
# ---------------------------------------------------------------------

PIXEL_FONT = {
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    "/": ["00001", "00010", "00100", "01000", "10000", "00000", "00000"],

    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "10000", "11110", "00001", "00001", "11110"],
    "6": ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],

    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00001", "00001", "00001", "00001", "10001", "10001", "01110"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
}


def bitmap_text_size(text, scale=1, spacing=1):
    text = text.upper()
    char_w = 5 * scale
    char_h = 7 * scale

    if not text:
        return 0, char_h

    width = len(text) * char_w + (len(text) - 1) * spacing
    return width, char_h


def draw_bitmap_char(draw, x, y, ch, scale=1):
    ch = ch.upper()
    pattern = PIXEL_FONT.get(ch, PIXEL_FONT[" "])

    for row_idx, row in enumerate(pattern):
        for col_idx, bit in enumerate(row):
            if bit == "1":
                x1 = x + col_idx * scale
                y1 = y + row_idx * scale
                x2 = x1 + scale - 1
                y2 = y1 + scale - 1
                draw.rectangle((x1, y1, x2, y2), fill="white")


def draw_bitmap_text(draw, x, y, text, scale=1, spacing=1):
    text = text.upper()
    char_w = 5 * scale

    for i, ch in enumerate(text):
        cx = x + i * (char_w + spacing)
        draw_bitmap_char(draw, cx, y, ch, scale=scale)


def draw_bitmap_text_centered(draw, text, y, scale=1, spacing=1):
    w, _ = bitmap_text_size(text, scale=scale, spacing=spacing)
    x = (128 - w) // 2
    draw_bitmap_text(draw, x, y, text, scale=scale, spacing=spacing)


def draw_bitmap_text_centered_at(draw, text, cx, cy, scale=1, spacing=1):
    w, h = bitmap_text_size(text, scale=scale, spacing=spacing)
    x = cx - (w // 2)
    y = cy - (h // 2)
    draw_bitmap_text(draw, x, y, text, scale=scale, spacing=spacing)


# ---------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------

def clamp(value, low, high):
    return max(low, min(high, value))


def ease_out_cubic(t):
    return 1 - (1 - t) ** 3


def regular_polygon_points(cx, cy, radius, vertices, rotation=0.0):
    pts = []
    for i in range(vertices):
        a = rotation + (2 * math.pi * i / vertices) - (math.pi / 2)
        x = cx + math.cos(a) * radius
        y = cy + math.sin(a) * radius
        pts.append((int(x), int(y)))
    return pts


def representative_vertices(die_sides):
    return {
        4: 3,
        6: 4,
        8: 4,
        10: 5,
        12: 6,
        20: 8,
    }[die_sides]


def base_rotation_for_die(die_sides):
    return {
        4: 0.0,
        6: math.pi / 4,
        8: 0.0,
        10: 0.0,
        12: math.pi / 6,
        20: math.pi / 8,
    }[die_sides]


# ---------------------------------------------------------------------
# Drawing primitives
# ---------------------------------------------------------------------

def draw_frame(draw):
    draw.rectangle((0, 0, 127, 127), outline="white", fill="black")
    draw.rectangle((3, 3, 124, 124), outline="white", fill="black")


def draw_floor(draw, y=104):
    draw.line((10, y, 117, y), fill="white")


def draw_shadow(draw, cx, floor_y, height_above_floor, width_hint):
    width = clamp(int(width_hint - height_above_floor * 0.18), 8, 24)
    height = clamp(int(width * 0.22), 2, 6)
    x1 = cx - width
    y1 = floor_y + 4 - height
    x2 = cx + width
    y2 = floor_y + 4 + height
    draw.ellipse((x1, y1, x2, y2), outline="white")


def draw_sparkle(draw, x, y, size=4):
    draw.line((x - size, y, x + size, y), fill="white")
    draw.line((x, y - size, x, y + size), fill="white")
    draw.line((x - size + 1, y - size + 1, x + size - 1, y + size - 1), fill="white")
    draw.line((x - size + 1, y + size - 1, x + size - 1, y - size + 1), fill="white")


def draw_progress_dots(draw, active, total=8, y=116):
    spacing = 10
    start_x = 64 - ((total - 1) * spacing // 2)

    for i in range(total):
        x = start_x + i * spacing
        r = 2 if i <= active else 1
        draw.ellipse(
            (x - r, y - r, x + r, y + r),
            outline="white",
            fill="white" if i <= active else None,
        )


def draw_motion_trail(draw, die_sides, trail):
    vertices = representative_vertices(die_sides)
    base_rot = base_rotation_for_die(die_sides)

    for i, (cx, cy, size, angle) in enumerate(trail[-3:]):
        radius = max(6, int(size - (2 - i) * 2))
        pts = regular_polygon_points(cx, cy, radius, vertices, rotation=base_rot + angle)
        draw.polygon(pts, outline="white")


def draw_wire_die(draw, die_sides, cx, cy, size, angle, value=None, final=False):
    vertices = representative_vertices(die_sides)
    base_rot = base_rotation_for_die(die_sides)

    depth = clamp(int(size * 0.22), 4, 10)
    dx = int(math.cos(angle * 1.6) * depth)
    dy = int(math.sin(angle * 1.2) * depth * 0.6 - depth * 0.25)

    front = regular_polygon_points(
        cx, cy, size, vertices, rotation=base_rot + angle
    )
    back = regular_polygon_points(
        cx + dx, cy + dy, int(size * 0.92), vertices, rotation=base_rot + angle + 0.18
    )

    draw.polygon(back, outline="white")

    for p_front, p_back in zip(front, back):
        draw.line((p_front[0], p_front[1], p_back[0], p_back[1]), fill="white")

    draw.polygon(front, outline="white")

    if not final:
        if vertices >= 4:
            opposite = vertices // 2
            draw.line(
                (front[0][0], front[0][1], front[opposite][0], front[opposite][1]),
                fill="white",
            )

        if vertices >= 5:
            draw.line(
                (front[1][0], front[1][1], front[3][0], front[3][1]),
                fill="white",
            )

        if vertices >= 6:
            draw.line(
                (front[2][0], front[2][1], front[5][0], front[5][1]),
                fill="white",
            )

        draw.line((front[0][0], front[0][1], front[1][0], front[1][1]), fill="white")
        draw.line((front[1][0], front[1][1], front[2][0], front[2][1]), fill="white")

    if value is not None:
        text = str(value)

        if final:
            text_scale = 3 if len(text) >= 2 else 4
            spacing = 1
            w, h = bitmap_text_size(text, scale=text_scale, spacing=spacing)

            pad_x = 5
            pad_y = 4
            x1 = cx - (w // 2) - pad_x
            y1 = cy - (h // 2) - pad_y
            x2 = cx + (w // 2) + pad_x
            y2 = cy + (h // 2) + pad_y

            draw.rectangle((x1, y1, x2, y2), fill="black", outline="white")
            draw_bitmap_text_centered_at(draw, text, cx, cy, scale=text_scale, spacing=spacing)
        else:
            text_scale = 2
            spacing = 1
            w, h = bitmap_text_size(text, scale=text_scale, spacing=spacing)

            x1 = cx - (w // 2) - 2
            y1 = cy - (h // 2) - 2
            x2 = cx + (w // 2) + 2
            y2 = cy + (h // 2) + 2

            draw.rectangle((x1, y1, x2, y2), fill="black")
            draw_bitmap_text_centered_at(draw, text, cx, cy, scale=text_scale, spacing=spacing)


# ---------------------------------------------------------------------
# Screens
# ---------------------------------------------------------------------

def show_idle_screen(device, last_roll=None):
    with canvas(device) as draw:
        draw_frame(draw)

        draw_bitmap_text_centered(draw, "DICE", 10, scale=2, spacing=1)
        draw_bitmap_text_centered(draw, "ROLLER", 28, scale=2, spacing=1)

        draw.line((16, 48, 111, 48), fill="white")

        draw_bitmap_text_centered(draw, "CHOOSE", 60, scale=2, spacing=1)
        draw_bitmap_text_centered(draw, "A DIE", 78, scale=2, spacing=1)

        draw.line((10, 98, 117, 98), fill="white")

        if last_roll is not None:
            sides, result = last_roll

            draw_bitmap_text(draw, 8, 104, "LAST", scale=1, spacing=1)
            draw_bitmap_text(draw, 8, 116, f"D{sides}", scale=1, spacing=1)

            num_text = str(result)
            num_scale = 4 if len(num_text) == 1 else 3
            num_spacing = 1
            w, h = bitmap_text_size(num_text, scale=num_scale, spacing=num_spacing)

            pad_x = 4
            pad_y = 3
            box_w = w + pad_x * 2
            box_h = h + pad_y * 2

            box_x1 = 128 - 8 - box_w
            box_y1 = 128 - 4 - box_h
            box_x2 = box_x1 + box_w
            box_y2 = box_y1 + box_h

            draw.rectangle((box_x1, box_y1, box_x2, box_y2), outline="white", fill="black")
            draw_bitmap_text_centered_at(
                draw,
                num_text,
                cx=(box_x1 + box_x2) // 2,
                cy=(box_y1 + box_y2) // 2,
                scale=num_scale,
                spacing=num_spacing,
            )
        else:
            draw_bitmap_text(draw, 8, 109, "LAST --", scale=1, spacing=1)


def show_invalid_screen(device):
    with canvas(device) as draw:
        draw_frame(draw)
        draw_bitmap_text_centered(draw, "INVALID", 22, scale=2, spacing=1)
        draw_bitmap_text_centered(draw, "CHOICE", 40, scale=2, spacing=1)
        draw.line((20, 62, 107, 62), fill="white")
        draw_bitmap_text_centered(draw, "USE D4 D6 D8", 76, scale=1, spacing=1)
        draw_bitmap_text_centered(draw, "D10 D12 D20", 92, scale=1, spacing=1)


def show_goodbye(device):
    with canvas(device) as draw:
        draw_frame(draw)
        draw_bitmap_text_centered(draw, "GOODBYE", 52, scale=2, spacing=2)


# ---------------------------------------------------------------------
# Animation
# ---------------------------------------------------------------------

def draw_roll_frame(
    device,
    die_sides,
    value,
    cx,
    cy,
    size,
    angle,
    trail,
    phase_text,
    dots_active=0,
    sparkles=None,
    final=False,
):
    sparkles = sparkles or []
    floor_y = 104

    with canvas(device) as draw:
        draw_frame(draw)
        draw_floor(draw, floor_y)

        draw_bitmap_text_centered(draw, phase_text, 10, scale=1, spacing=1)

        height_above_floor = max(0, floor_y - cy)
        draw_shadow(draw, cx, floor_y, height_above_floor, width_hint=size + 8)

        if trail:
            draw_motion_trail(draw, die_sides, trail)

        draw_wire_die(draw, die_sides, cx, cy, size, angle, value=value, final=final)

        for sx, sy, ss in sparkles:
            draw_sparkle(draw, sx, sy, size=ss)

        draw_progress_dots(draw, dots_active)


def animate_roll(device, die_sides):
    result = random.randint(1, die_sides)
    trail = []
    angle = 0.0

    entrance_frames = 26
    for frame in range(entrance_frames):
        t = frame / (entrance_frames - 1)
        e = ease_out_cubic(t)

        cx = int(18 + e * 46)
        arc = math.sin(t * math.pi) * 24
        wobble = abs(math.sin(t * math.pi * 2.6)) * (10 * (1 - t))
        cy = int(72 - arc + wobble)

        size = int(12 + e * 12)
        angle += 0.55 + (1 - t) * 0.35
        preview_value = random.randint(1, die_sides)

        trail.append((cx, cy, size, angle))
        if len(trail) > 4:
            trail.pop(0)

        draw_roll_frame(
            device=device,
            die_sides=die_sides,
            value=preview_value,
            cx=cx,
            cy=cy,
            size=size,
            angle=angle,
            trail=trail[:-1],
            phase_text=f"ROLLING D{die_sides}",
            dots_active=(frame * 2) // entrance_frames,
        )

        time.sleep(0.035)

    delays = (
        [0.030] * 10 +
        [0.040] * 8 +
        [0.055] * 6 +
        [0.075] * 4
    )

    for i, delay in enumerate(delays):
        t = i / (len(delays) - 1)

        jitter = max(1, int(5 * (1 - t)))
        cx = 64 + random.randint(-jitter, jitter)
        cy = 65 + random.randint(-jitter, jitter)

        size = 24 + random.randint(-1, 2)
        angle += 0.45 + (1 - t) * 0.30
        preview_value = random.randint(1, die_sides)

        trail.append((cx, cy, size, angle))
        if len(trail) > 4:
            trail.pop(0)

        sparkles = []
        if i in {5, 13, 21}:
            sparkles = [
                (36, 95, 3),
                (92, 95, 3),
            ]

        draw_roll_frame(
            device=device,
            die_sides=die_sides,
            value=preview_value,
            cx=cx,
            cy=cy,
            size=size,
            angle=angle,
            trail=trail[:-1],
            phase_text=f"ROLLING D{die_sides}",
            dots_active=2 + (i * 5) // len(delays),
            sparkles=sparkles,
        )

        time.sleep(delay)

    reveal_frames = 16
    for frame in range(reveal_frames):
        t = frame / (reveal_frames - 1)
        pulse = int(round(math.sin(t * math.pi) * 3))

        cx = 64
        cy = 62
        size = 26 + pulse
        angle += (1 - t) * 0.15

        sparkles = []
        if frame < 8:
            sparkles = [
                (32, 34, 3),
                (98, 40, 4),
                (24, 88, 3),
                (104, 84, 3),
            ]

        draw_roll_frame(
            device=device,
            die_sides=die_sides,
            value=result,
            cx=cx,
            cy=cy,
            size=size,
            angle=angle,
            trail=[],
            phase_text=f"RESULT D{die_sides}",
            dots_active=7,
            sparkles=sparkles,
            final=True,
        )

        time.sleep(0.06)

    return result


# ---------------------------------------------------------------------
# Input
# ---------------------------------------------------------------------

def parse_die_choice(text):
    text = text.strip().lower()

    if text.startswith("d"):
        text = text[1:]

    valid = {4, 6, 8, 10, 12, 20}

    try:
        sides = int(text)
    except ValueError:
        return None

    return sides if sides in valid else None


# ---------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------

def main():
    device = create_display()
    last_roll = None

    show_idle_screen(device, last_roll=last_roll)

    try:
        while True:
            print()
            choice = input("Choose die (d4, d6, d8, d10, d12, d20) or q to quit: ").strip()

            if choice.lower() in {"q", "quit", "exit"}:
                break

            die_sides = parse_die_choice(choice)
            if die_sides is None:
                print("Invalid choice.")
                show_invalid_screen(device)
                time.sleep(1.4)
                show_idle_screen(device, last_roll=last_roll)
                continue

            result = animate_roll(device, die_sides)
            last_roll = (die_sides, result)

            print(f"Rolled d{die_sides}: {result}")

            time.sleep(1.8)
            show_idle_screen(device, last_roll=last_roll)

    except KeyboardInterrupt:
        pass
    finally:
        show_goodbye(device)


if __name__ == "__main__":
    main()
