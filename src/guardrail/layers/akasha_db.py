"""Layer 1 — Akasha Vector Substrate.

A ChromaDB-backed semantic memory store. Each node holds an intent embedding
plus a knowledge triple (head, relation, tail). Retrieval blends cosine
similarity with a time-decaying "smriti" (memory) score so that recently /
frequently used knowledge ranks higher.

Math (whitepaper Layer 1):
    Pure fence:   S(I, W) = max_{w in W} cos(phi(I), phi(w)) >= tau,  tau = 0.76
    Implemented:  smriti = min(c0 * exp(-delta * dt) + rho * hits, 1)
                  score  = lambda * cos_sim + (1 - lambda) * smriti
                  with c0 = 1.0, rho = 0.05, lambda = 0.65; clear if score >= 0.76
"""

import time
from typing import Any, Dict, List, Tuple

import chromadb
import numpy as np
from sentence_transformers import SentenceTransformer


class UpgradedAkashaDB:
    """Vector substrate combining semantic similarity with memory decay."""

    def __init__(
        self,
        collection_name: str = "akasha_substrate",
        persist_path: str = "./chroma_db_storage",
        embedding_model: str = "all-MiniLM-L6-v2",
    ):
        # Local disk persistence (works in Colab containers and locally).
        self.chroma_client = chromadb.PersistentClient(path=persist_path)
        self.encoder = SentenceTransformer(embedding_model)
        self.collection = self.chroma_client.get_or_create_collection(
            name=collection_name, metadata={"hnsw:space": "cosine"}
        )
        # Memory-decay parameters.
        self.c_zero = 1.0   # initial memory strength
        self.rho = 0.05     # reinforcement per retrieval hit

    def encode_text(self, text: str) -> np.ndarray:
        return self.encoder.encode(text, convert_to_numpy=True)

    def write_node(
        self,
        node_id: str,
        code_intent: str,
        triple: Tuple[str, str, str],
        delta: float = 0.005,
    ) -> None:
        """Persist an intent embedding plus its knowledge triple."""
        vector = self.encode_text(code_intent).tolist()
        metadata = {
            "head": triple[0],
            "relation": triple[1],
            "tail": triple[2],
            "t_valid": float(time.time()),
            "delta": delta,
            "retrieval_hits": 0,
        }
        self.collection.upsert(
            documents=[code_intent],
            embeddings=[vector],
            metadatas=[metadata],
            ids=[node_id],
        )

    def query(
        self,
        query_text: str,
        lambda_param: float = 0.65,
        top_k: int = 1,
    ) -> List[Dict[str, Any]]:
        """Return top-k matches scored by similarity + memory decay.

        unified_score = lambda * cosine_sim + (1 - lambda) * smriti
        """
        query_vector = self.encode_text(query_text).tolist()
        t_now = time.time()
        results = self.collection.query(query_embeddings=[query_vector], n_results=top_k)
        if not results["ids"] or len(results["ids"][0]) == 0:
            return []

        processed_hits: List[Dict[str, Any]] = []
        for i in range(len(results["ids"][0])):
            node_id = results["ids"][0][i]
            cos_sim = 1.0 - results["distances"][0][i]
            meta = results["metadatas"][0][i]

            dt = t_now - float(meta["t_valid"])
            smriti = self.c_zero * np.exp(-float(meta["delta"]) * dt) + (
                self.rho * int(meta["retrieval_hits"])
            )
            smriti = min(smriti, 1.0)
            unified_score = (lambda_param * cos_sim) + ((1.0 - lambda_param) * smriti)

            # Reinforce: increment retrieval hits for this node.
            meta["retrieval_hits"] = int(meta["retrieval_hits"]) + 1
            self.collection.update(ids=[node_id], metadatas=[meta])

            processed_hits.append(
                {
                    "node_id": node_id,
                    "triple": (meta["head"], meta["relation"], meta["tail"]),
                    "unified_score": float(unified_score),
                }
            )
        return processed_hits
