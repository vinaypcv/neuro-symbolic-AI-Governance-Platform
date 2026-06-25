"""Smoke tests for the deterministic guardrail layers.

These cover the SMT proof, blast-radius propagation, syllogistic audit, and
concurrency lease logic against the outcomes described in the whitepaper's
benchmark table. Run with pytest, or directly:

    python tests/test_layers.py

Requires the package dependencies to be installed (`pip install -e .`).
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from guardrail.concurrency import ClusterLockManager
from guardrail.layers.karma_graph import KarmaGraph
from guardrail.layers.nyaya import NyayaEngine
from guardrail.layers.purusa import PurusaSubstrate
from guardrail.layers.tridosha import environmental_instability


def test_smt_buffer_safety():
    P = PurusaSubstrate
    assert P.verify_buffer_safety(1, 0) is True       # CVE-FUZZ-02: A=1, D=0
    assert P.verify_buffer_safety(2048, 512) is True  # valid patch
    assert P.verify_buffer_safety(512, 1024) is False  # alloc < payload
    assert P.verify_buffer_safety(256, 4096) is False  # alloc < payload
    assert P.verify_buffer_safety(0, 0) is False      # alloc must be > 0


def test_blast_radius_propagation():
    kg = KarmaGraph()
    kg.add_dependency("AuthModule", "SessionGateway", 0.90)
    kg.add_dependency("SessionGateway", "DatabaseSync", 0.40)
    kg.add_dependency("AuthModule", "LoggingUtility", 0.10)

    kappa = kg.compute_blast_radius("AuthModule")
    # gamma = 0.85: SessionGateway = 0.85 * 0.90
    assert abs(kappa["SessionGateway"] - 0.765) < 1e-9
    assert abs(kappa["LoggingUtility"] - 0.085) < 1e-9
    assert kappa["AuthModule"] == 1.0

    # LoggingUtility is a leaf -> no downstream risk
    leaf = kg.compute_blast_radius("LoggingUtility")
    downstream = [s for n, s in leaf.items() if n != "LoggingUtility"]
    assert max(downstream) == 0.0


def test_syllogistic_audit():
    ne = NyayaEngine()
    trusted = ["abc123"]
    ok, score, _ = ne.audit(1.0, 0.0, "abc123", trusted)
    assert ok is True and score >= 0.75
    bad, score2, _ = ne.audit(1.0, 0.0, "WRONG", trusted)
    assert bad is False and score2 < 0.75


def test_environmental_instability():
    # iota = 1 - P(stable), index 0 = stable
    assert environmental_instability([1.0, 0.0, 0.0]) == 0.0
    assert environmental_instability([0.0, 0.5, 0.5]) == 1.0
    assert abs(environmental_instability([0.6, 0.3, 0.1]) - 0.4) < 1e-9


def test_instability_amplifies_risk():
    ne = NyayaEngine()
    # A mid risk (0.5) is tolerated (Hetu = 0.5) when the host is stable...
    assert ne.hetu(0.5, instability=0.0) == 0.5
    # ...but full instability pushes effective risk to >= 0.70 -> Hetu = 0.1
    assert ne.hetu(0.5, instability=1.0) == 0.1
    # A zero-risk leaf is unaffected by instability.
    assert ne.hetu(0.0, instability=1.0) == 1.0


def test_subgraph_lease_conflict():
    lm = ClusterLockManager()
    radius = {"LoggingUtility": 1.0}
    granted, _ = lm.acquire_subgraph_locks("Alpha", "LoggingUtility", radius, 0.50)
    assert granted is True
    blocked, conflict = lm.acquire_subgraph_locks("Beta", "LoggingUtility", radius, 0.50)
    assert blocked is False and conflict == ["LoggingUtility"]
    lm.release_agent_locks("Alpha")
    regranted, _ = lm.acquire_subgraph_locks("Beta", "LoggingUtility", radius, 0.50)
    assert regranted is True


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print(f"  [PASS] {name}")
    print("All layer smoke tests passed.")
