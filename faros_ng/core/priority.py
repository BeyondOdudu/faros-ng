"""Public-mode verification priority: where confirming the flare-duty split could change a decision.

For each flare site we ask: what share of its observed (satellite, annual-average) flaring would have to be
confirmed as *routine* for the most favourable generic recovery archetype in its inferred asset context to
reach break-even? This is a value-of-information statement about where verification money should go. It is
not an economic result for the site: no route is admitted and economics stay blocked in public mode.

Archetype costs are assumed (register G-xx). Users may override them; overridden values become `scenario`.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

from functools import lru_cache

import pandas as pd

from ..countries.ng import archetypes as A
from .confidence import mm3_per_year_to_mmscfd
from .economics import break_even_flow, npv_of

HIGH, MEDIUM, LOW, NOT_ASSESSED = "high", "medium", "low", "not_assessed"
COST_SENSITIVE = "cost_sensitive"
LEVELS = [HIGH, MEDIUM, COST_SENSITIVE, LOW, NOT_ASSESSED]
COST_SENSITIVE_MIN_RATIO = 0.7  # break-even capex within 30 % below the assumed capex
HIGH_MAX_FRACTION = 0.5  # break-even reached if half or less of the observed flaring is routine
PERSISTENCE_MIN = 0.6
COVERAGE_MIN = 0.6
NOTE = ("Verification priority, not an economic result. Uses generic archetypes with assumed costs; "
        "no route is admitted for any public site.")

Overrides = tuple  # tuple of (archetype_id, parameter, value); hashable for caching


def archetype_params(archetype_id: str, overrides: Overrides = ()) -> dict:
    p = A.params(archetype_id)
    for aid, k, v in overrides:
        if aid == archetype_id:
            p[k] = float(v)
    p["q_routine"] = p["fgr_capacity"] * 2
    return p


@lru_cache(maxsize=256)
def archetype_break_even(archetype_id: str, overrides: Overrides = ()) -> float | None:
    """Routine flow (MMscfd) at which the archetype's NPV = 0, or None if never reached within the package."""
    return break_even_flow(archetype_params(archetype_id, overrides), hi_factor=10.0)


def fill_flow(archetype_id: str, overrides: Overrides = ()) -> float:
    """Routine flow (MMscfd) that fills the package: the most it can usefully capture, divided by capture."""
    p = archetype_params(archetype_id, overrides)
    return min(p["fgr_capacity"], p["demand"] / p["conditioning_efficiency"]) / p["capture_efficiency"]


@lru_cache(maxsize=256)
def archetype_capex_threshold(archetype_id: str, overrides: Overrides = ()) -> float:
    """Highest all-in capex (MUSD) at which the package breaks even when fully used. NPV is linear in capex."""
    p = archetype_params(archetype_id, overrides)
    full = {**p, "q_routine": fill_flow(archetype_id, overrides) * 1.5}
    return p["capex"] + npv_of(full)


def evidence_for(overrides: Overrides) -> str:
    return "scenario" if overrides else A.EVIDENCE


def best_archetype(context: str, overrides: Overrides = ()) -> tuple[str | None, float | None]:
    """Most favourable archetype (lowest reachable break-even) for an inferred asset context."""
    best = (None, None)
    for aid, (ctx, _, _) in A.ARCHETYPES.items():
        if ctx != context:
            continue
        be = archetype_break_even(aid, overrides)
        if be is not None and (best[1] is None or be < best[1]):
            best = (aid, be)
    return best


def site_priority(volume_mm3: float | None, persistence: float | None, coverage: float, context: str,
                  overrides: Overrides = ()) -> dict:
    out = {"archetype": None, "break_even_mmscfd": None, "rate_mmscfd": None, "capex_threshold_musd": None,
           "required_routine_fraction": None, "priority": NOT_ASSESSED, "reason": "",
           "evidence": evidence_for(overrides)}
    if context not in {"deepwater", "shallow_water", "onshore"}:
        out["reason"] = "asset context unknown"
        return out
    if volume_mm3 is None or pd.isna(volume_mm3):
        out["reason"] = "no detection in the latest year (not_detected_during_valid_observation)"
        return out
    if coverage < COVERAGE_MIN:
        out["reason"] = f"coverage {coverage:.0%} below {COVERAGE_MIN:.0%}"
        return out
    aid, be = best_archetype(context, overrides)
    rate = mm3_per_year_to_mmscfd(float(volume_mm3))
    out.update(archetype=aid, break_even_mmscfd=be, rate_mmscfd=rate)
    if aid is None:
        # No archetype breaks even at assumed costs. If one would at a capex within 30 % of the assumption, and
        # the site could fill it, the verdict hinges on package cost rather than on the flare: say so.
        best = None
        for cid, (ctx, _, _) in A.ARCHETYPES.items():
            if ctx != context:
                continue
            thr, capex = archetype_capex_threshold(cid, overrides), archetype_params(cid, overrides)["capex"]
            if best is None or thr / capex > best[1] / best[2]:
                best = (cid, thr, capex)
        persistent = persistence is not None and not pd.isna(persistence) and persistence >= PERSISTENCE_MIN
        if best and best[1] > 0 and best[1] / best[2] >= COST_SENSITIVE_MIN_RATIO and persistent:
            cid, thr, capex = best
            need = fill_flow(cid, overrides)
            out.update(archetype=cid, capex_threshold_musd=thr, required_routine_fraction=need / rate)
            if rate >= need:
                out["priority"] = COST_SENSITIVE
                out["reason"] = (f"no generic package breaks even at assumed cost, but {cid} would if its all-in "
                                 f"capex is at most {thr:.1f} MUSD (assumed {capex:.1f}): verify cost before duty")
                return out
        out["priority"], out["reason"] = LOW, "no generic archetype reaches break-even in this context"
        return out
    frac = be / rate if rate > 0 else None
    out["required_routine_fraction"] = frac
    if persistence is None or pd.isna(persistence) or persistence < PERSISTENCE_MIN:
        out["priority"] = LOW
        out["reason"] = "intermittent: detected in fewer than 60% of valid years, so routine flow is unlikely"
    elif frac is None or frac > 1.0:
        out["priority"] = LOW
        out["reason"] = "even if all observed flaring were routine, the generic package would not break even"
    elif frac <= HIGH_MAX_FRACTION:
        out["priority"] = HIGH
        out["reason"] = f"break-even if at least {frac:.0%} of observed flaring is confirmed routine"
    else:
        out["priority"] = MEDIUM
        out["reason"] = f"break-even only if at least {frac:.0%} of observed flaring is confirmed routine"
    return out


def portfolio(latest: pd.DataFrame, pers: pd.DataFrame, context: pd.DataFrame,
              overrides: Overrides = ()) -> pd.DataFrame:
    """latest: one row per site for the chosen year (flare_site_id, value); pers: annual_persistence output;
    context: ng_site_context rows."""
    d = (context[["flare_site_id", "asset_context_inferred", "label_depth_conflict"]]
         .merge(latest[["flare_site_id", "value"]], on="flare_site_id", how="left")
         .merge(pers[["flare_site_id", "persistence", "coverage"]], on="flare_site_id", how="left"))
    rows = [site_priority(r.value, r.persistence, 0.0 if pd.isna(r.coverage) else r.coverage,
                          r.asset_context_inferred, overrides) for r in d.itertuples()]
    return pd.concat([d.reset_index(drop=True), pd.DataFrame(rows)], axis=1)


def archetype_table(overrides: Overrides = ()) -> pd.DataFrame:
    rows = []
    for aid, (ctx, label, _) in A.ARCHETYPES.items():
        p = archetype_params(aid, overrides)
        rows.append({"archetype": aid, "register": A.REGISTER_IDS[aid], "context": ctx, "route": label,
                     "capacity_mmscfd": p["fgr_capacity"], "demand_mmscfd": p["demand"], "capex_musd": p["capex"],
                     "opex_musd_yr": p["opex"], "fuel_value_usd_mmbtu": p["fuel_value"],
                     "break_even_mmscfd": archetype_break_even(aid, overrides),
                     "capex_threshold_musd": archetype_capex_threshold(aid, overrides),
                     "evidence": "scenario" if any(o[0] == aid for o in overrides) else A.EVIDENCE})
    return pd.DataFrame(rows)
