"""
2.4" TFT Wing on Feather RP2040 Test Code
Make it Flash Rectangles or something.
"""

import random
import time

import adafruit_ili9341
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

# Cell Details
CELL_SIZE = 20
ROWS = SCREEN_HEIGHT // CELL_SIZE
COLUMNS = SCREEN_WIDTH // CELL_SIZE
CELL_COUNT = ROWS * COLUMNS
ALIVE_COLOR = 0xFFFFFF
DEAD_COLOR = 0x000000

# Neighbor Index Adjustments
NEIGHBOR_OFFSETS = [
    -COLUMNS - 1,
    -COLUMNS,
    -COLUMNS + 1,
    -1,
    1,
    COLUMNS - 1,
    COLUMNS,
    COLUMNS + 1,
]

# Physical Button
button = digitalio.DigitalInOut(board.BUTTON)
button.switch_to_input(pull=digitalio.Pull.UP)

random.seed(time.time())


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


def make_cells() -> displayio.Group:
    """Create and return a grid of rectangular cells."""
    cells = displayio.Group()
    for row in range(ROWS):
        for column in range(COLUMNS):
            cells.append(
                Button(
                    x=column * CELL_SIZE,
                    y=row * CELL_SIZE,
                    width=CELL_SIZE,
                    height=CELL_SIZE,
                    fill_color=DEAD_COLOR,
                    label_color=0x0000FF,
                    # label = str((row * 5 + column)), label_font=terminalio.FONT,
                )
            )
    return cells


def get_neighbors(index: int) -> list[int]:
    """Return a list of cells adjascent to given index."""
    return (
        neighbor
        for neighbor in (index + offset for offset in NEIGHBOR_OFFSETS)
        if neighbor >= 0 and neighbor < CELL_COUNT
    )


def time_step(cells: displayio.Group) -> displayio.Group:
    """Apply the game of life rules to a cell."""
    alive_cells = []
    dead_cells = []
    for i in range(len(cells)):
        if cells[i].fill_color == ALIVE_COLOR:
            alive_cells.append(i)
        else:
            dead_cells.append(i)

    for cell in alive_cells:
        neighbors = get_neighbors(cell)
        alive_neighbors = [
            neighbor for neighbor in neighbors if neighbor in alive_cells
        ]
        if len(alive_neighbors) not in (2, 3):
            cells[cell].fill_color = DEAD_COLOR

    for cell in dead_cells:
        neighbors = get_neighbors(cell)
        alive_neighbors = [
            neighbor for neighbor in neighbors if neighbor in alive_cells
        ]
        if len(alive_neighbors) == 3:
            cells[cell].fill_color = ALIVE_COLOR

    return cells


def touch_cell():
    touch_spot = normalize_touch(touchscreen.touch["x"], touchscreen.touch["y"])
    for cell in cells:
        if cell.contains(touch_spot):
            if cell.fill_color == ALIVE_COLOR:
                cell.fill_color = DEAD_COLOR
            else:
                cell.fill_color = ALIVE_COLOR


# Main Body
display = make_display()
touchscreen = make_touchscreen()
cells = make_cells()

root_group = displayio.Group()
root_group.append(cells)
display.root_group = root_group

touch_state = False
propogate = False
button_pressed = False


while True:
    # Poll Inputs
    if not touchscreen.touched and touch_state:
        touch_state = False
    if button.value and button_pressed:
        button_pressed = False
    elif not button.value and not button_pressed:
        button_pressed = True
        propogate = not propogate

    # Accept Inputs
    if propogate == False:
        if touchscreen.touched and not touch_state:
            touch_cell()
            touch_state = True
    # OR Simulate
    else:
        cells = time_step(cells)
