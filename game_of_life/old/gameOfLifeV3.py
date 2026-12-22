"""
2.4" TFT Wing on Feather RP2040 Test Code
Make it Flash Rectangles or something.
"""

import board
import fourwire
import digitalio
import displayio
import terminalio
import adafruit_ili9341
import adafruit_tsc2007
from adafruit_displayio_layout.layouts.grid_layout import GridLayout
from adafruit_button.button import Button
from simpleio import map_range


# Screen Details
SCREEN_WIDTH = 320
SCREEN_HEIGHT = 240

# Touchscreen Data Scaling Constants
TOUCHSCREEN_CALIBRATION = ((197, 3731), (328, 3814))

# Cell Details
CELL_SIZE = 40
ROWS = SCREEN_HEIGHT // CELL_SIZE
COLUMNS = SCREEN_WIDTH // CELL_SIZE
CELL_COUNT = ROWS * COLUMNS
ALIVE_COLOR = 0xFFFFFF
DEAD_COLOR = 0x000000

GRID_WRAP = True

# Neighbor Index Adjustments
NEIGHBOR_OFFSETS = [-COLUMNS - 1, -COLUMNS, -COLUMNS + 1, -1, None, 1, COLUMNS - 1, COLUMNS, COLUMNS + 1]
NEIGHBOR_OFFSETS_2 = [(-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]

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

    return adafruit_ili9341.ILI9341(display_bus, width=SCREEN_WIDTH, height=SCREEN_HEIGHT)


def make_touchscreen() -> adafruit_tsc2007.TSC2007:
    """Get the touchscreen ready and return it."""
    i2c = board.STEMMA_I2C()
    return adafruit_tsc2007.TSC2007(i2c, invert_x = True, swap_xy = True, irq = None)


def normalize_touch(x: int, y: int) -> tuple[int, int]: 
    """Turn funky touchscreen coords into screen coordinates."""
    x_min, x_max = TOUCHSCREEN_CALIBRATION[0]
    y_min, y_max = TOUCHSCREEN_CALIBRATION[1]
    x = int(round(map_range(x, x_min, x_max, 0, display.width), 0)) - 5
    y = int(round(map_range(y, y_min, y_max, 0, display.height), 0)) - 5
    return (x, y)


def make_cells() -> GridLayout:
    """Create and return a grid of rectangular cells."""
    cells = GridLayout(
        x = 0,
        y = 0,
        width = SCREEN_WIDTH,
        height = SCREEN_HEIGHT,
        grid_size = (COLUMNS, ROWS),
        cell_padding = 0,
        divider_lines = True,
        divider_line_color = 0xFFFFFF,
    )
    for row in range(ROWS):
        for column in range(COLUMNS):
            new_button = Button(
                x = 0,
                y = 0,
                width = CELL_SIZE,
                height = CELL_SIZE,
                fill_color = DEAD_COLOR,
                label = ' ',
                label_font = terminalio.FONT,
            )
            cells.add_content(
                cell_content = new_button,
                grid_position = (column, row),
                cell_size = (1, 1),
            )
    return cells


def get_neighbors(index: int) -> list[int]:
    """Return a list of cells adjascent to given index."""
    # GRID_WRAP = False. Remove out-of-bounds neighbors.
    if GRID_WRAP == False:
        neighbors = set(index + offset for offset in (NEIGHBOR_OFFSETS[0:4] + NEIGHBOR_OFFSETS[5:]))
        invalid_neighbors = [
            [index + offset for offset in NEIGHBOR_OFFSETS[0:3] if index < COLUMNS],
            [index + offset for offset in NEIGHBOR_OFFSETS[-3:] if index >= (CELL_COUNT - COLUMNS)],
            [index + offset for offset in NEIGHBOR_OFFSETS[0::3] if (index % COLUMNS) == 0],
            [index + offset for offset in NEIGHBOR_OFFSETS[2::3] if (index % COLUMNS) == COLUMNS - 1]
        ]
        # print(f"{index}'s invalid_neighbors: {invalid_neighbors}")
        valid_neighbors = neighbors.difference(non_neighbor for sublist in invalid_neighbors for non_neighbor in sublist)
        # print(f"{index}'s valid_neighbors: {valid_neighbors}")
        
    # GRID_WRAP = True. Adjust offsets when wrapping.
    else:
        neighbors = [
            [(index + offset) for offset in NEIGHBOR_OFFSETS[0:3]],
            [(index + offset) for offset in NEIGHBOR_OFFSETS[-3:]],
            [index + offset + COLUMNS if index % COLUMNS == 0 else index + offset for offset in NEIGHBOR_OFFSETS[0::3]],
            [index + offset - COLUMNS if index % COLUMNS == COLUMNS - 1 else index + offset for offset in NEIGHBOR_OFFSETS[2::3]]
            ]
        # print("")
        # print(f"Index {index} neighbors are {neighbors}")
        valid_neighbors = list(set(neighbor % CELL_COUNT for sublist in neighbors for neighbor in sublist))

    # print(f"Neighbors for {index} are: {sorted([neighbor for neighbor in valid_neighbors if neighbor >= 0 and neighbor < CELL_COUNT])}")
    return [neighbor for neighbor in valid_neighbors if neighbor >= 0 and neighbor < CELL_COUNT]
    

def new_get_neighbors(cell: int) -> list[int]:
    """Return a list of cells adjascent to given cell."""
    neighbors = [((cell[0] + x_offset) % COLUMNS, (cell[1] + y_offset) % ROWS) for x_offset, y_offset in NEIGHBOR_OFFSETS_2]
    print(f"Neighbors for ({cell[0]}, {cell[1]}) are: {sorted(neighbors)}")
    return neighbors


def new_time_step(cells: GridLayout) -> GridLayout:
    """Apply the game of life rules to the cell grid."""
    # Determine which cells to update.
    alive_cells = []
    update_needed = set()
    for cell in cells:
        if type(cell) == Button:
            if cell.fill_color == ALIVE_COLOR:
                alive_cells.append((cell.x, cell.y))
                print(f"A. Getting neighbors for ({cell.x}, {cell.y})")
                update_needed = update_needed.union(new_get_neighbors((cell.x, cell.y)))
    update_needed = update_needed.union(alive_cells)

    # Apply rules to update cells.
    for cell in sorted(update_needed):
        print(f"B. Getting neighbors for ({cell[0]}, {cell[1]})")
        alive_neighbors = sum(1 for neighbor in new_get_neighbors(cells.get_cell(cell)) if neighbor in alive_cells)
        if cell in alive_cells and alive_neighbors not in (2, 3):
            cells.get_cell(cell).fill_color = DEAD_COLOR
        elif cell not in alive_cells and alive_neighbors == 3:
            cells.get_cell(cell).fill_color = ALIVE_COLOR

    return cells


def time_step(cells: displayio.Group) -> displayio.Group:
    """Apply the game of life rules to a cell."""
    # Determine which cells to update.
    alive_cells = []
    update_needed = set()
    for i in range(CELL_COUNT):
        if cells[i].fill_color == ALIVE_COLOR:
            alive_cells.append(i)
            update_needed = update_needed.union(get_neighbors(i))
    update_needed = update_needed.union(alive_cells)
    # print(f"num alive_cells: {len(alive_cells)}")
    # print(f"num cells to update: {len(update_needed)} ({round(len(update_needed) / CELL_COUNT * 100, 2)}%)")

    # Apply rules to update cells.
    for cell in sorted(update_needed):
        alive_neighbors = sum(1 for neighbor in get_neighbors(cell) if neighbor in alive_cells)
        if cell in alive_cells and alive_neighbors not in (2, 3):
            cells[cell].fill_color = DEAD_COLOR
        elif cell not in alive_cells and alive_neighbors == 3:
            cells[cell].fill_color = ALIVE_COLOR

    return cells


def touch_cell() -> None:
    touch_spot = normalize_touch(touchscreen.touch["x"], touchscreen.touch["y"])
    cell = cells.get_cell(cells.which_cell_contains(touch_spot))
    cell.fill_color = DEAD_COLOR if cell.fill_color == ALIVE_COLOR else ALIVE_COLOR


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
            touch_state = True
    # OR Simulate
    else:
        cells = new_time_step(cells)
        # break

print("Switching to REPL")