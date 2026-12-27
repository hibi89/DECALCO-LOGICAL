"""DL-001. Count the starting cell as visit one."""
def visits(width, height):
    if any(type(n) is not int or n < 2 for n in (width, height)):
        raise ValueError("width and height must be integers >= 2")
    return width * height + 2 * height - 1


def trace(width, height):
    """Yield coordinates through expected coverage on an empty torus."""
    limit = visits(width, height)
    cells = bytearray(width * height)
    x = y = heading = 0
    for _ in range(limit):
        yield x, y
        i = y * width + x
        heading = (heading + (0, 1, -1, 0)[cells[i]]) % 4
        cells[i] = (cells[i] + 1) % 4
        x = (x + (0, 1, 0, -1)[heading]) % width
        y = (y + (-1, 0, 1, 0)[heading]) % height
