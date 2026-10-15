"""Small LP allocating captured gas between admitted routes that share a constraint.

Only used when two or more admitted routes compete. A residual safe-disposal
variable (gas returned to flare) is always present so the problem is never
infeasible and nothing is silently forced into a route.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations


def allocate(routes: list[dict], q_available: float) -> dict:
    """routes: [{"route": id, "max_mmscfd": cap, "unit_value": USD per MMscf captured}]."""
    try:
        import pulp

        prob = pulp.LpProblem("faros_allocation", pulp.LpMaximize)
        x = {r["route"]: pulp.LpVariable(f"x_{r['route']}", 0, r["max_mmscfd"]) for r in routes}
        residual = pulp.LpVariable("residual_safe_disposal", 0)
        prob += pulp.lpSum(r["unit_value"] * x[r["route"]] for r in routes)
        prob += pulp.lpSum(x.values()) + residual == q_available, "shared_captured_gas"
        prob.solve(pulp.PULP_CBC_CMD(msg=0))
        status = pulp.LpStatus[prob.status]
        if status != "Optimal":
            raise RuntimeError(status)
        alloc = {k: v.value() or 0.0 for k, v in x.items()}
        return {"solver": "pulp_cbc", "allocation_mmscfd": alloc,
                "residual_safe_disposal_mmscfd": residual.value() or 0.0}
    except Exception as exc:  # solver unavailable: exact greedy for a single shared constraint
        left = q_available
        alloc = {}
        for r in sorted(routes, key=lambda r: r["unit_value"], reverse=True):
            take = min(r["max_mmscfd"], left) if r["unit_value"] > 0 else 0.0
            alloc[r["route"]] = take
            left -= take
        return {"solver": f"greedy_fallback ({exc.__class__.__name__})", "allocation_mmscfd": alloc,
                "residual_safe_disposal_mmscfd": left}
