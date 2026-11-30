#!/usr/bin/env python3
"""Animate the contribution snake tracing GOKUL as connected pixel lettering."""

from __future__ import annotations

from collections import deque
from pathlib import Path
import re
import xml.etree.ElementTree as ET

FILES = (
    Path("dist/github-contribution-grid-snake.svg"),
    Path("dist/github-contribution-grid-snake-dark.svg"),
)

# Connected 5x5 pixel glyphs. Eight-way adjacency lets diagonal strokes
# connect naturally, while the snake still moves continuously cell-to-cell.
GLYPHS = {
    "G": (".###.", "#....", "#.###", "#...#", ".###."),
    "O": (".###.", "#...#", "#...#", "#...#", ".###."),
    "K": ("#...#", "#..#.", "###..", "#..#.", "#...#"),
    "U": ("#...#", "#...#", "#...#", "#...#", ".###."),
    "L": ("#....", "#....", "#....", "#....", "#####"),
}

GRID_STEP = 16
CELL_SIZE = 12
START_X = 184
START_Y = 16
LETTER_COLUMNS = 6
CONNECTOR_Y = 128
ANIMATION_MS = 42000
DRAW_START = 80.0
DRAW_END = 96.5
HOLD_END = 99.4


def glyph_cells(letter: str, offset: int) -> set[tuple[int, int]]:
    return {
        (offset + col, row)
        for row, line in enumerate(GLYPHS[letter])
        for col, bit in enumerate(line)
        if bit == "#"
    }


def trace_glyph(cells: set[tuple[int, int]]) -> list[tuple[int, int]]:
    """Depth-first continuous walk that visits every lit cell at least once."""
    if not cells:
        raise ValueError("A glyph cannot be empty")

    start = min(cells, key=lambda p: (p[1], p[0]))
    visited = {start}
    route = [start]

    def walk(current: tuple[int, int]) -> None:
        x, y = current
        neighbors = [
            point for point in cells
            if point not in visited
            and max(abs(point[0] - x), abs(point[1] - y)) == 1
        ]
        neighbors.sort(key=lambda p: (p[1], p[0]))
        for neighbor in neighbors:
            visited.add(neighbor)
            route.append(neighbor)
            walk(neighbor)
            route.append(current)

    walk(start)
    if visited != cells:
        raise ValueError("Glyph contains disconnected pixels")
    return route


def append_point(route: list[tuple[float, float]], point: tuple[float, float]) -> None:
    if not route or route[-1] != point:
        route.append(point)


def build_route() -> tuple[list[tuple[float, float]], dict[tuple[int, int], float]]:
    route: list[tuple[float, float]] = []
    first_visit: dict[tuple[int, int], int] = {}

    for letter_index, letter in enumerate("GOKUL"):
        offset = letter_index * LETTER_COLUMNS
        cells = glyph_cells(letter, offset)
        local_route = trace_glyph(cells)

        if route:
            # Travel through a quiet corridor below the lettering between glyphs.
            end_x, end_y = route[-1]
            next_col, next_row = local_route[0]
            next_x = START_X + next_col * GRID_STEP + CELL_SIZE / 2
            next_y = START_Y + next_row * GRID_STEP + CELL_SIZE / 2
            append_point(route, (end_x, CONNECTOR_Y))
            append_point(route, (next_x, CONNECTOR_Y))
            append_point(route, (next_x, next_y))

        for col, row in local_route:
            center = (
                START_X + col * GRID_STEP + CELL_SIZE / 2,
                START_Y + row * GRID_STEP + CELL_SIZE / 2,
            )
            append_point(route, center)
            first_visit.setdefault((col, row), len(route) - 1)

    return route, first_visit


def cumulative_progress(route: list[tuple[float, float]]) -> tuple[list[float], float]:
    distances = [0.0]
    for previous, current in zip(route, route[1:]):
        dx = current[0] - previous[0]
        dy = current[1] - previous[1]
        step = (dx * dx + dy * dy) ** 0.5
        if step <= 0:
            raise ValueError("Snake route contains a zero-length segment")
        distances.append(distances[-1] + step)
    total = distances[-1]
    return [distance / total for distance in distances], total


def make_svg(svg: str, dark: bool) -> str:
    if "</style>" not in svg or "</svg>" not in svg:
        raise ValueError("Unexpected generated SVG structure")

    # Make the original contribution animation slower without changing its route.
    svg = re.sub(r"\b[0-9]+(?:\.[0-9]+)?ms\b", f"{ANIMATION_MS}ms", svg)
    svg = re.sub(
        r"/\* GOKUL SIGNATURE START \*/.*?/\* GOKUL SIGNATURE END \*/",
        "",
        svg,
        flags=re.S,
    )
    svg = re.sub(r'<g id="snake-writes-gokul">.*?</g>', "", svg, flags=re.S)

    ink = "#57f287" if dark else "#238636"
    head_stroke = "#f0fff4" if dark else "#ffffff"
    route, first_visit = build_route()
    progress, total_distance = cumulative_progress(route)

    path_data = "M " + " L ".join(f"{x:g} {y:g}" for x, y in route)
    route_key_times = ";".join(f"{value:.7f}" for value in progress)
    route_key_points = route_key_times

    css = [
        "/* GOKUL SIGNATURE START */",
        f"""
@keyframes gokulTrail {{
  0%, {DRAW_START}% {{ stroke-dashoffset: {total_distance:.3f}; opacity: 0; }}
  {DRAW_START + 0.15:.3f}% {{ opacity: .28; }}
  {DRAW_END}% {{ stroke-dashoffset: 0; opacity: .28; }}
  {HOLD_END}% {{ stroke-dashoffset: 0; opacity: .28; }}
  100% {{ stroke-dashoffset: {total_distance:.3f}; opacity: 0; }}
}}
@keyframes gokulHead {{
  0%, {DRAW_START - 0.1:.3f}% {{ opacity: 0; }}
  {DRAW_START:.3f}% {{ opacity: 1; }}
  {DRAW_END:.3f}% {{ opacity: 1; }}
  {DRAW_END + 0.2:.3f}%, 100% {{ opacity: 0; }}
}}
.gokul-trail {{
  fill: none; stroke: {ink}; stroke-width: 7; stroke-linecap: round;
  stroke-linejoin: round; stroke-dasharray: {total_distance:.3f};
  stroke-dashoffset: {total_distance:.3f};
  filter: drop-shadow(0 0 5px {ink});
  animation: gokulTrail {ANIMATION_MS}ms linear infinite;
}}
.gokul-pixel {{
  fill: {ink}; stroke: {head_stroke}; stroke-width: .8;
  stroke-opacity: .25; opacity: 0;
  filter: drop-shadow(0 0 2px {ink});
}}
.gokul-head-glow {{
  fill: {ink}; opacity: 0; filter: drop-shadow(0 0 7px {ink});
  animation: gokulHead {ANIMATION_MS}ms linear infinite;
}}
.gokul-head {{
  fill: {ink}; stroke: {head_stroke}; stroke-width: 2; opacity: 0;
  animation: gokulHead {ANIMATION_MS}ms linear infinite;
}}
""",
    ]

    pixels = []
    for index, (col, row) in enumerate(sorted(first_visit, key=lambda p: first_visit[p])):
        route_index = first_visit[(col, row)]
        reveal_at = DRAW_START + progress[route_index] * (DRAW_END - DRAW_START)
        css.append(
            f"@keyframes gokulPixel{index} {{ "
            f"0%, {reveal_at:.4f}% {{ opacity: 0; }} "
            f"{min(reveal_at + 0.12, HOLD_END):.4f}%, {HOLD_END}% {{ opacity: 1; }} "
            f"100% {{ opacity: 0; }} }}"
        )
        css.append(
            f".gokul-pixel-{index} {{ "
            f"animation: gokulPixel{index} {ANIMATION_MS}ms linear infinite; }}"
        )
        x = START_X + col * GRID_STEP
        y = START_Y + row * GRID_STEP
        pixels.append(
            f'<rect class="gokul-pixel gokul-pixel-{index}" x="{x}" y="{y}" '
            f'width="{CELL_SIZE}" height="{CELL_SIZE}" rx="2.8" />'
        )

    head_frames = []
    for point, fraction in zip(route, progress):
        at = DRAW_START + fraction * (DRAW_END - DRAW_START)
        head_frames.append(
            f"{at:.5f}% {{ transform: translate({point[0]:g}px, {point[1]:g}px); }}"
        )
    first_point = route[0]
    last_point = route[-1]
    css.append(
        "@keyframes gokulHeadPath { "
        + f"0%, {DRAW_START:.5f}% {{ transform: translate({first_point[0]:g}px, {first_point[1]:g}px); }} "
        + " ".join(head_frames)
        + f" {DRAW_END:.5f}%, 100% {{ transform: translate({last_point[0]:g}px, {last_point[1]:g}px); }}"
        + " }"
    )
    css.append(
        f".gokul-head-glow, .gokul-head {{ transform-box: view-box; transform-origin: 0 0; "
        f"animation: gokulHeadPath {ANIMATION_MS}ms linear infinite, gokulHead {ANIMATION_MS}ms linear infinite; }}"
    )
    css.append("/* GOKUL SIGNATURE END */")
    trail = f'<path class="gokul-trail" d="{path_data}" />'
    signature = (
        '<g id="snake-writes-gokul">'
        + trail
        + "".join(pixels)
        + '<circle class="gokul-head-glow" cx="0" cy="0" r="10" />'
        + '<circle class="gokul-head" cx="0" cy="0" r="6.5" />'
        + "</g>"
    )

    svg = svg.replace("</style>", "\n".join(css) + "\n</style>", 1)
    svg = svg.replace("</svg>", signature + "</svg>", 1)
    ET.fromstring(svg)
    if svg.count('class="gokul-pixel ') != len(first_visit):
        raise ValueError("Not all GOKUL pixels were rendered")
    return svg


def main() -> None:
    route, first_visit = build_route()
    if len(first_visit) != sum(sum(bit == "#" for bit in row) for glyph in GLYPHS.values() for row in glyph):
        raise SystemExit("Self-check failed: a letter pixel is missing")
    if len(route) < len(first_visit):
        raise SystemExit("Self-check failed: snake route is incomplete")

    for path in FILES:
        if not path.exists():
            raise SystemExit(f"Expected generated SVG not found: {path}")
        original = path.read_text(encoding="utf-8")
        result = make_svg(original, path.name.endswith("-dark.svg"))
        path.write_text(result, encoding="utf-8")
        print(f"Validated {path}: snake-traced GOKUL, {len(first_visit)} pixels, {ANIMATION_MS}ms loop")


if __name__ == "__main__":
    main()
