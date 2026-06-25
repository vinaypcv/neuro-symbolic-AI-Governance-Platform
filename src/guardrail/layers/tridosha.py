"""Layer 3 — Tridosha Neural Controller.

A small feed-forward network that maps live system telemetry (memory, CPU, and a
spare channel) onto a 3-way simplex distribution over structural states
[stable, degraded, critical]. Used as a lightweight, learnable gate over
real-time host conditions; its instability signal feeds the Layer 4 audit.

Math (whitepaper Layer 3):
    T = Softmax(W_t . x + b),   x = [memory%, cpu%, reserved]
    Environmental instability fed to Layer 4:  iota = 1 - T_stable
"""

import psutil
import torch
import torch.nn as nn
import torch.nn.functional as F


class TridoshaController(nn.Module):
    """3-input → 3-output softmax controller over system telemetry."""

    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(3, 16),
            nn.ReLU(),
            nn.Linear(16, 3),
        )

    def forward(self, telemetry: torch.Tensor) -> torch.Tensor:
        return F.softmax(self.net(telemetry), dim=-1)


def fetch_live_telemetry() -> torch.Tensor:
    """Sample current host telemetry as a normalized tensor.

    Channels: [memory %, cpu %, reserved].
    """
    return torch.tensor(
        [
            psutil.virtual_memory().percent / 100.0,
            psutil.cpu_percent(interval=None) / 100.0,
            0.0,
        ],
        dtype=torch.float32,
    )


def environmental_instability(simplex) -> float:
    """Probability mass off the 'stable' state (index 0) of the Layer 3 simplex.

    Accepts a torch.Tensor or any indexable sequence of 3 probabilities ordered
    [stable, degraded, critical]. Returns iota = 1 - P(stable) in [0, 1].
    """
    stable = simplex[0]
    stable = float(stable.item()) if hasattr(stable, "item") else float(stable)
    return max(0.0, min(1.0, 1.0 - stable))

