"""
Minimal SH1107 OLED skeleton using a custom 5x7 bitmap font.
"""

from luma.core.interface.serial import spi
from luma.oled.device import sh1107
from luma.core.render import canvas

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

    return sh1107(
        serial,
        width=128,
        height=128,
    )


# ---------------------------------------------------------------------
# Custom 5x7 bitmap font
# ---------------------------------------------------------------------
# Each character is 5 columns wide x 7 rows tall.
# "1" = pixel on, "0" = pixel off.
#
# Add more characters here as needed.
# Everything is drawn in uppercase.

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


# ---------------------------------------------------------------------
# Bitmap font helpers
# ---------------------------------------------------------------------

def bitmap_text_size(text, scale=1, spacing=1):
    """
    Return width, height in pixels for the given bitmap text.
    """
    text = text.upper()
    char_w = 5 * scale
    char_h = 7 * scale

    if not text:
        return 0, char_h

    width = len(text) * char_w + (len(text) - 1) * spacing
    return width, char_h


def draw_bitmap_char(draw, x, y, ch, scale=1):
    """
    Draw one bitmap character at top-left (x, y).
    """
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
    """
    Draw bitmap text from top-left (x, y).
    """
    text = text.upper()
    char_w = 5 * scale

    for i, ch in enumerate(text):
        cx = x + i * (char_w + spacing)
        draw_bitmap_char(draw, cx, y, ch, scale=scale)


def draw_bitmap_text_centered(draw, text, y, scale=1, spacing=1, screen_width=128):
    """
    Centre bitmap text horizontally on the screen.
    """
    w, _ = bitmap_text_size(text, scale=scale, spacing=spacing)
    x = (screen_width - w) // 2
    draw_bitmap_text(draw, x, y, text, scale=scale, spacing=spacing)


def draw_bitmap_text_centered_at(draw, text, cx, cy, scale=1, spacing=1):
    """
    Centre bitmap text around a specific point.
    """
    w, h = bitmap_text_size(text, scale=scale, spacing=spacing)
    x = cx - (w // 2)
    y = cy - (h // 2)
    draw_bitmap_text(draw, x, y, text, scale=scale, spacing=spacing)


# ---------------------------------------------------------------------
# Demo drawing
# ---------------------------------------------------------------------

def draw_frame(draw):
    draw.rectangle((0, 0, 127, 127), outline="white", fill="black")
    draw.rectangle((3, 3, 124, 124), outline="white", fill="black")


def draw_demo_screen(draw):
    draw_frame(draw)

    # Large title
    draw_bitmap_text_centered(draw, "HELLO", 12, scale=2, spacing=1)

    # Divider
    draw.line((16, 34, 111, 34), fill="white")

    # Normal text
    draw_bitmap_text_centered(draw, "CUSTOM BITMAP FONT", 48, scale=1, spacing=1)
    draw_bitmap_text_centered(draw, "1234567890", 64, scale=1, spacing=1)

    # Bottom labels
    draw_bitmap_text(draw, 8, 104, "LEFT", scale=1, spacing=1)
    draw_bitmap_text_centered(draw, "CENTRE", 104, scale=1, spacing=1)
    draw_bitmap_text(draw, 93, 104, "RIGHT", scale=1, spacing=1)


# ---------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------

def main():
    device = create_display()

    while True:
        with canvas(device) as draw:
            draw_demo_screen(draw)

        time.sleep(1)


if __name__ == "__main__":
    main()
