"""Neuro-Symbolic Agent Guardrail Engine.

A five-layer neuro-symbolic firewall for validating autonomous agent actions:

    Layer 1  Akasha vector substrate   (semantic memory + decay)
    Layer 2  KarmaGraph                (causal blast-radius analysis)
    Layer 3  Tridosha controller       (neural telemetry gate)
    Layer 4  Nyaya engine              (syllogistic audit)
    Layer 5  Purusa substrate          (Z3 formal buffer-safety proof)

served behind a FastAPI concurrency gateway.
"""

from .agents import AdvancedMultiVectorAgentPlant, AutonomousAgentPlant
from .concurrency import ClusterLockManager
from .layers import (
    KarmaGraph,
    NyayaEngine,
    PurusaSubstrate,
    TridoshaController,
    UpgradedAkashaDB,
    environmental_instability,
    fetch_live_telemetry,
)

__version__ = "0.1.0"

__all__ = [
    "UpgradedAkashaDB",
    "KarmaGraph",
    "TridoshaController",
    "fetch_live_telemetry",
    "environmental_instability",
    "NyayaEngine",
    "PurusaSubstrate",
    "ClusterLockManager",
    "AdvancedMultiVectorAgentPlant",
    "AutonomousAgentPlant",
]
