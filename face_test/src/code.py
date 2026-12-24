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


class StateMachine:
    def __init__(self, state_dir: str, initial_state: str, frame: displayio.Group) -> None:
        self.expressions: dict[str, str]= {}
        for filename in os.listdir(state_dir):
            name = filename.strip(".bmp")
            self.expressions[name] = f"{state_dir}/{filename}"
        self.parent: displayio.Group = frame
        self.image: displayio.OnDiskBitmap
        self.tilegrid: displayio.TileGrid
        self.state: str
        self.last_transition: float
        self.set_state(initial_state)

    def set_state(self, name: str) -> None:
        self.state = name
        self.image = displayio.OnDiskBitmap(self.expressions[name])
        self.tilegrid = displayio.TileGrid(self.image, pixel_shader=self.image.pixel_shader)
        if len(self.parent) == 0:
            self.parent.append(self.tilegrid)
        else:
            self.parent[0] = self.tilegrid
        self.last_transition = time.monotonic()


# Main
root_group = displayio.Group()
frame = displayio.Group()
root_group.append(frame)
display.root_group = root_group
state_machine = StateMachine("expressions", "neutral", frame)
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
    if state_machine.state == "neutral":
        if new_button_press:
            state_machine.set_state("surprise")
            print("neutral -> surprise")
        if button_held and time.monotonic() > button_held + 10:
            state_machine.set_state("angry")
            print("neutral -> angry")
    if state_machine.state == "wink":
        if time.monotonic() > state_machine.last_transition + 0.5:
            state_machine.set_state("neutral")
            print("wink -> neutral")
    if state_machine.state == "surprise":
        if new_button_release:
            state_machine.set_state("neutral")
            print("surprise -> neutral")
        elif time.monotonic() > state_machine.last_transition + 5:
            state_machine.set_state("wink")
            print("surprise -> wink")
    if state_machine.state == "angry":
        if not button_held and time.monotonic() > state_machine.last_transition + 5:
            state_machine.set_state("neutral")
            print("angry -> neutral")
