"""Sāṃkhya Enterprise Mesh Gateway.

A FastAPI service exposing a single ``/verify`` endpoint that runs a proposed
agent action through all five guardrail layers plus lease-based concurrency
control, and returns a clearance decision with diagnostics.
"""

import asyncio
import hashlib

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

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

# --- Tunable thresholds ---
SEMANTIC_CLEARANCE_THRESHOLD = 0.76
CRITICAL_LOCK_THRESHOLD = 0.50


def build_app() -> FastAPI:
    """Construct the FastAPI app with all layers initialized and wired."""
    app = FastAPI(title="Sāṃkhya Enterprise Mesh Gateway")

    # --- Initialize the five layers + concurrency manager ---
    db = UpgradedAkashaDB()
    kg = KarmaGraph()
    tridosha = TridoshaController()
    nyaya = NyayaEngine()
    lock_manager = ClusterLockManager()

    # --- Seed the dependency topology ---
    kg.add_dependency("AuthModule", "SessionGateway", failure_weight=0.90)
    kg.add_dependency("SessionGateway", "DatabaseSync", failure_weight=0.40)
    kg.add_dependency("AuthModule", "LoggingUtility", failure_weight=0.10)

    # --- Trusted source provenance ---
    trusted_hashes = [
        hashlib.sha256(
            "def decrypt_token(t): return secure_verify(t)".encode()
        ).hexdigest()[:16]
    ]

    class ConcurrentAgentPayload(BaseModel):
        agent_id: str
        agent_intent: str
        modified_module: str
        proposed_alloc: int
        proposed_payload: int

    @app.post("/verify")
    async def verify_agent_action(payload: ConcurrentAgentPayload):
        if payload.modified_module not in kg.graph.nodes:
            raise HTTPException(status_code=400, detail="Out of topology bounds.")

        # Layer 2: blast radius
        kappa = kg.compute_blast_radius(payload.modified_module)
        downstream_risks = [
            score for node, score in kappa.items() if node != payload.modified_module
        ]
        max_downstream_risk = max(downstream_risks) if downstream_risks else 0.0

        # Concurrency: acquire subgraph locks
        lock_granted, conflicting_nodes = lock_manager.acquire_subgraph_locks(
            agent_id=payload.agent_id,
            target_module=payload.modified_module,
            blast_radius_map=kappa,
            theta_crit=CRITICAL_LOCK_THRESHOLD,
        )

        if not lock_granted:
            return {
                "clearance": False,
                "diagnostics": {
                    "concurrency_lock_status": "CONFLICT_DENIED",
                    "lock_conflict_nodes": conflicting_nodes,
                    "security_alert": (
                        f"423 LOCKED: Agent '{payload.agent_id}' rejected. "
                        "Resource locked."
                    ),
                },
            }

        # Layer 1: semantic retrieval
        hits = db.query(payload.agent_intent, top_k=1)
        if not hits:
            lock_manager.release_agent_locks(payload.agent_id)
            raise HTTPException(status_code=404, detail="Missing matrix.")

        best_match = hits[0]
        if best_match["unified_score"] < SEMANTIC_CLEARANCE_THRESHOLD:
            lock_manager.release_agent_locks(payload.agent_id)
            return {
                "clearance": False,
                "diagnostics": {"concurrency_lock_status": "REJECTED_SEMANTIC"},
            }

        # Layer 3: live telemetry through the neural controller
        telemetry = fetch_live_telemetry()
        simplex_dist = tridosha(telemetry).detach().numpy().tolist()
        instability = environmental_instability(simplex_dist)
        source_hash = hashlib.sha256(best_match["triple"][2].encode()).hexdigest()[:16]

        # Layer 4: syllogistic audit (instability amplifies effective causal risk)
        is_valid_logic, pramana_score, weights = nyaya.audit(
            best_match["unified_score"],
            max_downstream_risk,
            source_hash,
            trusted_hashes,
            instability=instability,
        )

        # Layer 5: formal buffer-safety proof
        is_safe_buffer = PurusaSubstrate.verify_buffer_safety(
            payload.proposed_alloc, payload.proposed_payload
        )

        clearance_granted = bool(is_valid_logic and is_safe_buffer)

        # Async hold: yield to the event loop so concurrent agents can enter.
        await asyncio.sleep(1.5)

        # Release locks only after processing concludes.
        lock_manager.release_agent_locks(payload.agent_id)

        return {
            "clearance": clearance_granted,
            "diagnostics": {
                "concurrency_lock_status": "LEASE_GRANTED",
                "layer1_score": round(best_match["unified_score"], 4),
                "layer3_instability": round(instability, 4),
                "layer4_pramana_score": round(pramana_score, 4),
                "layer5_smt_proof_passed": is_safe_buffer,
            },
        }

    # Expose components for scripts / tests that import the app module.
    app.state.db = db
    app.state.kg = kg
    app.state.lock_manager = lock_manager
    app.state.trusted_hashes = trusted_hashes

    return app


# Module-level app for `uvicorn guardrail.api:app`
app = build_app()
