# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Figure styling for this repository, kept in one place.

The same reasoning as src/figstyle.py in the companion repository: SciencePlots for the type
proportions of a journal page (with 'no-latex', since LaTeX is not a dependency here), and
Crameri's maps wherever a continuous scale appears, because a ramp that is not perceptually
ordered misleads a reader even when the data behind it is right.
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import scienceplots  # noqa: F401  registers the styles used below
import cmcrameri.cm as cmc  # noqa: F401  registers the colour maps

plt.style.use(["science", "no-latex"])
plt.rcParams.update({
    "figure.dpi": 120,
    "savefig.dpi": 400,
    "savefig.bbox": "tight",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.linewidth": 0.6,
    "axes.titlesize": 0,
    "legend.frameon": True,
    "legend.framealpha": 0.9,
    "legend.fontsize": 6.5,
})

SEQ = cmc.batlow
DIV = cmc.vik
INK = "#1F2937"
MUTE = "#5F6B78"
TEAL = "#0F4D92"
RUST = "#973F4E"
GREY = "#B8C2CC"
RED = "#7A1F2D"


def save(fig, path):
    fig.tight_layout()
    fig.savefig(str(path))
    plt.close(fig)
    return path