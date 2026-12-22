"""
2.4" TFT Wing on Feather RP2040 Test Code
Game of Life automata with touch screen input.
"""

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

# Cell Details
CELL_SIZE = 20
ROWS = SCREEN_HEIGHT // CELL_SIZE
COLUMNS = SCREEN_WIDTH // CELL_SIZE
CELL_COUNT = ROWS * COLUMNS
ALIVE_COLOR = 0xFFFFFF
DEAD_COLOR = 0x000000

GRID_WRAP = False
HOLD_TIME = 1 / 2  # in seconds, 60 FPS

# Neighbor Index Adjustments
NEIGHBOR_OFFSETS = [
    -COLUMNS - 1,
    -COLUMNS,
    -COLUMNS + 1,
    -1,
    None,
    1,
    COLUMNS - 1,
    COLUMNS,
    COLUMNS + 1,
]

# Physical Button
button = digitalio.DigitalInOut(board.BUTTON)
button.switch_to_input(pull=digitalio.Pull.UP)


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


def make_tileGrid_cells() -> displayio.TileGrid:
    """Create and return a TileGrid of square cells."""
    color_bitmap = displayio.Bitmap(CELL_SIZE, CELL_SIZE * 2, 2)
    for i in range(CELL_SIZE):
        for j in range(CELL_SIZE * 2):
            color_bitmap[i, j] = bool(j >= CELL_SIZE)
    black_or_white = displayio.Palette(2)
    black_or_white[0] = 0x000000  # Black
    black_or_white[1] = 0xFFFFFF  # White

    cells = displayio.TileGrid(
        color_bitmap,
        pixel_shader=black_or_white,
        width=COLUMNS,
        height=ROWS,
        tile_height=CELL_SIZE,
        tile_width=CELL_SIZE,
        x=0,
        y=0,
        default_tile=0,
    )
    return cells


def get_neighbors(index: int) -> list[int]:
    """Return a list of cells adjascent to given index."""
    # Remove out-of-bounds neighbors if GRID_WRAP is false.
    if GRID_WRAP == False:
        neighbors = set(
            index + offset for offset in (NEIGHBOR_OFFSETS[0:4] + NEIGHBOR_OFFSETS[5:])
        )
        invalid_neighbors = [
            [index + offset for offset in NEIGHBOR_OFFSETS[0:3] if index < COLUMNS],
            [
                index + offset
                for offset in NEIGHBOR_OFFSETS[-3:]
                if index >= (CELL_COUNT - COLUMNS)
            ],
            [
                index + offset
                for offset in NEIGHBOR_OFFSETS[0::3]
                if (index % COLUMNS) == 0
            ],
            [
                index + offset
                for offset in NEIGHBOR_OFFSETS[2::3]
                if (index % COLUMNS) == COLUMNS - 1
            ],
        ]
        # print(f"{index}'s invalid_neighbors: {invalid_neighbors}")
        valid_neighbors = neighbors.difference(
            non_neighbor for sublist in invalid_neighbors for non_neighbor in sublist
        )
        # print(f"{index}'s valid_neighbors: {valid_neighbors}")

    # Adjust offsets to compensate for GRID_WRAP
    else:
        neighbors = [
            [(index + offset) for offset in NEIGHBOR_OFFSETS[0:3]],
            [(index + offset) for offset in NEIGHBOR_OFFSETS[-3:]],
            [
                index + offset + COLUMNS if index % COLUMNS == 0 else index + offset
                for offset in NEIGHBOR_OFFSETS[0::3]
            ],
            [
                index + offset - COLUMNS
                if index % COLUMNS == COLUMNS - 1
                else index + offset
                for offset in NEIGHBOR_OFFSETS[2::3]
            ],
        ]
        # print("")
        # print(f"Index {index} neighbors are {neighbors}")
        valid_neighbors = list(
            set(neighbor % CELL_COUNT for sublist in neighbors for neighbor in sublist)
        )

    # print(f"Neighbors for {index} are: {sorted([neighbor for neighbor in valid_neighbors if neighbor >= 0 and neighbor < CELL_COUNT])}")
    return [
        neighbor
        for neighbor in valid_neighbors
        if neighbor >= 0 and neighbor < CELL_COUNT
    ]


def time_step():
    """Apply the game of life rules to the cell grid"""
    start_time = time.monotonic()
    # Determine which cells to update.
    alive_cells = []
    update_needed = set()
    for cell in range(CELL_COUNT):
        if cells[cell]:  # If this cell is alive
            alive_cells.append(cell)
            update_needed = update_needed.union(get_neighbors(cell))
    update_needed = update_needed.union(alive_cells)
    # print(f"num alive_cells: {len(alive_cells)}")
    print(
        f"num cells to update: {len(update_needed)} ({round(len(update_needed) / CELL_COUNT * 100, 2)}%)"
    )

    # Apply rules to update cells.
    for cell in update_needed:
        alive_neighbors = sum(
            1 for neighbor in get_neighbors(cell) if neighbor in alive_cells
        )
        if cell in alive_cells and alive_neighbors not in (2, 3):
            cells[cell] = 0
        elif cell not in alive_cells and alive_neighbors == 3:
            cells[cell] = 1
    print(f"Update took {time.monotonic() - start_time} seconds")


def touch_cell():
    touch_spot = normalize_touch(touchscreen.touch["x"], touchscreen.touch["y"])
    cell_tuple = (touch_spot[0] // CELL_SIZE, touch_spot[1] // CELL_SIZE)
    cells[cell_tuple] = not cells[cell_tuple]


# Main Body
display = make_display()
touchscreen = make_touchscreen()
cells = make_tileGrid_cells()

root_group = displayio.Group()
root_group.append(cells)
display.root_group = root_group
display.auto_refresh = False
display.refresh()

touch_state = False
propogate = False
button_pressed = False

next_update = time.monotonic()


while True:
    # Poll Inputs
    if button.value and button_pressed:
        button_pressed = False
    elif not button.value and not button_pressed:
        button_pressed = True
        propogate = not propogate
    # Remember, button.value is True when at rest, and False when pressed.

    # Edit Cells Manually
    if propogate == False:
        if not touchscreen.touched and touch_state:
            touch_state = False
        elif touchscreen.touched and not touch_state:
            touch_cell()
            display.refresh()
            touch_state = True
    # OR Simulate
    else:
        if time.monotonic() > next_update:
            next_update = time.monotonic() + HOLD_TIME
            time_step()
            display.refresh()

print("Switching to REPL")
