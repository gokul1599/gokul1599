#!/usr/bin/env python3
"""Add a timed Gokul signature to both generated contribution-snake SVGs."""

from pathlib import Path
import re

FILES = (
    Path("dist/github-contribution-grid-snake.svg"),
    Path("dist/github-contribution-grid-snake-dark.svg"),
)

CSS_TEMPLATE = """
@keyframes signatureReveal {
  0%, 76.8% { opacity: 0; transform: translateY(8px); }
  80%, 99.5% { opacity: 1; transform: translateY(0); }
  100% { opacity: 0; transform: translateY(8px); }
}
.signature {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  font-size: 17px;
  font-weight: 700;
  letter-spacing: 5px;
  text-anchor: middle;
  animation: signatureReveal __DURATION__ linear infinite;
}
"""

for path in FILES:
    if not path.exists():
        raise SystemExit(f"Expected generated SVG not found: {path}")

    svg = path.read_text(encoding="utf-8")
    duration_match = re.search(
        r"animation:none(?:\s+linear)?\s+([0-9.]+ms)",
        svg,
    )
    if not duration_match:
        raise SystemExit(f"Could not detect snake animation duration in {path}")

    duration = duration_match.group(1)
    signature_color = "#f0f6fc" if path.name.endswith("-dark.svg") else "#24292f"
    css = CSS_TEMPLATE.replace("__DURATION__", duration)
    css = css.replace(
        ".signature {",
        f".signature {{\n  fill: {signature_color};",
    )

    if "</style>" not in svg or "</svg>" not in svg:
        raise SystemExit(f"Unexpected SVG structure in {path}")

    svg = svg.replace("</style>", css + "\n</style>", 1)
    svg = svg.replace(
        "</svg>",
        '<text class="signature" x="424" y="148">Gokul</text></svg>',
        1,
    )
    path.write_text(svg, encoding="utf-8")
    print(f"Added timed Gokul signature to {path} ({duration})")
