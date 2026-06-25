"""Distributed-style subgraph lock manager.

Provides lease-based mutual exclusion over modules in the dependency graph.
When an agent modifies a module, it also locks every downstream node whose
blast-radius score crosses the critical threshold, preventing concurrent agents
from racing on overlapping subgraphs.

Math (whitepaper Section 3):
    Lease:     L_a = {v_i} U {v_j in Descendants(v_i) | w(v_i, v_j) >= theta_crit}
    Conflict:  L_b ∩ L_a != empty  =>  HTTP 423 LOCKED
    with theta_crit = 0.50; bounded to graph horizon depth d <= 3.
"""

import threading
import time
from typing import Dict, List, Tuple


class ClusterLockManager:
    """Lease-based locks over modules and their critical descendants."""

    def __init__(self, lease_ttl_seconds: float = 5.0):
        self.active_locks: Dict[str, Tuple[str, float]] = {}
        self.ttl = lease_ttl_seconds
        self.lock = threading.Lock()

    def acquire_subgraph_locks(
        self,
        agent_id: str,
        target_module: str,
        blast_radius_map: Dict[str, float],
        theta_crit: float,
    ) -> Tuple[bool, List[str]]:
        """Try to lock the target plus all critical-risk descendants.

        Returns (granted, locked_or_conflicting_nodes).
        """
        t_now = time.time()
        self.release_expired_locks(t_now)

        nodes_to_lock = [target_module]
        for node, score in blast_radius_map.items():
            if score >= theta_crit:
                nodes_to_lock.append(node)
        nodes_to_lock = list(set(nodes_to_lock))

        with self.lock:
            # Check for conflicts before claiming anything.
            for node in nodes_to_lock:
                if node in self.active_locks:
                    owner, expires = self.active_locks[node]
                    if owner != agent_id and t_now < expires:
                        return False, [node]

            expire_time = t_now + self.ttl
            for node in nodes_to_lock:
                self.active_locks[node] = (agent_id, expire_time)
            return True, nodes_to_lock

    def release_expired_locks(self, t_now: float) -> None:
        expired_nodes = [
            node for node, (owner, exp) in self.active_locks.items() if t_now > exp
        ]
        for node in expired_nodes:
            del self.active_locks[node]

    def release_agent_locks(self, agent_id: str) -> None:
        with self.lock:
            targets = [
                node
                for node, (owner, exp) in self.active_locks.items()
                if owner == agent_id
            ]
            for n in targets:
                if n in self.active_locks:
                    del self.active_locks[n]
