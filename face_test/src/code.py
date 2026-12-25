"""
2.4" TFT Wing on Feather RP2040 Test Code
Wiggle around an image of a face.
Tests loading bitmaps and manipulating them.
"""

import os
import time

import adafruit_ili9341
import adafruit_tsc2007
import board
import digitalio
import displayio
import fourwire
from simpleio import map_range

# Screen Details
SCREEN_WIDTH = 320
SCREEN_HEIGHT = 240

# Touchscreen Data Scaling Constants
TOUCHSCREEN_CALIBRATION = ((197, 3731), (328, 3814))

# Expression bitmap folder
BITMAP_DIR = "expressions"

# Physical Button
button = digitalio.DigitalInOut(board.BUTTON)
button.switch_to_input(pull=digitalio.Pull.UP)
button_held = False

# SPI Connection to Dispaly
spi = board.SPI()
while not spi.try_lock():
    pass
spi.configure(baudrate=24000000)
spi.unlock()

# Display Setup
displayio.release_displays()
display_bus = fourwire.FourWire(spi, command=board.D10, chip_select=board.D9)
display = adafruit_ili9341.ILI9341(
    display_bus, width=SCREEN_WIDTH, height=SCREEN_HEIGHT
)

# I2C Connection to Touchscreen
i2c = board.STEMMA_I2C()
touchscreen = adafruit_tsc2007.TSC2007(i2c, invert_x=True, swap_xy=True, irq=None)


def normalize_touch(x: int, y: int) -> tuple[int, int]:
    """Turn funky touchscreen coords into screen coordinates."""
    x_min, x_max = TOUCHSCREEN_CALIBRATION[0]
    y_min, y_max = TOUCHSCREEN_CALIBRATION[1]
    x = int(round(map_range(x, x_min, x_max, 0, display.width), 0)) - 5
    y = int(round(map_range(y, y_min, y_max, 0, display.height), 0)) - 5
    return (x, y)


def set_state(name: str) -> None:
    global active_state, active_image, tilegrid, last_transition
    active_state = name
    active_image = displayio.OnDiskBitmap(expressions[name])
    tilegrid = displayio.TileGrid(active_image, pixel_shader=active_image.pixel_shader)
    if len(root_group) == 0:
        root_group.append(tilegrid)
    else:
        root_group[0] = tilegrid
    last_transition = time.monotonic()


# Main
root_group = displayio.Group()
display.root_group = root_group
tilegrid: displayio.TileGrid
active_image: displayio.OnDiskBitmap

expressions: dict[str, str] = {}
for filename in os.listdir(BITMAP_DIR):
    name = filename.strip(".bmp")
    expressions[name] = f"{BITMAP_DIR}/{filename}"

active_state: str
last_transition: float
set_state("neutral")

button_held = False

while True:
    # Poll Inputs
    new_button_press = False
    new_button_release = False
    if button.value and button_held:
        button_held = False
        new_button_release = True
    elif not button.value and not button_held:
    # Remember, button.value is True when at rest, and False when pressed.
        button_held = time.monotonic()
        new_button_press = True

    # Update State
    if active_state == "neutral":
        if new_button_press:
            set_state("surprise")
            print("neutral -> surprise")
        if button_held and time.monotonic() > button_held + 10:
            set_state("angry")
            print("neutral -> angry")
    if active_state == "wink":
        if time.monotonic() > last_transition + 0.5:
            set_state("neutral")
            print("wink -> neutral")
    if active_state == "surprise":
        if new_button_release:
            set_state("neutral")
            print("surprise -> neutral")
        elif time.monotonic() > last_transition + 5:
            set_state("wink")
            print("surprise -> wink")
    if active_state == "angry":
        if not button_held and time.monotonic() > last_transition + 5:
            set_state("neutral")
            print("angry -> neutral")
