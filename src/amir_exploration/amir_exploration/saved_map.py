"""Read AMIR's trinary map format and check it before launching Gazebo."""

from math import ceil, isfinite

from .frontiers import Grid


def read_pgm(path, origin, resolution):
    """Read the 8-bit binary PGM produced by map_saver_cli in trinary mode."""
    with path.open('rb') as stream:
        if stream.readline().strip() != b'P5':
            raise ValueError('Expected a binary P5 occupancy image')
        line = stream.readline()
        while line.startswith(b'#'):
            line = stream.readline()
        width, height = map(int, line.split())
        if width <= 0 or height <= 0 or stream.readline().strip() != b'255':
            raise ValueError('Expected positive dimensions and 8-bit pixels')
        pixels = stream.read()
    if len(pixels) != width * height:
        raise ValueError('Occupancy image size does not match header')
    values = {0: 100, 205: -1, 254: 0}
    if not set(pixels).issubset(values):
        raise ValueError('Expected Nav2 trinary pixel values 0, 205 and 254')
    # A PGM starts at top left. OccupancyGrid starts at bottom left.
    cells = [values[p] for y in reversed(range(height))
             for p in pixels[y * width:(y + 1) * width]]
    return Grid(width, height, resolution, *origin, cells)


def read_map(path):
    import yaml

    try:
        meta = yaml.safe_load(path.read_text(encoding='utf-8'))
        if not isinstance(meta, dict) or meta['mode'] != 'trinary' or meta['negate'] != 0:
            raise ValueError('Expected a Nav2 trinary map with negate: 0')
        origin = meta['origin']
        if (not isinstance(origin, list) or len(origin) != 3 or meta['resolution'] <= 0
                or not all(isfinite(v) for v in [*origin, meta['resolution']])):
            raise ValueError('Expected a finite map origin and positive resolution')
        if not 1/255 < meta['free_thresh'] < 50/255 < meta['occupied_thresh'] < 1:
            raise ValueError('Map thresholds must preserve the free, unknown and occupied pixels')
        return read_pgm(path.parent / meta['image'], origin, meta['resolution'])
    except (OSError, yaml.YAMLError, KeyError, TypeError, ValueError) as exc:
        raise ValueError(f'Cannot load map {path}: {exc}') from exc


def localization_map(path):
    grid = read_map(path)
    if abs(grid.yaw) > 1e-6:
        raise ValueError('AMCL requires a map aligned with the map axes (origin yaw zero)')
    if 0 not in grid.cells or 100 not in grid.cells:
        raise ValueError('Localization needs both free space and occupied landmarks')
    return grid


# Map-frame (x, y, yaw) in meters and radians for the supplied course.
DESTINATIONS = {
    'east': (3.0, -1.2, 0.0),
    'west': (-3.8, 1.7, 0.0),
    'home': (0.0, 0.0, 0.0),
}


def goal_is_clear(grid, goal):
    """Reject a preset if the map lacks known space for the simulated base."""
    x, y = grid.cell(*goal[:2])
    pad = ceil(0.30 / grid.resolution)
    if not (pad <= x < grid.width - pad and pad <= y < grid.height - pad):
        return False
    return all(grid.cells[j * grid.width + i] == 0
               for j in range(y - pad, y + pad + 1)
               for i in range(x - pad, x + pad + 1))
