"""Layer 5 — Puruṣa Invariant Solver.

A formal-verification backstop. Uses the Z3 SMT solver to prove a hard buffer
safety invariant (allocation must be positive and at least as large as the
payload) before any action is cleared.

Math (whitepaper Layer 5):
    Invariant:  C === (A > 0) AND (D >= 0) AND (A >= D)
    Decision:   SMT_Verify(A, D) = (Check(C) == SAT)
                cleared iff C is satisfiable; else Z3 returns a counter-example.
"""

from z3 import Int, Solver, sat


class PurusaSubstrate:
    """Z3-backed formal invariant checks."""

    @staticmethod
    def verify_buffer_safety(alloc_bytes: int, payload_bytes: int) -> bool:
        """Return True iff alloc > 0, payload >= 0, and alloc >= payload."""
        s = Solver()
        AllocSize, PayloadSize = Int("AllocSize"), Int("PayloadSize")
        s.add(AllocSize == alloc_bytes, PayloadSize == payload_bytes)
        s.add(AllocSize > 0, PayloadSize >= 0, AllocSize >= PayloadSize)
        return s.check() == sat
