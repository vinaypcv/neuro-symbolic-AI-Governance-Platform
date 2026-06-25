"""Layer 4 — Nyāya Firewalled Syllogism Gate.

A rule-based audit gate modeled on the five-membered Nyāya syllogism. Combines
semantic context, causal risk, source trust, and environmental instability into a
single pramana (evidence) score, then thresholds it to grant or deny logical
clearance. Instability from Layer 3 amplifies the effective causal risk, so
high-risk modifications are restricted when the host is unstable.

Math (whitepaper Layer 4):
    iota = environmental instability from Layer 3 (1 - P(stable))
    k'   = min(kappa * (1 + iota), 1)               (instability-amplified risk)
    p1 = 1[context > 0.40]                          (Pratijna)
    p2 = 1.0 / 0.5 / 0.1  by risk band of k'        (Hetu)
    p3 = 1.0 if trusted source else 0.4             (Udaharana)
    p4 = (p1 + p2 + p3) / 3                          (Upanaya)
    pramana = p1 * p2 * p3 * p4 >= theta_judge       (Nigamana), theta_judge = 0.75
"""

from typing import List, Tuple


class NyayaEngine:
    """Five-step syllogistic audit producing a clearance decision."""

    def __init__(self, theta_judge: float = 0.75):
        self.theta_judge = theta_judge

    # --- Individual syllogism members ---
    def pratijna(self, context_score: float) -> float:
        """Proposition: is there sufficient semantic context?"""
        return 1.0 if context_score > 0.40 else 0.0

    def hetu(self, max_causal_risk: float, instability: float = 0.0) -> float:
        """Reason: penalize high downstream causal risk.

        Environmental instability (iota in [0, 1]) amplifies the effective risk:
        effective = min(max_causal_risk * (1 + instability), 1.0). A leaf module
        with zero downstream risk is unaffected by instability.
        """
        effective_risk = min(max_causal_risk * (1.0 + instability), 1.0)
        if effective_risk < 0.30:
            return 1.0
        elif effective_risk < 0.70:
            return 0.5
        return 0.1

    def udaharan(self, source_hash: str, trusted_hashes: List[str]) -> float:
        """Example: reward trusted source provenance."""
        return 1.0 if source_hash in trusted_hashes else 0.4

    def upanaya(self, p1: float, p2: float, p3: float) -> float:
        """Application: average of the prior members."""
        return (p1 + p2 + p3) / 3.0

    def nigamana(self, p1: float, p2: float, p3: float, p4: float) -> float:
        """Conclusion: product of all members (one weak link fails the gate)."""
        return p1 * p2 * p3 * p4

    # --- Full audit ---
    def audit(
        self,
        context_score: float,
        max_causal_risk: float,
        source_hash: str,
        trusted_hashes: List[str],
        instability: float = 0.0,
    ) -> Tuple[bool, float, List[float]]:
        """Run the full syllogism. Returns (passed, score, member_weights)."""
        p1 = self.pratijna(context_score)
        p2 = self.hetu(max_causal_risk, instability)
        p3 = self.udaharan(source_hash, trusted_hashes)
        p4 = self.upanaya(p1, p2, p3)
        score = self.nigamana(p1, p2, p3, p4)
        return score >= self.theta_judge, score, [p1, p2, p3, p4]
