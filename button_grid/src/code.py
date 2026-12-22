"""
2.4" TFT Wing on Feather RP2040 Test Code
Grid of 20 touch buttons.
"""

import random
import time

import adafruit_button
import adafruit_ili9341
import adafruit_tsc2007
import board
import displayio
import fourwire
import terminalio
from simpleio import map_range

# Screen Details
SCREEN_WIDTH = 320
SCREEN_HEIGHT = 240

# Touchscreen Data Scaling Constants
TOUCHSCREEN_CALIBRATION = ((197, 3731), (328, 3814))

# Colors
SEL_FILL = 0x4499CC
SEL_OUTLINE = 0xDDDD00

random.seed(time.time())


def make_display():
    """Set up the display support.
    Return the Display object.
    """
    spi = board.SPI()
    while not spi.try_lock():
        pass
    spi.configure(baudrate=24000000)
    spi.unlock()
    displayio.release_displays()
    display_bus = fourwire.FourWire(spi, command=board.D10, chip_select=board.D9)

    return adafruit_ili9341.ILI9341(
        display_bus, width=SCREEN_WIDTH, height=SCREEN_HEIGHT
    )


def make_touchscreen():
    """Get the touchscreen ready and return it."""
    i2c = board.STEMMA_I2C()
    return adafruit_tsc2007.TSC2007(i2c, invert_x=True, swap_xy=True, irq=None)


def normalize_touch(x: int, y: int) -> tuple[int, int]:
    """Turn funky touchscreen coords into screen coordinates."""
    x_min, x_max = TOUCHSCREEN_CALIBRATION[0]
    y_min, y_max = TOUCHSCREEN_CALIBRATION[1]
    x = int(round(map_range(x, x_min, x_max, 0, display.width), 0)) - 5
    y = int(round(map_range(y, y_min, y_max, 0, display.height), 0)) - 5
    return (x, y)


def make_tilegrid():
    """Construct and return the tilegrid."""

    color_bitmap = displayio.Bitmap(160, 80, 2)
    for i in range(160):
        for j in range(80):
            color = bool(i >= 80)
            color_bitmap[i, j] = color
    color_palette = displayio.Palette(2)
    color_palette[0] = 0xAA6666  # Blue
    color_palette[1] = 0xBBBBBB  # White

    grid = displayio.TileGrid(
        color_bitmap,
        pixel_shader=color_palette,
        width=4,
        height=3,
        tile_height=80,
        tile_width=80,
        x=0,
        y=0,
        default_tile=0,
    )
    return grid


def make_buttons():
    """Create and return a grid of 20 buttons."""
    buttons_group = displayio.Group()
    for column in range(5):
        for row in range(4):
            buttons_group.append(
                adafruit_button.Button(
                    x=(2 + column * 64),
                    y=(2 + row * 59),
                    width=60,
                    height=56,
                    fill_color=0xFFFFFF,
                    outline_color=0xFFFFFF,
                    selected_fill=SEL_FILL,
                    selected_outline=SEL_OUTLINE,
                    label=str(1 + (row * 5 + column)),
                    label_font=terminalio.FONT,
                )
            )
    return buttons_group


# Main Body
display = make_display()
touchscreen = make_touchscreen()
# tilegrid = make_tilegrid()
buttons = make_buttons()

root_group = displayio.Group()
root_group.append(buttons)
display.root_group = root_group
touch_state = False


while True:
    if touchscreen.touched and not touch_state:
        touch_spot = normalize_touch(touchscreen.touch["x"], touchscreen.touch["y"])
        print(touch_spot)
        for i in range(20):
            a_button = buttons[i]
            if a_button.contains(touch_spot):
                print(a_button.label)
                a_button.selected = not a_button.selected
        touch_state = True
    if not touchscreen.touched and touch_state:
        touch_state = False
