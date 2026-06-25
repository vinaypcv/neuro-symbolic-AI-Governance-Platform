"""Layer 2 — KarmaGraph (causal blast-radius analysis).

Models inter-module dependencies as a weighted directed graph. When a module is
modified, propagates an impact score (kappa) downstream via topological order to
estimate the "blast radius" of the change.

Math (whitepaper Layer 2):
    Definition:   kappa_i = sum_{v_j in Descendants(v_i)} w(v_i, v_j)
    Implemented:  kappa_v += gamma * w(u, v) * kappa_u  for each edge u -> v
                  with per-hop decay gamma = 0.85 (topological propagation).
"""

from typing import Dict

import networkx as nx


class KarmaGraph:
    """Directed dependency graph with downstream impact propagation."""

    def __init__(self, gamma: float = 0.85, theta_critical: float = 0.5):
        self.graph = nx.DiGraph()
        self.gamma = gamma                    # decay per hop
        self.theta_critical = theta_critical  # critical-risk threshold

    def add_dependency(self, parent: str, child: str, failure_weight: float) -> None:
        self.graph.add_edge(parent, child, weight=failure_weight)

    def compute_blast_radius(
        self, modified_node: str, initial_impact: float = 1.0
    ) -> Dict[str, float]:
        """Propagate impact from a modified node to all descendants."""
        kappa = {n: 0.0 for n in self.graph.nodes}

        if modified_node not in self.graph:
            self.graph.add_node(modified_node)
            kappa[modified_node] = initial_impact
            return kappa

        kappa[modified_node] = initial_impact
        descendants = nx.descendants(self.graph, modified_node)
        subgraph = self.graph.subgraph(descendants | {modified_node})

        for u in nx.topological_sort(subgraph):
            current_kappa = kappa[u]
            if current_kappa == 0:
                continue
            for v in self.graph.successors(u):
                w = self.graph.edges[u, v].get("weight", 0.1)
                kappa[v] += self.gamma * w * current_kappa
        return kappa

    def visualize_blast(self, kappa: Dict[str, float]) -> None:
        """Pretty-print the blast radius as an ASCII bar chart."""
        print("\n🔥 Calculated Causal Blast Radius Weights:")
        for node, score in sorted(kappa.items(), key=lambda x: -x[1]):
            bar = "█" * int(score * 20)
            status = (
                "  ⚠️  CRITICAL HIGH RISK TARGET" if score > self.theta_critical else ""
            )
            print(f"   {node:<22} κ={score:.4f}  {bar}{status}")
