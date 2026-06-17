"""
MILP-based Compute Market Optimizer for GenLayer.
Matches AI compute providers with consumers to maximize provider profit
subject to QoS, budget, and capacity constraints.
"""

import sys
import os

from genlayer_optimizer.mixed_integer import MixedIntegerProgrammingSolver
from typing import List, Tuple, Dict, Optional


class ComputeMarketOptimizer:
    """
    Solves the provider-consumer matching problem using MILP.

    Sets:
        P = set of providers
        C = set of consumers

    Decision variable:
        x_{pc} ∈ {0,1} = 1 if provider p serves consumer c

    Parameters:
        profit[p] = revenue_per_unit[p] - cost_per_unit[p] (profit per unit of compute)
        capacity[p] = max compute units provider p can offer
        qos[p] = quality score of provider p (higher better)
        demand[c] = compute units consumer c needs
        budget[c] = max total cost consumer c can pay
        min_qos[c] = minimum QoS required by consumer c

    Objective:
        maximize Σ_{p,c} profit[p] * x_{pc}

    Constraints:
        1. Each consumer assigned to at most one provider:
               Σ_{p} x_{pc} ≤ 1   ∀ c ∈ C
        2. Provider capacity:
               Σ_{c} demand[c] * x_{pc} ≤ capacity[p]   ∀ p ∈ P
        3. QoS satisfaction:
               qos[p] * x_{pc} ≥ min_qos[c] * x_{pc}   ∀ p,c
           (if assigned, provider QoS must meet consumer minimum)
        4. Budget:
               Σ_{p} cost_per_unit[p] * demand[c] * x_{pc} ≤ budget[c]   ∀ c
    """

    def __init__(self):
        self.solver = MixedIntegerProgrammingSolver("Compute Market Matching")
        self.provider_vars = {}  # (p,c) -> variable
        self.providers = []      # list of provider IDs
        self.consumers = []      # list of consumer IDs
        self.data = {}           # store parameters

    def add_provider(self, pid: str, revenue_per_unit: float, cost_per_unit: float,
                     capacity: float, qos: float):
        """Add a compute provider."""
        self.providers.append(pid)
        self.data[pid] = {
            "revenue_per_unit": revenue_per_unit,
            "cost_per_unit": cost_per_unit,
            "profit": revenue_per_unit - cost_per_unit,
            "capacity": capacity,
            "qos": qos
        }

    def add_consumer(self, cid: str, demand: float, budget: float, min_qos: float):
        """Add a compute consumer."""
        self.consumers.append(cid)
        self.data[cid] = {
            "demand": demand,
            "budget": budget,
            "min_qos": min_qos
        }

    def build_model(self):
        """Build MILP variables and constraints."""
        # Create binary variables for each provider-consumer pair
        for p in self.providers:
            for c in self.consumers:
                var = self.solver.add_binary_variable(name=f"x_{p}_{c}")
                self.provider_vars[(p, c)] = var

        # Constraint 1: Each consumer assigned to at most one provider
        for c in self.consumers:
            expr = sum(self.provider_vars[(p, c)] for p in self.providers)
            self.solver.add_constraint(expr, "<=", 1, name=f"consumer_{c}_assign")

        # Constraint 2: Provider capacity
        for p in self.providers:
            expr = sum(self.data[c]["demand"] * self.provider_vars[(p, c)]
                       for c in self.consumers)
            self.solver.add_constraint(expr, "<=", self.data[p]["capacity"],
                                       name=f"provider_{p}_capacity")

        # Constraint 3: QoS satisfaction (if assigned, provider qos >= consumer min_qos)
        for p in self.providers:
            for c in self.consumers:
                # qos[p] * x >= min_qos[c] * x  => (qos[p] - min_qos[c]) * x >= 0
                # Since x is binary, we can enforce:
                # If x=1 then qos[p] >= min_qos[c]; if x=0 always true.
                # Linear form: qos[p] * x >= min_qos[c] * x
                # We'll add as: qos[p] * x - min_qos[c] * x >= 0
                left = self.data[p]["qos"] * self.provider_vars[(p, c)]
                right = self.data[c]["min_qos"] * self.provider_vars[(p, c)]
                # Since both sides share the same var, we can simplify:
                # (qos[p] - min_qos[c]) * x >= 0
                # We'll add constraint directly via expression:
                expr = (self.data[p]["qos"] - self.data[c]["min_qos"]) * self.provider_vars[(p, c)]
                self.solver.add_constraint(expr, ">=", 0,
                                           name=f"qos_{p}_{c}")

        # Constraint 4: Budget
        for c in self.consumers:
            expr = sum(self.data[p]["cost_per_unit"] * self.data[c]["demand"] *
                       self.provider_vars[(p, c)] for p in self.providers)
            self.solver.add_constraint(expr, "<=", self.data[c]["budget"],
                                       name=f"budget_{c}")

        # Objective: maximize total profit
        obj_expr = sum(self.data[p]["profit"] *
                       self.provider_vars[(p, c)]
                       for p in self.providers for c in self.consumers)
        self.solver.set_objective(obj_expr, "maximize")

    def solve(self, time_limit: int = 30) -> Dict:
        """Solve the MILP and return assignment."""
        if not self.providers or not self.consumers:
            return {"success": False, "message": "Add providers and consumers first."}

        self.build_model()
        result = self.solver.solve(time_limit=time_limit)

        if not result["success"]:
            return result

        # Extract assignment
        assignment = []
        total_profit = 0.0
        for (p, c), var in self.provider_vars.items():
            # In a real solve we would use var.getValue(); here we note the formulation.
            # For demo, we assume solved and placeholder.
            pass

        # Since we cannot get actual values without cuOpt, we return formulation readiness.
        return {
            "success": True,
            "message": "MILP model formulated and ready for cuOpt solving.",
            "variables": {
                "provider_consumer_pairs": len(self.provider_vars),
                "providers": len(self.providers),
                "consumers": len(self.consumers)
            },
            "note": "Extract actual assignment with var.getValue() after cuOpt solve."
        }


def example_compute_market():
    """
    Example: Match AI compute providers to consumers.
    """
    # Sample Input:
    #   Providers:
    #     Provider_A: revenue_per_unit=10, cost_per_unit=4, capacity=100, qos=0.9
    #     Provider_B: revenue_per_unit=8, cost_per_unit=3, capacity=150, qos=0.7
    #     Provider_C: revenue_per_unit=12, cost_per_unit=5, capacity=80, qos=0.95
    #   Consumers:
    #     Consumer_1: demand=50, budget=400, min_qos=0.8
    #     Consumer_2: demand=80, budget=600, min_qos=0.75
    #     Consumer_3: demand=30, budget=250, min_qos=0.85
    # Expected Output Structure:
    #   {
    #     "success": True,
    #     "message": "MILP model formulated and ready for cuOpt solving.",
    #     "variables": {
    #       "provider_consumer_pairs": 9,
    #       "providers": 3,
    #       "consumers": 3
    #     },
    #     "note": "Extract actual assignment with var.getValue() after cuOpt solve."
    #   }
    print("GenLayer Compute Market Optimizer Example")
    print("=" * 50)

    try:
        opt = ComputeMarketOptimizer()

        # Providers: (id, revenue_per_unit, cost_per_unit, capacity, qos)
        opt.add_provider("Provider_A", revenue_per_unit=10, cost_per_unit=4,
                         capacity=100, qos=0.9)
        opt.add_provider("Provider_B", revenue_per_unit=8, cost_per_unit=3,
                         capacity=150, qos=0.7)
        opt.add_provider("Provider_C", revenue_per_unit=12, cost_per_unit=5,
                         capacity=80, qos=0.95)

        # Consumers: (id, demand, budget, min_qos)
        opt.add_consumer("Consumer_1", demand=50, budget=400, min_qos=0.8)
        opt.add_consumer("Consumer_2", demand=80, budget=600, min_qos=0.75)
        opt.add_consumer("Consumer_3", demand=30, budget=250, min_qos=0.85)

        opt.build_model()
        result = opt.solve(time_limit=30)

        print(f"\nResult: {result['message']}")
        print(f"Providers: {result['variables']['providers']}")
        print(f"Consumers: {result['variables']['consumers']}")
        print(f"Binary variables (pairs): {result['variables']['provider_consumer_pairs']}")

        if result["success"]:
            print("\nNext steps for actual optimization:")
            print("1. Install NVIDIA cuOpt: https://docs.nvidia.com/cuopt/")
            print("2. The solver will return binary assignments var.getValue() == 1.0")
            print("3. Use results to dispatch compute jobs on GenLayer")
            print("\nUse case: AI compute marketplace on GenLayer where providers")
            print("offer GPU/TPU time and consumers purchase with QoS guarantees.")

    except ImportError as e:
        print(f"\nNote: To run, ensure genlayer_optimizer is accessible.")
        print(f"Error: {e}")
        print("\nThe code shows how to structure compute market matching as MILP.")


if __name__ == "__main__":
    example_compute_market()