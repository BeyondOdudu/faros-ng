"""Monte Carlo screening economics: SYNTHETIC_DEMONSTRATION mode only.

Distributions are triangular (min, mode = base, max) built from each input's
stress range. Correlations are applied with a Gaussian copula. The seed is fixed
so results are reproducible. All outputs are evidence class `synthetic`.
Petroleum convention: P90 = value exceeded with 90 % probability (the 10th
percentile, "low"); P10 = the 90th percentile ("high").

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

import math

import numpy as np

from .economics import npv_of
from .evidence import ModeViolation, OperatingMode

SEED = 20261104
N_DEFAULT = 4000

# Inputs held fixed in the simulation (policy choices, not uncertainties).
FIXED = {"discount_rate", "life_years"}

# Documented rank-style correlations between inputs (Gaussian copula).
CORRELATIONS = {
    ("capex", "opex"): 0.5,  # larger packages cost more to run
    ("capture_efficiency", "availability"): 0.3,  # better-engineered systems do both
    ("q_routine", "fuel_value"): 0.0,  # independent by assumption
}


def _phi(z: np.ndarray) -> np.ndarray:
    erf = np.vectorize(math.erf)
    return 0.5 * (1.0 + erf(z / math.sqrt(2.0)))


def _tri_ppf(u: np.ndarray, a: float, c: float, b: float) -> np.ndarray:
    if b <= a:
        return np.full_like(u, c)
    c = min(max(c, a), b)
    fc = (c - a) / (b - a)
    left = a + np.sqrt(u * (b - a) * (c - a))
    right = b - np.sqrt((1 - u) * (b - a) * (b - c))
    return np.where(u < fc, left, right)


def distributions(p: dict, ranges: dict[str, tuple[float, float]]) -> dict[str, tuple[float, float, float]]:
    out = {}
    for k, (adv, fav) in ranges.items():
        if k in FIXED:
            continue
        lo, hi = sorted((adv, fav))
        out[k] = (lo, p[k], hi)
    return out


def _corr_matrix(names: list[str]) -> np.ndarray:
    m = np.eye(len(names))
    idx = {n: i for i, n in enumerate(names)}
    for (a, b), r in CORRELATIONS.items():
        if a in idx and b in idx:
            m[idx[a], idx[b]] = m[idx[b], idx[a]] = r
    return m


def run(mode: OperatingMode, p: dict, ranges: dict[str, tuple[float, float]], n: int = N_DEFAULT,
        seed: int = SEED) -> dict:
    if OperatingMode(mode) != OperatingMode.SYNTHETIC_DEMONSTRATION:
        raise ModeViolation("Monte Carlo runs only in SYNTHETIC_DEMONSTRATION mode")
    dists = distributions(p, ranges)
    names = list(dists)
    if not names:
        raise ValueError("no uncertain inputs with ranges")
    rng = np.random.default_rng(seed)
    corr = _corr_matrix(names)
    z = rng.standard_normal((n, len(names))) @ np.linalg.cholesky(corr).T
    u = np.clip(_phi(z), 1e-12, 1 - 1e-12)
    samples = {k: _tri_ppf(u[:, i], *dists[k]) for i, k in enumerate(names)}
    npvs = np.array([npv_of({**p, **{k: float(samples[k][j]) for k in names}}) for j in range(n)])

    mean = float(npvs.mean())
    evpi = float(np.maximum(npvs, 0).mean() - max(mean, 0.0))
    evppi = {}
    for k in names:
        order = np.argsort(samples[k])
        bins = np.array_split(npvs[order], 20)
        evppi[k] = max(0.0, float(np.mean([max(b.mean(), 0.0) for b in bins]) - max(mean, 0.0)))
    return {
        "n": n,
        "seed": seed,
        "evidence": "synthetic",
        "distributions": {k: {"type": "triangular", "min": a, "mode": c, "max": b} for k, (a, c, b) in dists.items()},
        "correlations": {f"{a}~{b}": r for (a, b), r in CORRELATIONS.items() if a in dists and b in dists},
        "npv_musd": npvs.tolist(),
        "p_npv_negative": float((npvs < 0).mean()),
        "p90_low": float(np.percentile(npvs, 10)),
        "p50_base": float(np.percentile(npvs, 50)),
        "p10_high": float(np.percentile(npvs, 90)),
        "mean": mean,
        "evpi_musd": evpi,
        "evppi_musd": dict(sorted(evppi.items(), key=lambda kv: -kv[1])),
        "note": ("Synthetic demonstration. Distributions and correlations are documented assumptions, "
                 "not measured uncertainty. EVPI/EVPPI: the most a decision-maker should pay to remove "
                 "that uncertainty before the invest / do-not-invest choice."),
    }
