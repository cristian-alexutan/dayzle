"""Rules of the Logic game (Sunspots), with no Django code.

The grid is ``size`` × ``size`` cells, divided into ``size`` colored regions. The player places one
sun in every row, every column and every region, and no two suns may touch, not even diagonally.

A cell is a ``(row, col)`` pair, counted from 0. ``regions[row][col]`` is the region number of a
cell (0 to size - 1), and ``solution[row]`` is the column of the sun on that row.
"""

import random
from dataclasses import dataclass
from datetime import date

Cell = tuple[int, int]
Regions = list[list[int]]

# Grid sizes a puzzle may have. Above 9 × 9 the solver gets slow when an admin saves a puzzle.
MIN_SIZE = 4
MAX_SIZE = 9

# A hand-made level with exactly one solution (``tests/test_rules.py`` checks it), used by the
# tests and when the generator fails.
DEMO_SIZE = 6
DEMO_REGIONS: Regions = [
    [1, 0, 0, 0, 2, 2],
    [1, 1, 2, 2, 2, 2],
    [1, 1, 4, 4, 2, 2],
    [3, 3, 3, 4, 2, 2],
    [5, 5, 3, 4, 5, 5],
    [5, 5, 5, 5, 5, 5],
]
DEMO_SOLUTION = [2, 0, 4, 1, 3, 5]


# The grid grows over the week, so Monday is the easiest day and Sunday the hardest.
SIZE_BY_WEEKDAY = (6, 6, 7, 7, 8, 8, 9)  # Monday to Sunday


def size_for(day: date) -> int:
    """The grid size of a day's puzzle."""
    return SIZE_BY_WEEKDAY[day.weekday()]


def is_in_grid(cell: Cell, size: int) -> bool:
    row, col = cell
    return 0 <= row < size and 0 <= col < size


def touches(a: Cell, b: Cell) -> bool:
    """Two different cells touch when they are neighbors, diagonals included."""
    return a != b and abs(a[0] - b[0]) <= 1 and abs(a[1] - b[1]) <= 1


def conflicts(cell: Cell, suns: list[Cell], regions: Regions) -> list[Cell]:
    """The suns already on the board that break a rule together with a new sun on ``cell``.

    A rule is broken when they share a row, a column or a region, or when they touch.
    """
    row, col = cell
    return [
        sun
        for sun in suns
        if sun[0] == row
        or sun[1] == col
        or regions[sun[0]][sun[1]] == regions[row][col]
        or touches(sun, cell)
    ]


# The score starts at 1000 and goes down evenly to 0 over 2 minutes per row (12 minutes for a
# 6 × 6 grid). Each rejected sun costs 50 more points, and each hint 100.
MAX_SCORE = 1000
TIME_LIMIT_PER_ROW_MS = 2 * 60 * 1000
MISTAKE_PENALTY = 50
HINT_PENALTY = 100


def is_full(suns: list[Cell], size: int) -> bool:
    """Every row has its sun. Each sun was only accepted if it broke no rule, and every puzzle
    has exactly one solution, so a full board is that solution."""
    return len(suns) == size


def score(size: int, duration_ms: int, mistakes: int, hints: int = 0) -> int:
    """The final score, from 0 to 1000 (higher is better):
    ``max(0, round(1000 × (1 − duration / limit)) − 50 × mistakes − 100 × hints)``, with
    ``limit`` = 2 minutes per row.

    For example, a 6 × 6 grid solved in 3 minutes with 1 mistake and 1 hint scores
    750 − 50 − 100 = 600.
    """
    limit_ms = size * TIME_LIMIT_PER_ROW_MS
    time_points = round(MAX_SCORE * (1 - duration_ms / limit_ms))
    return max(0, time_points - MISTAKE_PENALTY * mistakes - HINT_PENALTY * hints)


def hint_candidates(solution: list[int], suns: list[Cell], hints: list[Cell]) -> list[Cell]:
    """The cells a hint may show: the solution's sun of every row that doesn't have it on the
    board yet and wasn't hinted before. A row with a sun in the wrong cell still counts."""
    known = set(suns) | set(hints)
    return [(row, col) for row, col in enumerate(solution) if (row, col) not in known]


def find_solutions(regions: Regions, limit: int = 2) -> list[list[int]]:
    """Find the solutions of a grid with backtracking, stopping after ``limit`` of them.

    Each solution gives the column of the sun on every row. A puzzle is valid only when there
    is exactly one. The search fills one row at a time and keeps the columns and regions
    already used, so each row only tries the cells that are still free.
    """
    size = len(regions)
    used_cols: set[int] = set()
    used_regions: set[int] = set()
    columns: list[int] = []
    found: list[list[int]] = []

    def place(row: int) -> None:
        if row == size:
            found.append(columns[:])
            return
        for col in range(size):
            region = regions[row][col]
            if col in used_cols or region in used_regions:
                continue
            # Only the sun on the row above can touch this one: same row and column are
            # already excluded, and rows further up are too far away.
            if columns and abs(columns[-1] - col) <= 1:
                continue
            used_cols.add(col)
            used_regions.add(region)
            columns.append(col)
            place(row + 1)
            columns.pop()
            used_cols.discard(col)
            used_regions.discard(region)
            if len(found) >= limit:
                return

    place(0)
    return found


def count_solutions(regions: Regions, limit: int = 2) -> int:
    """How many solutions a grid has, counting up to ``limit``."""
    return len(find_solutions(regions, limit))


def split_regions(regions: Regions) -> list[int]:
    """The regions whose cells are not all connected to each other (side by side, not
    diagonally), so the region is drawn as several separate pieces."""
    size = len(regions)
    split = []
    for region in sorted({cell for row in regions for cell in row}):
        cells = {(r, c) for r in range(size) for c in range(size) if regions[r][c] == region}
        start = next(iter(cells))
        reached = {start}
        to_visit = [start]
        while to_visit:
            row, col = to_visit.pop()
            for neighbor in ((row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1)):
                if neighbor in cells and neighbor not in reached:
                    reached.add(neighbor)
                    to_visit.append(neighbor)
        if reached != cells:
            split.append(region)
    return split


def validate_puzzle(size: int, regions: Regions, solution: list[int]) -> list[str]:
    """Check that a puzzle is well formed (a square grid of ``size`` connected regions) and has
    exactly one solution, ``solution``.

    Returns the problems found, as messages for the admin; an empty list means valid.
    """
    if not MIN_SIZE <= size <= MAX_SIZE:
        return [f"The grid must be from {MIN_SIZE} × {MIN_SIZE} to {MAX_SIZE} × {MAX_SIZE}."]
    if len(regions) != size or any(len(row) != size for row in regions):
        return [f"The regions must be a {size} × {size} grid."]
    if {cell for row in regions for cell in row} != set(range(size)):
        return [f"The grid must have exactly {size} regions, numbered 0 to {size - 1}."]
    split = split_regions(regions)
    if split:
        listed = ", ".join(str(region) for region in split)
        return [f"Every region must be one connected piece; these are split: {listed}."]
    if len(solution) != size or any(not 0 <= col < size for col in solution):
        return [f"The solution must give one column (0 to {size - 1}) for each of the {size} rows."]

    problems = []
    suns: list[Cell] = []
    for row, col in enumerate(solution):
        if conflicts((row, col), suns, regions):
            problems.append(f"The solution breaks a rule on row {row}.")
        suns.append((row, col))
    if problems:
        return problems

    if count_solutions(regions) != 1:
        problems.append("The grid has more than one solution.")
    return problems


# Grid sizes a practice puzzle can be generated in, and the one used when none is chosen.
PRACTICE_SIZES = (5, 6, 7, 8)
DEFAULT_PRACTICE_SIZE = DEMO_SIZE


# Generating a puzzle


class GenerationFailedError(Exception):
    """No puzzle with exactly one solution was found in the allowed attempts."""


@dataclass(frozen=True)
class GeneratedPuzzle:
    size: int
    regions: Regions
    solution: list[int]


# When regions grow, the smallest one grows next this often, and a random one otherwise: always
# the smallest makes look-alike blocks, always random makes one region swallow the grid.
GROW_SMALLEST_CHANCE = 0.6


def _neighbors(cell: Cell, size: int) -> list[Cell]:
    row, col = cell
    around = [(row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1)]
    return [neighbor for neighbor in around if is_in_grid(neighbor, size)]


def random_solution(size: int, rng: random.Random) -> list[int]:
    """A random column for the sun of every row: all columns different, no two suns touching."""

    def fill(columns: list[int]) -> list[int] | None:
        if len(columns) == size:
            return columns
        options = [col for col in range(size) if col not in columns]
        rng.shuffle(options)
        for col in options:
            if columns and abs(columns[-1] - col) <= 1:
                continue
            filled = fill([*columns, col])
            if filled is not None:
                return filled
        return None

    solution = fill([])
    if solution is None:  # only grids smaller than 4 × 4 have no solution at all
        raise GenerationFailedError(f"A {size} × {size} grid has no valid solution.")
    return solution


def grow_regions(solution: list[int], rng: random.Random) -> Regions:
    """Color the grid: each region starts at one sun of ``solution`` and grows one free
    neighboring cell at a time, until every cell belongs to a region.

    Every region is one connected piece and holds exactly one sun of ``solution``.
    """
    size = len(solution)
    regions = [[-1] * size for _ in range(size)]
    cells: list[list[Cell]] = []
    for row, col in enumerate(solution):
        regions[row][col] = row
        cells.append([(row, col)])

    def free_neighbors(region: int) -> list[Cell]:
        return [
            neighbor
            for cell in cells[region]
            for neighbor in _neighbors(cell, size)
            if regions[neighbor[0]][neighbor[1]] == -1
        ]

    for _ in range(size * size - size):
        growing = [region for region in range(size) if free_neighbors(region)]
        if rng.random() < GROW_SMALLEST_CHANCE:
            smallest = min(len(cells[region]) for region in growing)
            growing = [region for region in growing if len(cells[region]) == smallest]
        region = rng.choice(growing)
        row, col = rng.choice(free_neighbors(region))
        regions[row][col] = region
        cells[region].append((row, col))
    return regions


def _reachable(regions: Regions, start: Cell) -> set[Cell]:
    """The cells of ``start``'s region that can be reached from it, side by side."""
    size = len(regions)
    region = regions[start[0]][start[1]]
    reached = {start}
    to_visit = [start]
    while to_visit:
        for row, col in _neighbors(to_visit.pop(), size):
            if regions[row][col] == region and (row, col) not in reached:
                reached.add((row, col))
                to_visit.append((row, col))
    return reached


def _rule_out(regions: Regions, solution: list[int], other: list[int], rng: random.Random) -> bool:
    """Change the grid so that ``other`` is no longer a solution, keeping ``solution`` one.

    Moves a sun of ``other`` that isn't in ``solution`` into a neighboring region, which then
    holds two of ``other``'s suns. If that cuts its old region in two, the piece without the
    old region's sun of ``solution`` moves along, so every region stays one piece with exactly
    one sun of ``solution``. Returns False when no sun of ``other`` borders another region.

    Region ``r`` is the one grown around the sun of row ``r`` (see ``grow_regions``).
    """
    size = len(regions)
    cells = [(row, col) for row, col in enumerate(other) if col != solution[row]]
    rng.shuffle(cells)
    for row, col in cells:
        old = regions[row][col]
        targets = sorted({regions[r][c] for r, c in _neighbors((row, col), size)} - {old})
        if not targets:
            continue
        new = rng.choice(targets)
        regions[row][col] = new
        kept = _reachable(regions, (old, solution[old]))
        for r in range(size):
            for c in range(size):
                if regions[r][c] == old and (r, c) not in kept:
                    regions[r][c] = new
        return True
    return False


def generate(
    size: int, rng: random.Random | None = None, attempts: int = 20, fixes: int = 200
) -> GeneratedPuzzle:
    """A random puzzle of ``size`` × ``size`` with exactly one solution.

    Picks a random solution and grows a region around each of its suns. While the solver finds
    another solution, one cell of that solution moves to a neighboring region, which rules it
    out. If a grid can't be fixed in ``fixes`` moves, it starts again, up to ``attempts`` times.
    Pass a seeded ``rng`` for repeatable puzzles. Raises ``GenerationFailedError`` otherwise.
    """
    if not MIN_SIZE <= size <= MAX_SIZE:
        raise GenerationFailedError(f"The size must be from {MIN_SIZE} to {MAX_SIZE}.")
    rng = rng or random.Random()
    for _ in range(attempts):
        solution = random_solution(size, rng)
        regions = grow_regions(solution, rng)
        for _ in range(fixes):
            others = [found for found in find_solutions(regions) if found != solution]
            if not others:
                return GeneratedPuzzle(size, regions, solution)
            if not _rule_out(regions, solution, others[0], rng):
                break
    raise GenerationFailedError(f"No {size} × {size} puzzle found in {attempts} attempts.")
