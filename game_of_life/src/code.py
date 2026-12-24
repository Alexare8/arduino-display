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
ALIVE_COLOR = 0x40C080
DEAD_COLOR = 0x202830

GRID_WRAP = False  # Wrap logic is broken
HOLD_TIME = 1 / 30  # in seconds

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
    spi.configure(baudrate=62_500_000)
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
    color_palette = displayio.Palette(2)
    color_palette[0] = DEAD_COLOR
    color_palette[1] = ALIVE_COLOR

    cells = displayio.TileGrid(
        color_bitmap,
        pixel_shader=color_palette,
        width=COLUMNS,
        height=ROWS,
        tile_height=CELL_SIZE,
        tile_width=CELL_SIZE,
        x=0,
        y=0,
        default_tile=0,
    )
    return cells


def get_neighbors(num_cells: int) -> dict[int, list[int]]:
    """Construct a dict pairing each index with it's list of neighbors"""
    neighbor_dict = {}
    for index in range(num_cells):
        neighbors: set[int] = set()
        # Remove out-of-bounds neighbors if GRID_WRAP is false.
        if GRID_WRAP == False:
            neighbors = {
                index + offset
                for offset in (NEIGHBOR_OFFSETS[0:4] + NEIGHBOR_OFFSETS[5:])
            }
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
            valid_neighbors = neighbors.difference(
                non_neighbor
                for sublist in invalid_neighbors
                for non_neighbor in sublist
            )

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
            valid_neighbors = list(
                {neighbor % CELL_COUNT for sublist in neighbors for neighbor in sublist}
            )

        neighbor_dict[index] = [
            neighbor
            for neighbor in valid_neighbors
            if neighbor >= 0 and neighbor < CELL_COUNT
        ]
    return neighbor_dict


def time_step(grid_state: list[bool]) -> list[bool]:
    """Apply the game of life rules to the cell grid"""
    new_state: list[bool] = []
    for cell in range(CELL_COUNT):
        alive_neighbors = sum(1 for neighbor in neighbors[cell] if grid_state[neighbor])
        new_state.append(
            alive_neighbors == 3 or grid_state[cell] and alive_neighbors == 2
        )
    return new_state


def touch_cell():
    touch: dict[str, int] = touchscreen.touch
    # Discard touches with too little pressure
    if touch["pressure"] < 100:
        return
    touch_spot = normalize_touch(touch["x"], touch["y"])
    cell_tuple = (touch_spot[0] // CELL_SIZE, touch_spot[1] // CELL_SIZE)
    cells[cell_tuple] = not cells[cell_tuple]
    index = cell_tuple[1] * COLUMNS + cell_tuple[0]
    grid_state[index] = not grid_state[index]


# Main Body
display = make_display()
touchscreen = make_touchscreen()
cells = make_tileGrid_cells()
neighbors = get_neighbors(CELL_COUNT)

root_group = displayio.Group()
root_group.append(cells)
display.root_group = root_group
display.auto_refresh = False
_ = display.refresh()

touch_state = False
propogate = False
button_pressed = False
grid_state = [False] * CELL_COUNT

next_update = time.monotonic()
update_max = 0
refresh_max = 0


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
            _ = display.refresh()
            touch_state = True
    # OR Simulate
    else:
        if time.monotonic() > next_update:
            next_update = time.monotonic() + HOLD_TIME
            update_start_time = time.monotonic()
            new_state = time_step(grid_state)
            for cell in range(CELL_COUNT):
                if new_state[cell] != grid_state[cell]:
                    cells[cell] = new_state[cell]
            grid_state = new_state
            update_duration = time.monotonic() - update_start_time
            if update_duration > update_max:
                update_max = update_duration
                print(f"Longest Update: {update_max}")
            refresh_start_time = time.monotonic()
            _ = display.refresh(minimum_frames_per_second=0)
            refresh_duration = time.monotonic() - refresh_start_time
            if refresh_duration > refresh_max:
                refresh_max = refresh_duration
                print(f"Longest Refresh: {refresh_max}")
