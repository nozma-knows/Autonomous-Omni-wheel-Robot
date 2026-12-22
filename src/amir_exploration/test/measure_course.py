"""Score an AMIR Gazebo Nav2 trinary map against the course collision shapes.

This is an offline evaluator. No world geometry is passed to SLAM or Nav2.
"""

import argparse
from collections import Counter, deque
import json
import math
from pathlib import Path
from xml.etree import ElementTree

from amir_exploration.frontiers import Grid


COURSE = Path(__file__).resolve().parents[2] / 'amir_simulation/worlds/obstacle_course.sdf'


def obstacles(grid):
    world = ElementTree.parse(COURSE)
    solid = set()
    for link in world.findall(".//model[@name='course']/link"):
        if link.get('name') == 'floor':
            continue
        x, y, _, _, _, yaw = map(float, link.findtext('pose').split())
        if yaw:
            raise ValueError('The test expects axis-aligned obstacles')
        geometry = link.find('collision/geometry')
        box = geometry.findtext('box/size')
        if box:
            width, height, _ = map(float, box.split())
        else:
            radius = float(geometry.findtext('cylinder/radius'))
            width = height = 2 * radius
        left, bottom = grid.cell(x - width/2, y - height/2)
        right, top = grid.cell(x + width/2, y + height/2)
        for row in range(bottom, top + 1):
            for col in range(left, right + 1):
                px, py = grid.world(col, row)
                if box:
                    inside = abs(px-x) <= width/2 and abs(py-y) <= height/2
                else:
                    inside = math.hypot(px-x, py-y) <= radius
                if inside:
                    solid.add(row * grid.width + col)
    return solid


def reference_course():
    # The wall interiors bound a 10 m square. Include the walls for ray casting.
    grid = Grid(206, 206, 0.05, -5.15, -5.15, 0, [-1] * 206**2)
    solid = obstacles(grid)
    floor = {y * grid.width + x for y in range(3, 203) for x in range(3, 203)} - solid
    return grid, solid, floor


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

    meta = yaml.safe_load(path.read_text())
    if meta['mode'] != 'trinary' or meta['negate'] != 0 or meta['resolution'] <= 0:
        raise ValueError('Use an unmodified Nav2 trinary PGM/YAML export')
    if not 1/255 < meta['free_thresh'] < 50/255 < meta['occupied_thresh'] < 1:
        raise ValueError('Map thresholds must preserve the free, unknown and occupied pixels')
    return read_pgm(path.parent / meta['image'], meta['origin'], meta['resolution'])


def connected_free(grid):
    """Four-connected free cells from spawn, without footprint inflation."""
    x, y = grid.cell(0, 0)
    w, h = grid.width, grid.height
    if not (0 <= x < w and 0 <= y < h and grid.cells[y*w+x] == 0):
        return set()
    visited = {y*w+x}
    queue = deque(visited)
    while queue:
        i = queue.popleft()
        x, y = i % w, i // w
        for col, row in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
            j = row*w + col
            if (0 <= col < w and 0 <= row < h and j not in visited
                    and grid.cells[j] == 0):
                visited.add(j)
                queue.append(j)
    return visited


def boundary_match(grid, reference, solid, floor):
    """Fraction of reference obstacle faces with a measured hit within 10 cm."""
    w = reference.width
    boundary = {j for i in floor for j in (i-1, i+1, i-w, i+w) if j in solid}
    radius = math.ceil(0.10 / grid.resolution)
    hits = 0
    for i in boundary:
        x, y = reference.world(i % w, i // w)
        col, row = grid.cell(x, y)
        hits += any(
            grid.cells[b * grid.width + a] > 0
            and math.dist((x, y), grid.world(a, b)) <= 0.10 + 1e-9
            for b in range(max(0, row-radius), min(grid.height, row+radius+1))
            for a in range(max(0, col-radius), min(grid.width, col+radius+1))
        )
    return 100 * hits / len(boundary)


def score(grid):
    reference, solid, floor = reference_course()
    connected = connected_free(grid)
    counts = Counter()
    regions = {'west': Counter(), 'center': Counter(), 'east': Counter()}
    for i in floor:
        x, y = reference.world(i % reference.width, i // reference.width)
        col, row = grid.cell(x, y)
        j = row * grid.width + col
        if not (0 <= col < grid.width and 0 <= row < grid.height):
            label = 'unknown'
        elif grid.cells[j] == 0:
            label = 'free' if j in connected else 'disconnected'
        else:
            label = 'occupied' if grid.cells[j] > 0 else 'unknown'
        counts[label] += 1
        region = 'west' if x < -1.65 else 'east' if x > 1.65 else 'center'
        regions[region][label] += 1

    # Report stray free pixels outside the outer wall faces separately.
    exterior = {i for i, value in enumerate(grid.cells)
                if value == 0 and max(map(abs, grid.world(i % grid.width, i // grid.width))) > 5.12}
    return {
        'floor_cells': len(floor),
        'free': counts['free'] + counts['disconnected'],
        'unknown': counts['unknown'],
        'occupied': counts['occupied'],
        'disconnected_free': counts['disconnected'],
        'free_percent': 100 * (counts['free'] + counts['disconnected']) / len(floor),
        'connected_free_percent': 100 * counts['free'] / len(floor),
        'connected_percent_by_region': {
            key: 100 * c['free'] / sum(c.values()) for key, c in regions.items()
        },
        'boundary_match_percent': boundary_match(grid, reference, solid, floor),
        'exterior_free_pixels': len(exterior),
        'connected_exterior_pixels': len(connected & exterior),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('map', type=Path, help='Nav2 map YAML with a relative PGM path')
    parser.add_argument('--min-coverage', type=float, default=95.0,
                        help='Minimum connected free floor percentage (default 95)')
    args = parser.parse_args()
    if not 0 <= args.min_coverage <= 100:
        parser.error('Coverage must be in [0, 100]')
    result = score(read_map(args.map))
    print(json.dumps(result, indent=2))
    if result['connected_exterior_pixels']:
        raise SystemExit('Free cells connect spawn to the exterior of the course')
    if result['boundary_match_percent'] < 95.0:
        raise SystemExit('Fewer than 95% of course boundary samples match occupied cells')
    if result['connected_free_percent'] < args.min_coverage:
        raise SystemExit('Connected free floor coverage below target')


if __name__ == '__main__':
    main()
