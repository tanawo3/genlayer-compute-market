# GenLayer Compute Market Optimizer

A MILP‑based matching engine that pairs AI compute providers with consumers on GenLayer, maximizing provider profit while satisfying QoS, budget, and capacity constraints.

## 🎯 Purpose
Decentralize AI compute markets:  
- **Providers** (GPU/TPU farms, edge nodes) list capacity, price, and QoS.  
- **Consumers** (AI developers, agents) specify demand, budget, and minimum QoS.  
- The optimizer finds the optimal assignment of providers to consumers.

## 📦 Files
- `mip_solver.py` – Core MILP model (uses `genlayer_optimizer.mixed_integer`).  
- `contract.py` – Skeleton GenLayer intelligent contract showing integration.  
- `example_compute_market()` – Demo runnable off‑chain.

## ✅ Builder Submission Guidance

**Impact Statement for Reviewers**
- **What exact decision does GenLayer make?**  
  The MILP matcher assigns each consumer to at most one provider (or none) to maximize total provider profit while respecting provider capacities, consumer budgets, and QoS requirements. The decision is the set of binary variables `x_{pc}` indicating which provider serves which consumer.

- **Why does that decision require judgment and neutral consensus?**  
  Matching involves trade‑offs: a provider may offer higher profit but lower QoS; a consumer may have budget constraints; biased weights or manipulated data could favor certain providers/consumers. Multi‑validator consensus ensures the input data (provider/consumer attributes) and solver settings are agreed upon, preventing collusion and guaranteeing a neutral optimum.

- **What on‑chain state change follows the decision?**  
  When integrated via an oracle/gatekeeper pattern, the matcher’s output (assignments, total profit) can be used to update on‑chain state: create matching records, escrow funds from consumers, release payments to providers upon proof of service, and apply penalties for QoS mismatches (if verifiable).

**Verification Section**
Validators can independently verify the optimizer’s output by:
1. Obtaining the exact input data used (e.g., signed JSON, IPFS hash, or on‑chain provider/consumer registries).
2. Using the same solver settings (time limit) and the bundled `genlayer_optimizer.mixed_integer` toolkit.
3. Re‑running the MILP to produce the same objective value and binary assignments.
4. Checking that the returned assignments satisfy all constraints (each consumer ≤1 provider, provider capacity not exceeded, QoS met when assigned, cost ≤ budget).
5. For deterministic MILP (with fixed settings), validators must agree exactly on the decision‑relevant fields (the binary variables `x_{pc}`) per the Equivalence Principle.

## 🔧 How It Works
1. **Formulate** as a Mixed‑Integer Linear Program:
   * Binary variable `x_{pc}` = 1 if provider `p` serves consumer `c`.
   * Maximize total profit `∑ profit[p] * x_{pc}`.
   * Subject to:
        - Each consumer ≤ 1 provider.
        - Provider capacity ≥ Σ demand[c] * x_{pc}.
        - Provider QoS ≥ consumer min QoS when assigned.
        - Total cost ≤ consumer budget.
2. **Solve** with NVIDIA cuOpt (GPU‑accelerated).
3. **Execute** on‑chain: record matchings, escrow payments, trigger compute jobs.

## 🚀 Usage (Off‑Chain Demo)

```bash
# From the project root:
python -m genlayer_compute_optimizer.mip_solver
```

Sample output:
```
GenLayer Compute Market Optimizer Example
==================================================

Result: MILP model formulated and ready for cuOpt solving.
Providers: 3
Consumers: 3
Binary variables (pairs): 9

Next steps for actual optimization:
1. Install NVIDIA cuOpt: https://docs.nvidia.com/cuopt/
2. The solver will return binary assignments var.getValue() == 1.0
3. Use results to dispatch compute jobs on GenLayer

Use case: AI compute marketplace on GenLayer where providers
offer GPU/TPU time and consumers purchase with QoS guarantees.
```

## 📡 GenLayer Integration
See `contract.py` for a stub showing:
- How to call the off‑chain optimizer (oracle/gatekeeper pattern).
- Where to record matchings and manage escrow on‑chain.
- Replace `call_offchain_optimizer` with a real invocation (e.g., via HTTP API or CLI).

## 🛠️ Dependencies
- Python ≥3.8
- `genlayer_optimizer` (your earlier toolkit) – accessible via sibling folder or install as package.
- NVIDIA cuOpt (required for actual solving) – https://docs.nvidia.com/cuopt/

## 📈 Potential Builder Reward Categories
| Category               | Description                                                            | Points |
|------------------------|------------------------------------------------------------------------|--------|
| Tooling                | Reusable MILP matcher for compute markets                              | High   |
| Reference Implementation| Working example with contract skeleton                                 | High   |
| Tutorial               | Blog/video showing how to deploy optimizer‑powered market on GenLayer  | Medium‑High |
| Community Help         | Assist others adapting optimizer to other markets (storage, bandwidth) | Medium |

## 📂 Repository Structure (if split later)
```
genlayer-compute-optimizer/
├─ mip_solver.py
├─ contract.py
├─ README.md
└─ (optional) tests/
```

## ✅ Next Steps
1. Install cuOpt to enable real solves.
2. Expose `ComputeMarketOptimizer.solve()` as a simple API (Flask/FastAPI) for oracle consumption.
3. Deploy the contract on GenLayer testnet (Bradbury) using `genlayer-py`.
4. Run a pilot market with testnet GEN tokens.

---

*Built as Contribution #2 in the 100‑contribution GenLayer builder journey.*