"""
2.4" TFT Wing on Feather RP2040 Test Code
Wiggle around an image of a face.
Tests loading bitmaps and manipulating them.
"""

import math
import time

import adafruit_ili9341
import adafruit_imageload
import adafruit_tsc2007
import board
import digitalio
import displayio
import fourwire
from adafruit_button import Button
from simpleio import map_range

# Screen Details
SCREEN_WIDTH = 320
SCREEN_HEIGHT = 240

# Touchscreen Data Scaling Constants
TOUCHSCREEN_CALIBRATION = ((197, 3731), (328, 3814))

# Physical Button
button = digitalio.DigitalInOut(board.BUTTON)
button.switch_to_input(pull=digitalio.Pull.UP)
button_pressed = False


def make_display() -> adafruit_ili9341.ILI9341:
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


def make_touchscreen() -> adafruit_tsc2007.TSC2007:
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


def load_image(fileName: str) -> displayio.TileGrid:
    """Load an image file and return in a TileGrid"""
    bmp, palette = adafruit_imageload.load(
        fileName, bitmap=displayio.Bitmap, palette=displayio.Palette
    )
    return displayio.TileGrid(bmp, pixel_shader=palette)


# Main Body
display = make_display()
touchscreen = make_touchscreen()
root_group = displayio.Group()
display.root_group = root_group

face = load_image("face.bmp")
root_group.append(face)

IMAGE_WIDTH = 64
IMAGE_HEIGHT = 48

radius = 64
x_degrees = 0
y_degrees = 0

while True:
    x_degrees = (x_degrees + 1) % 360
    x_radians = math.radians(x_degrees)

    y_degrees = (y_degrees + 3) % 360
    y_radians = math.radians(y_degrees)

    x_offset = math.floor(radius * math.sin(x_radians)) * 2
    y_offset = math.floor(radius * math.cos(y_radians))

    face.x = 124 + x_offset
    face.y = 96 + y_offset
    time.sleep(0.01)
