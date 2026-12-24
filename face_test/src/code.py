"""
2.4" TFT Wing on Feather RP2040 Test Code
Wiggle around an image of a face.
Tests loading bitmaps and manipulating them.
"""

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


class State:
    def __init__(self, name: str, file: str):
        self.name: str = name
        self.bmp: displayio.OnDiskBitmap = displayio.OnDiskBitmap(file)

# Main
root_group = displayio.Group()
display.root_group = root_group
states = [
    State("neutral", "neutral.bmp"),
    State("up", "up.bmp"),
    State("left", "left.bmp"),
    State("down", "down.bmp"),
    State("right", "right.bmp"),
    State("surprise", "surprise.bmp"),
    State("wink", "wink.bmp"),
]
active_state = 0
frame = displayio.TileGrid(states[active_state].bmp, pixel_shader=states[active_state].bmp.pixel_shader)
root_group.append(frame)

while True:
    # Poll Inputs
    if button.value and button_held:
        button_held = False
    elif not button.value and not button_held:
        button_held = True
        active_state = (active_state + 1) % len(states)
        frame.bitmap = states[active_state].bmp
        frame.pixel_shader = states[active_state].bmp.pixel_shader
    # Remember, button.value is True when at rest, and False when pressed.
