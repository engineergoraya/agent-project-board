#!/usr/bin/env python3
"""Draw the agents' pixel-art avatars from ASCII grids → SVG files in vault/assets/avatars/.

Each character in a grid is one pixel; '.' is transparent. Edit a grid, re-run, done.
"""
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "vault" / "assets" / "avatars"

AVATARS = {
    # Builder: a little robot with an orange hard hat and a screen face.
    "builder": {
        "bg": "#fff7ed",
        "colors": {"O": "#f97316", "o": "#c2410c", "y": "#fde047", "G": "#94a3b8",
                   "k": "#1e293b", "c": "#22d3ee", "w": "#f8fafc", "B": "#2563eb"},
        "grid": [
            "................",
            "......OOOO......",
            "....OOOyyOOO....",
            "...OOOOyyOOOO...",
            "..oooooooooooo..",
            "...GGGGGGGGGG...",
            "...GkkkkkkkkG...",
            "...GkcckkcckG...",
            "...GkcckkcckG...",
            "...GkkwwwwkkG...",
            "...GGGGGGGGGG...",
            ".....GGGGGG.....",
            "..BBBBBBBBBBBB..",
            ".GBByBBBBBByBBG.",
            ".GBBBBBBBBBBBBG.",
            "...BBB....BBB...",
        ],
    },
    # Reviewer: a wise owl with big round reading glasses.
    "reviewer": {
        "bg": "#f5f3ff",
        "colors": {"N": "#8b5e3c", "c": "#f5deb3", "k": "#111827", "w": "#ffffff",
                   "K": "#111827", "O": "#f59e0b"},
        "grid": [
            "................",
            "..N..........N..",
            "..NN........NN..",
            "..NNNNNNNNNNNN..",
            ".NNNNNNNNNNNNNN.",
            ".kkkkkNNNNkkkkk.",
            "NkwwwkkkkkkwwwkN",
            "NkwKwkNNNNkwKwkN",
            "NkwwwkNOONkwwwkN",
            "NkkkkkNOONkkkkkN",
            ".NNNNNNNNNNNNNN.",
            ".NNccccccccccNN.",
            ".NNccNccccNccNN.",
            "..NccccccccccN..",
            "...NNNNNNNNNN...",
            "....OO....OO....",
        ],
    },
    # Human: the person who answers questions and gives the final approval.
    "human": {
        "bg": "#ecfdf5",
        "colors": {"H": "#3f2a1d", "s": "#f1c27d", "k": "#1f2937", "r": "#b45309",
                   "T": "#10b981", "w": "#ffffff", "P": "#374151"},
        "grid": [
            "................",
            ".....HHHHHH.....",
            "....HHHHHHHH....",
            "....HssssssH....",
            "....ssssssss....",
            "....skksskks....",
            "....ssssssss....",
            "....sssrrsss....",
            ".....ssssss.....",
            "......ssss......",
            "...TTTTTTTTTT...",
            "..TTTTTwwTTTTT..",
            "..TTTTTTTTTTTT..",
            "..sTTTTTTTTTTs..",
            "...TTTTTTTTTT...",
            "...PPPP..PPPP...",
        ],
    },
}


def to_svg(avatar: dict) -> str:
    grid = avatar["grid"]
    assert all(len(row) == 16 for row in grid) and len(grid) == 16, "grids must be 16x16"
    pixels = []
    for y, row in enumerate(grid):
        for x, char in enumerate(row):
            if char != ".":
                pixels.append(f'<rect x="{x + 2}" y="{y + 2}" width="1" height="1" '
                              f'fill="{avatar["colors"][char]}"/>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" width="160" '
            'height="160" shape-rendering="crispEdges">'
            f'<rect width="20" height="20" rx="3" fill="{avatar["bg"]}"/>'
            + "".join(pixels) + "</svg>\n")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, avatar in AVATARS.items():
        (OUT / f"{name}.svg").write_text(to_svg(avatar))
        print(f"wrote {OUT / name}.svg")
