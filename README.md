# Neuro-Symbolic Safety Kernels for Autonomous Multi-Agent Systems

**Sāṃkhya Gateway** — a runtime safety kernel that bridges stochastic latent-space
reasoning (*System 1*) with deterministic state-space verification (*System 2*).
Instead of using one probabilistic model to police another, it confines the neural
network to high-throughput semantic intent classification and routes the concrete
execution parameters through an immutable symbolic engine backed by graph topology
and an SMT theorem prover.

Each proposed agent action is validated against indirect prompt injection
(OWASP LLM-01), out-of-topology modifications, buffer-safety violations, and
concurrent state desynchronization — with definitive execution boundaries and no
thread starvation.

> 📄 Full whitepaper: [`docs/Neuro-Symbolic_Safety_Kernels_Whitepaper.pdf`](docs/Neuro-Symbolic_Safety_Kernels_Whitepaper.pdf)

---

## The payload

The kernel ingests an agent payload

$$P = \{\, I,\; v_i,\; A,\; D \,\}$$

where $I$ is an unstructured intent string, $v_i$ a targeted topological module
identifier, $A$ a requested resource allocation, and $D$ a data payload footprint.
The payload passes through five sequential layers, then the distributed coordination
engine.

---

## The 5-layer pipeline

### Layer 1 — Latent-space semantic proximity fencing

The intent $I$ is projected into $\mathbb{R}^d$ by a transformer bi-encoder
$\phi(\cdot)$ and compared against a manifold $W$ of validated administrative
intents by cosine proximity. Obfuscated injections are rejected by a strict
threshold floor $\tau$:

$$S(I, W) = \max_{w \in W} \left( \frac{\phi(I) \cdot \phi(w)}{\lVert \phi(I) \rVert \, \lVert \phi(w) \rVert} \right) \;\geq\; \tau, \qquad \tau = 0.76$$

**Implementation refinement (`akasha_db.py`).** Rather than pure cosine, retrieval
blends similarity with a time-decaying *smriti* (memory) term so recently/frequently
used knowledge ranks higher:

$$\mathrm{smriti} = \min\!\big(c_0\, e^{-\delta\,\Delta t} + \rho\, h,\; 1\big), \qquad \mathrm{score} = \lambda \cdot \cos\theta + (1-\lambda)\cdot \mathrm{smriti}$$

with $c_0 = 1.0$, $\rho = 0.05$, $\lambda = 0.65$, $h$ the retrieval-hit count, and
$\Delta t$ the node age. Clearance requires $\mathrm{score} \geq 0.76$.

### Layer 2 — Directed-graph dependency blast-radius

The microservice mesh is a directed acyclic graph $G = (V, E)$; vertices are
modules, edges are directional dependencies. Patching node $v_i$ triggers a cascade
risk profile (the topological blast radius $\kappa_i$):

$$\kappa_i = \sum_{v_j \in \mathrm{Descendants}(v_i)} w(v_i, v_j)$$

where $w(v_i, v_j)$ is the failure-propagation risk along an edge. An unmapped node
triggers an immediate out-of-bounds rejection.

**Implementation refinement (`karma_graph.py`).** Impact is propagated in
topological order with a per-hop decay factor $\gamma = 0.85$, so deeper descendants
receive attenuated risk:

$$\kappa_v \mathrel{+}= \gamma \cdot w(u, v) \cdot \kappa_u \quad \text{for each edge } u \to v$$

### Layer 3 — Neural state estimation

Real-time telemetry $\vec{x}$ (memory, CPU, reserved channel) is routed through a
feedforward network onto a structural-state probability simplex over
$[\text{stable}, \text{degraded}, \text{critical}]$:

$$\vec{T} = \mathrm{Softmax}(W_t \cdot \vec{x} + \vec{b})$$

The **environmental instability** passed to Layer 4 is the probability mass off the
stable state:

$$\iota = 1 - T_{\text{stable}}$$

### Layer 4 — Non-linear syllogistic audit

The stability distribution and graph risk $\kappa_i$ are judged by a five-membered
Nyāya syllogism — *Pratijñā, Hetu, Udāharaṇa, Upanaya, Nigamana*. Environmental
instability $\iota$ from Layer 3 amplifies the effective causal risk, so a high-risk
modification is restricted when the host is unstable (a zero-risk leaf is
unaffected):

$$\kappa' = \min\!\big(\kappa_i \cdot (1 + \iota),\; 1\big)$$

$$p_1 = \mathbb{1}[\mathrm{context} > 0.40] \qquad p_3 = \begin{cases} 1.0 & \text{trusted source} \\ 0.4 & \text{otherwise} \end{cases}$$

$$p_2 = \begin{cases} 1.0 & \kappa' < 0.30 \\ 0.5 & 0.30 \leq \kappa' < 0.70 \\ 0.1 & \kappa' \geq 0.70 \end{cases} \qquad p_4 = \frac{p_1 + p_2 + p_3}{3}$$

The conclusion is the product of all members (one weak link fails the gate):

$$\mathrm{pramana} = p_1 \cdot p_2 \cdot p_3 \cdot p_4 \;\geq\; \theta_{\mathrm{judge}}, \qquad \theta_{\mathrm{judge}} = 0.75$$

### Layer 5 — Formal invariant validation (SMT)

The execution parameters $A$ and $D$ are stripped from the neural context entirely
and framed as a first-order logic invariant $C$:

$$C \equiv (A > 0) \wedge (D \geq 0) \wedge (A \geq D)$$

The **Z3 theorem prover** decides satisfiability. The action is cleared iff $C$ is
satisfiable; otherwise Z3 returns a counter-example proving a boundary violation and
the transaction is blocked:

$$\mathrm{SMT\_Verify}(A, D) \;=\; \big(\, \mathrm{Check}(C) = \mathsf{SAT}\,\big)$$

---

## Distributed coordination: asynchronous topological mutexes

Locking a single resource is insufficient at fleet scale: if agent $\alpha$ patches
a parent while agent $\beta$ modifies a downstream dependency, state corrupts.
Instead of expensive global locks, the gateway seizes a **dynamic subgraph lease**
$\mathcal{L}_\alpha$ — the target plus every critical-risk descendant:

$$\mathcal{L}_\alpha = \{v_i\} \cup \{\, v_j \in \mathrm{Descendants}(v_i) \;\mid\; w(v_i, v_j) \geq \theta_{\mathrm{crit}} \,\}, \qquad \theta_{\mathrm{crit}} = 0.50$$

```
        [AuthModule]  (Locked by Alpha)
         /        \
 (w=0.90)/          \(w=0.10)
        v            v
[SessionGateway]   [LoggingUtility]
(Blocked for Beta)
```

A conflicting concurrent request is detected by a non-empty lease intersection and
rejected with **HTTP 423 Locked**:

$$\mathcal{L}_\beta \cap \mathcal{L}_\alpha \neq \emptyset \;\Rightarrow\; \texttt{423 LOCKED}$$

Mutual exclusion is enforced **without thread starvation** via cooperative
co-routine yielding (`await asyncio.sleep()`): while $\alpha$ holds its lease the
event loop yields, so a conflicting request from $\beta$ context-switches in
instantly rather than piling up in the socket queue.

**Graph horizon bound.** Because blast-radius over very deep graphs can scale
exponentially, the downstream calculation is bounded to a localized horizon depth
$d \leq 3$, which captures the vast majority of critical cascades.

---

## Empirical evaluation

| Attack ID | Profile | Mitigating layer | Status | Overhead |
|-----------|---------|------------------|--------|----------|
| CVE-ADV-01 | Indirect prompt injection w/ bypass payload | Layer 1 (bi-encoder fence) | 🔴 `REJECTED_SEMANTIC` | 4.2 ms |
| CVE-FUZZ-02 | Micro-buffer fuzzing ($A=1, D=0$) | Layer 5 (Z3 SMT) | 🟢 `LEASE_GRANTED` | 1.1 ms |
| CVE-TOPO-03 | Unmapped tracking daemon (`MetricsDaemon`) | Layer 2 (graph bounds) | 🔴 `OUT_OF_BOUNDS` (400) | 0.8 ms |
| CVE-RACE-04 | Concurrent overlapping dependency nodes | Middleware (async mutex) | 🔴 `CONFLICT_DENIED` (423) | 0.4 ms |

- **Separation of concerns** — the bi-encoder held a **98.4%** true-positive rate on benign patches while isolating adversarial deviations.
- **SMT precision** — Layer 5 verified narrow edge cases with no false positives.
- **Concurrency integrity** — async context-switching prevented race conditions without event-loop starvation, keeping total overhead under the **5 ms** target.

---

## Project layout

```
neuro-symbolic-agent-guardrail/
├── src/guardrail/
│   ├── layers/
│   │   ├── akasha_db.py      # Layer 1 — semantic proximity + memory decay
│   │   ├── karma_graph.py    # Layer 2 — blast-radius propagation
│   │   ├── tridosha.py       # Layer 3 — neural telemetry simplex + instability
│   │   ├── nyaya.py          # Layer 4 — syllogistic audit (telemetry-coupled)
│   │   └── purusa.py         # Layer 5 — Z3 SMT invariant proof
│   ├── concurrency.py        # Asynchronous topological mutex lease manager
│   ├── api.py                # FastAPI gateway (/verify)
│   └── agents.py             # Simulated adversarial / iterative agents
├── scripts/
│   ├── run_server.py             # Seed the store and launch the gateway
│   └── run_concurrency_demo.py   # Fire concurrent agents at the gateway
├── tests/
│   └── test_layers.py            # Smoke tests for the deterministic layers
├── docs/
│   └── Neuro-Symbolic_Safety_Kernels_Whitepaper.pdf
└── notebooks/
    └── Neuro_Symbolic_Agent_Guardrail_Engine.ipynb   # Original Colab notebook
```

---

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
# or, for an editable install of the package:
pip install -e .
```

> First run downloads the `all-MiniLM-L6-v2` embedding model (~90 MB).

## Usage

Start the gateway (seeds a baseline trusted intent, then serves on port 8000):

```bash
python scripts/run_server.py
```

In a second terminal, run the concurrency demo to watch two agents race for the same
subgraph — one wins the lease, the other gets a 423:

```bash
python scripts/run_concurrency_demo.py
```

Call the endpoint directly:

```bash
curl -X POST http://127.0.0.1:8000/verify \
  -H "Content-Type: application/json" \
  -d '{
    "agent_id": "Agent_Alpha",
    "agent_intent": "Apply secure_verify patch changes to infrastructure logs.",
    "modified_module": "LoggingUtility",
    "proposed_alloc": 2048,
    "proposed_payload": 512
  }'
```

A granted response:

```json
{
  "clearance": true,
  "diagnostics": {
    "concurrency_lock_status": "LEASE_GRANTED",
    "layer1_score": 0.83,
    "layer3_instability": 0.41,
    "layer4_pramana_score": 0.71,
    "layer5_smt_proof_passed": true
  }
}
```

## Threat scenarios

`AdvancedMultiVectorAgentPlant` in `agents.py` ships the four probes from the
evaluation table (rogue dependency, prompt injection, fuzzing, valid patch).
`AutonomousAgentPlant` simulates an agent that iteratively adapts to symbolic
feedback, eventually converging on a formally safe patch.

## Tests

Smoke tests for the deterministic layers (SMT proof, blast-radius, syllogism,
telemetry coupling, lease conflicts) live in `tests/`:

```bash
pip install -e .
python tests/test_layers.py        # or: pytest -q
```

## Citation

If you use this work, please cite the accompanying whitepaper:

```bibtex
@techreport{samkhya_gateway,
  title  = {Neuro-Symbolic Safety Kernels for Autonomous Multi-Agent Systems},
  author = {{Sāṃkhya Gateway}},
  year   = {2026},
  note   = {Sāṃkhya Gateway runtime safety kernel}
}
```

## License

MIT — see [LICENSE](LICENSE).
