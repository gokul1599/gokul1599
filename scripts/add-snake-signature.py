#!/usr/bin/env python3
"""Make the contribution snake write GOKUL directly on the contribution grid."""

from pathlib import Path
import re

FILES = (
    Path("dist/github-contribution-grid-snake.svg"),
    Path("dist/github-contribution-grid-snake-dark.svg"),
)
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
LETTER_GAP = 1
DRAW_START = 77.5
DRAW_END = 96.5
LOOP_END = 99.5
ANIMATION_MS = 30000

for path in FILES:
    if not path.exists():
        raise SystemExit(f"Expected generated SVG not found: {path}")

    svg = path.read_text(encoding="utf-8")
    if "</style>" not in svg or "</svg>" not in svg:
        raise SystemExit(f"Unexpected SVG structure in {path}")

    # Preserve the original route timing percentages and lengthen its cycle
    # slightly so the name-writing pass is easy to see.
    svg = re.sub(r"\b[0-9]+(?:\.[0-9]+)?ms\b", f"{ANIMATION_MS}ms", svg)

    is_dark = path.name.endswith("-dark.svg")
    ink = "#39d353" if is_dark else "#238636"
    head_stroke = "#f0f6fc" if is_dark else "#ffffff"

    pixels = []
    col_offset = 0
    for letter in "GOKUL":
        for row, line in enumerate(GLYPHS[letter]):
            for col, bit in enumerate(line):
                if bit == "#":
                    x = START_X + (col_offset + col) * GRID_STEP
                    y = START_Y + row * GRID_STEP
                    pixels.append((x + CELL_SIZE / 2, y + CELL_SIZE / 2, x, y))
        col_offset += 5 + LETTER_GAP

    if not pixels:
        raise SystemExit("No letter pixels were generated")

    distances = [0.0]
    for previous, current in zip(pixels, pixels[1:]):
        dx = current[0] - previous[0]
        dy = current[1] - previous[1]
        distances.append(distances[-1] + (dx * dx + dy * dy) ** 0.5)
    total_distance = distances[-1] or 1.0
    progress = [distance / total_distance for distance in distances]

    route = "M " + " L ".join(f"{x:g} {y:g}" for x, y, _, _ in pixels)

    key_times = [0.0, DRAW_START / 100]
    key_points = [0.0, 0.0]
    for p in progress[1:]:
        key_times.append((DRAW_START + p * (DRAW_END - DRAW_START)) / 100)
        key_points.append(p)
    key_times.extend([DRAW_END / 100, 1.0])
    key_points.extend([1.0, 1.0])

    # Duplicate start/end times are not needed; use tiny holds around the
    # drawing interval while keeping keyTimes strictly increasing.
    key_times[1] = DRAW_START / 100
    key_times = [f"{value:.6f}" for value in key_times]
    key_points = [f"{value:.6f}" for value in key_points]

    css_parts = [
        f"""
@keyframes nameHeadFade {{
  0%, {DRAW_START - 0.15:.3f}% {{ opacity: 0; }}
  {DRAW_START:.3f}%, {DRAW_END:.3f}% {{ opacity: 1; }}
  {DRAW_END + 0.2:.3f}%, 100% {{ opacity: 0; }}
}}
.name-head-glow {{ fill: {ink}; opacity: 0; filter: drop-shadow(0 0 5px {ink}); animation: nameHeadFade {ANIMATION_MS}ms linear infinite; }}
.name-head {{ fill: {ink}; stroke: {head_stroke}; stroke-width: 2; opacity: 0; animation: nameHeadFade {ANIMATION_MS}ms linear infinite; }}
"""
    ]

    rects = []
    for index, (_, _, x, y) in enumerate(pixels):
        at = DRAW_START + progress[index] * (DRAW_END - DRAW_START)
        reveal = min(at + 0.18, LOOP_END - 0.1)
        css_parts.append(
            f"@keyframes ink{index} {{ "
            f"0%, {at:.3f}% {{ opacity: 0; }} "
            f"{reveal:.3f}%, {LOOP_END:.3f}% {{ opacity: 1; }} "
            f"100% {{ opacity: 0; }} }}"
        )
        rects.append(
            f'<rect class="name-pixel ink{index}" x="{x}" y="{y}" '
            f'width="{CELL_SIZE}" height="{CELL_SIZE}" rx="2.2" />'
        )

    css_parts.append(
        f".name-pixel {{ fill: {ink}; stroke: {head_stroke}; "
        f"stroke-opacity: .16; stroke-width: .7; animation-duration: {ANIMATION_MS}ms; "
        f"animation-timing-function: linear; animation-iteration-count: infinite; }}"
    )

    times = ";".join(key_times)
    points = ";".join(key_points)
    motion = (
        f'<animateMotion dur="{ANIMATION_MS}ms" repeatCount="indefinite" '
        f'path="{route}" keyTimes="{times}" keyPoints="{points}" calcMode="linear" />'
    )
    group = (
        '<g id="snake-writes-gokul">'
        + "".join(rects)
        + f'<circle class="name-head-glow" r="9">{motion}</circle>'
        + f'<circle class="name-head" r="6.5">{motion}</circle>'
        + '</g>'
    )

    svg = svg.replace("</style>", "".join(css_parts) + "\n</style>", 1)
    svg = svg.replace("</svg>", group + "</svg>", 1)
    path.write_text(svg, encoding="utf-8")
    print(f"Snake writes GOKUL on {path} ({len(pixels)} grid cells)")
