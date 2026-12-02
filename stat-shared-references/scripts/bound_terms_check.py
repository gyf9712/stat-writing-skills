#!/usr/bin/env python3
"""Term-level bound checker for theory-simulation (mechanical half of Step 1C').

A slope says a bound has the right shape. This tool asks the sharper questions for a
bound  LHS <= factor * AGG(T_1, ..., T_K)  (AGG = sum or max) on a grid of cells:

  envelope        LHS upper limit stays below RHS at every cell (simultaneous level).
  reconcile       RHS equals factor * AGG(analytic terms); LHS equals AGG(measured
                  components) within MCSE, so the terms really decompose the bound.
  term ratio      measured_k / analytic_k: level (ratio near 1 for 'attained' terms) and
                  form (no drift of the ratio in any path variable).
  exponents       weighted regression of log(measured_k) on log of every path variable,
                  compared with the claimed exponents.
  shares          exercised (share >= min_share somewhere) and isolated (dominance ratio
                  >= isolation_ratio somewhere, or isolation declared by design).
  exceedance      P(LHS > RHS_delta) <= delta with Clopper-Pearson limits.
  match_level     the mechanical level reached against the required level.

Decision rule (applies to every comparison). PASS means the whole confidence interval lies
inside a PRE-DECLARED tolerance band (equivalence logic). FAIL means the interval lies
entirely outside the band, or a violation is shown (lower limit above the bound). Anything
in between is WARN: the data cannot decide at this precision (reason code `precision`).
Failing to certify is never reported as a violation, and low precision never passes.

It assigns CHECK results (PASS / FAIL / WARN / NOT_CHECKED / NOT_APPLICABLE), never a
ledger state. A ledger state is a judgment over all adequacy dimensions. A mechanical PASS
is a statement about the grid and is not a proof. Intervals treat each cell's MCSE as
known and inflate by the Birge ratio; for a final claim, confirm with replicate-level
bootstrap.

Pure Python, no dependencies. Reuses the special functions in stat_consistency.py.

Usage
-----
    bound_terms_check.py --selftest
    bound_terms_check.py --spec SPEC.json [--markdown] [--out report.json]

Exit codes: 0 no FAIL and match level reached; 1 at least one FAIL; 3 no FAIL but the
required match level was not reached; 2 invocation/spec error.

SPEC.json (paths relative to the spec file)
-------------------------------------------
{
  "csv": "cells.csv", "params": ["n", "d"],
  "alpha": 0.05,                 # per diagnostic: cells (envelope, upper, exceedance) and
                                 # coordinates (drift, exponents) are Bonferroni-split WITHIN a
                                 # diagnostic; there is no adjustment across diagnostics
  "required_level": "TL",        # E (single explicit inequality) | TL (explicit multi-term bound)
  "aggregator": "sum",           # sum | max
  "rhs_factor": 1.2,             # RHS = rhs_factor * AGG(analytic terms); default 1
  "tolerances": {"ratio": 0.10,   # ratio must lie in [1/(1+r), 1+r]
                   "slope": 0.10, "exponent": 0.15, "reconcile": 1e-6},
  "min_share": 0.05, "isolation_ratio": 10,
  "fit_min": {"n": 400},         # optional: fit term diagnostics on cells with n >= 400
  "envelope": {"lhs": "mse", "lhs_mcse": "mse_mcse", "rhs": "bound"},
  "lhs_additive": true,          # LHS == AGG(measured components); false if cross terms exist
  "lhs_identity": true,          # exact additive split on shared replicates (sum only), OR
  "lhs_diff_mcse": "diff_mcse",  # column: replicate-level MCSE of LHS - AGG(components)
  "terms": [                     # names unique, [A-Za-z0-9_-]+. Analytic error is treated as
                                 # independent of the measured error (no covariance support).
    {"name": "variance", "analytic": "T1", "analytic_exact": true,   # or "analytic_mcse": col
     "measured": "var", "measured_mcse": "var_mcse",
     "claim": "attained",        # attained | upper
     "constant": "explicit",     # explicit | implicit  (implicit constants are only estimated)
     "isolated_by": "regime",    # regime | component | switch-off | none
     "exponents": {"n": -1, "d": 1}}
  ],
  "exceedance": {"count": "exc", "B": "B", "delta": 0.05}
}
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stat_consistency as sc  # noqa: E402

SCRIPT_VERSION = "2.0.0"

PASS, FAIL, WARN, NOT_CHECKED, NA = "PASS", "FAIL", "WARN", "NOT_CHECKED", "NOT_APPLICABLE"
_RANK = {PASS: 0, NA: 0, WARN: 1, NOT_CHECKED: 1, FAIL: 2}


# ---------------------------------------------------------------------------
# Numerical helpers
# ---------------------------------------------------------------------------

def t_quantile_two_sided(alpha: float, df: float) -> float:
    """t with P(|T| > t) = alpha, by bisection on stat_consistency.p_from_t."""
    lo, hi = 0.0, 1.0
    while sc.p_from_t(hi, df) > alpha and hi < 1e8:
        hi *= 2
    for _ in range(100):
        mid = (lo + hi) / 2
        if sc.p_from_t(mid, df) > alpha:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def z_one_sided(alpha: float) -> float:
    """z with P(Z > z) = alpha."""
    lo, hi = 0.0, 12.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if sc.p_from_z(mid) / 2 > alpha:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def cp_upper(x: int, b: int, alpha: float) -> float:
    """Clopper-Pearson one-sided upper limit: P(Bin(b,u) <= x) = alpha."""
    if x >= b:
        return 1.0
    lo, hi = x / b, 1.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if sc.betai(b - x, x + 1, 1 - mid) > alpha:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def cp_lower(x: int, b: int, alpha: float) -> float:
    """Clopper-Pearson one-sided lower limit: P(Bin(b,l) >= x) = alpha."""
    if x <= 0:
        return 0.0
    lo, hi = 0.0, x / b
    for _ in range(100):
        mid = (lo + hi) / 2
        if sc.betai(x, b - x + 1, mid) > alpha:       # P(Bin >= x | mid)
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def _solve(a, b):
    """Gauss-Jordan solve and inverse; raises ValueError on a (near-)singular design."""
    n = len(a)
    scale = max(abs(a[i][i]) for i in range(n)) or 1.0
    m = [row[:] + [1.0 if i == j else 0.0 for j in range(n)] + [b[i]] for i, row in enumerate(a)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(m[r][c]))
        if abs(m[piv][c]) < 1e-10 * scale:
            raise ValueError("singular or collinear design")
        m[c], m[piv] = m[piv], m[c]
        pv = m[c][c]
        m[c] = [v / pv for v in m[c]]
        for r in range(n):
            if r != c and m[r][c] != 0.0:
                f = m[r][c]
                m[r] = [v - f * w for v, w in zip(m[r], m[c])]
    return [m[i][-1] for i in range(n)], [row[n:2 * n] for row in m]


def wls(cols, y, se):
    """Weighted least squares with known-se weights; covariance inflated by max(1, chi2_red).

    Returns beta, covariance, df, chi2_red (reduced chi-square), rss. The Birge ratio is
    sqrt(chi2_red); the covariance scales with chi2_red and is never narrowed.
    Raises ValueError for a singular design.
    """
    k, n = len(cols), len(y)
    w = [1.0 / (s * s) for s in se]
    xtx = [[sum(w[i] * cols[a][i] * cols[b][i] for i in range(n)) for b in range(k)] for a in range(k)]
    xty = [sum(w[i] * cols[a][i] * y[i] for i in range(n)) for a in range(k)]
    beta, inv = _solve(xtx, xty)
    rss = sum(w[i] * (y[i] - sum(beta[a] * cols[a][i] for a in range(k))) ** 2 for i in range(n))
    df = n - k
    chi2_red = rss / df if df > 0 else 1.0
    scale = max(1.0, chi2_red)
    return beta, [[inv[a][b] * scale for b in range(k)] for a in range(k)], df, chi2_red, rss


def wls_two_stage(cols, y, mcse, base, a_rel):
    """WLS of y = log(measured) - base with se(log measured) = mcse / reference.

    Weights built from the OBSERVED value are correlated with its noise and bias the fit
    when relative MCSE is large; iterating them oscillates. So: stage 1 is an unweighted fit
    (no weights, no feedback); stage 2 fixes the reference at stage-1 fitted values and fits
    once. `a_rel` is the analytic term's relative error per cell (zeros if not applicable).
    """
    k, n = len(cols), len(y)
    b0, _, _, _, _ = wls(cols, y, [1.0] * n)
    ref = [math.exp(max(-200.0, min(200.0, sum(b0[a] * cols[a][i] for a in range(k)) + base[i])))
           for i in range(n)]
    se = [math.sqrt((m / r) ** 2 + ar ** 2) for m, r, ar in zip(mcse, ref, a_rel)]
    return wls(cols, y, se)


def _equiv(lo: float, hi: float, target: float, tol: float) -> str:
    """Equivalence decision for an interval against target +/- tol."""
    if target - tol <= lo and hi <= target + tol:
        return PASS
    if hi < target - tol or lo > target + tol:
        return FAIL
    return WARN


def _worst(statuses):
    return max(statuses, key=lambda s: _RANK[s]) if statuses else NA


def _r(cid, status, detail, **numbers):
    return {"id": cid, "status": status, "detail": detail, "numbers": numbers}


def _t(name, kind, status, detail, **numbers):
    d = _r(f"{name}.{kind}", status, detail, **numbers)
    d["term"], d["kind"] = name, kind
    return d


def _col(rows, name):
    try:
        return [float(r[name]) for r in rows]
    except KeyError:
        raise SystemExit(f"spec error: column '{name}' not in CSV")
    except ValueError as e:
        raise SystemExit(f"spec error: non-numeric value in column '{name}': {e}")


def _agg(vals, how):
    return max(vals) if how == "max" else sum(vals)


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------

def check_envelope(rows, spec):
    env = spec.get("envelope")
    if not env:
        return [_r("envelope", NOT_CHECKED, "no envelope block: the inequality itself was not "
                   "checked, so no match level above T can be reached")]
    lhs, mc, rhs = _col(rows, env["lhs"]), _col(rows, env["lhs_mcse"]), _col(rows, env["rhs"])
    n = len(rows)
    z = z_one_sided(spec.get("alpha", 0.05) / n)          # simultaneous over cells
    shown, uncertified, ratios = [], [], []
    for i, (l, m, r) in enumerate(zip(lhs, mc, rhs)):
        ratios.append(l / r if r else float("inf"))
        if l - z * m > r:
            shown.append({"cell": i, "lhs": l, "lower": l - z * m, "rhs": r})
        elif l + z * m > r:
            uncertified.append({"cell": i, "lhs": l, "upper": l + z * m, "rhs": r})
    rs = sorted(ratios)
    nums = {"cells": n, "tightness_min": rs[0], "tightness_median": rs[n // 2],
            "tightness_max": rs[-1], "violations_shown": shown, "not_certified": uncertified}
    out = []
    if shown:
        out.append(_r("envelope", FAIL, f"inequality violated beyond MC error at {len(shown)} of "
                      f"{n} cells (lower limit above RHS). Run the CONTRADICTED protocol and check "
                      "the strictness of the stated condition before concluding anything about "
                      "the theorem", **nums))
    elif uncertified:
        out.append(_r("envelope", WARN, f"{len(uncertified)} of {n} cells: upper limit above RHS "
                      "but no violation shown; precision too low to certify (reason code: "
                      "precision)", **nums))
    else:
        out.append(_r("envelope", PASS, f"LHS upper limit <= RHS at all {n} cells; this supports "
                      "the inequality, not the individual terms", **nums))
    if rs[-1] < 1e-2:
        out.append(_r("envelope.tightness", WARN, "max LHS/RHS < 0.01: the bound holds but is "
                      "uninformative and cannot support term-level matching"))
    return out


def check_reconcile(rows, spec):
    terms = spec.get("terms", [])
    how = spec.get("aggregator", "sum")
    tol = spec.get("tolerances", {}).get("reconcile", 1e-6)
    out = []
    env = spec.get("envelope")
    if env and terms:
        rhs = _col(rows, env["rhs"])
        fac = spec.get("rhs_factor", 1.0)
        ana = {t["name"]: _col(rows, t["analytic"]) for t in terms}
        bad = [i for i in range(len(rows))
               if abs(rhs[i] - fac * _agg([ana[k][i] for k in ana], how)) > tol * max(abs(rhs[i]), 1e-300)]
        out.append(_r("reconcile.rhs", FAIL if bad else PASS,
                      (f"RHS != {fac} * {how}(analytic terms) at {len(bad)} cells: the listed terms "
                       "are not the stated bound" if bad else
                       f"RHS equals {fac} * {how}(analytic terms) at every cell"), cells=bad[:10]))
    else:
        out.append(_r("reconcile.rhs", NOT_CHECKED, "needs an envelope block and at least one term"))
    if env and terms and spec.get("lhs_additive", True):
        lhs = _col(rows, env["lhs"])
        how_ = how
        meas = {t["name"]: _col(rows, t["measured"]) for t in terms}
        if spec.get("lhs_diff_mcse"):
            # MCSE of (LHS - AGG(components)) computed from replicate-level data by the author:
            # LHS and components come from the same replicates and are strongly correlated, so
            # sqrt(sum of squared MCSEs) would be wrong. For 'max' this needs bootstrap anyway.
            dm = _col(rows, spec["lhs_diff_mcse"])
            bad = [{"cell": i, "lhs": lhs[i]} for i in range(len(rows))
                   if abs(lhs[i] - _agg([meas[k][i] for k in meas], how_)) > 3 * dm[i] + 1e-9 * abs(lhs[i])]
            basis = "replicate-level MCSE of the difference"
        elif spec.get("lhs_identity"):
            # LHS is computed on the same replicates by an exact algebraic split (sum only)
            if how_ != "sum":
                return out + [_r("reconcile.lhs", NOT_CHECKED,
                                 "lhs_identity is valid for an exact additive split only; for 'max' "
                                 "supply lhs_diff_mcse")]
            bad = [{"cell": i, "lhs": lhs[i]} for i in range(len(rows))
                   if abs(lhs[i] - sum(meas[k][i] for k in meas)) > tol * max(abs(lhs[i]), 1e-300)]
            basis = "exact identity on shared replicates"
        else:
            return out + [_r("reconcile.lhs", NOT_CHECKED,
                             "LHS reconciliation needs lhs_identity (exact additive split on the "
                             "same replicates) or lhs_diff_mcse (replicate-level MCSE of the "
                             "difference); independent-sum MCSE is not valid for correlated "
                             "components, so it is not used")]
        out.append(_r("reconcile.lhs", WARN if bad else PASS,
                      (f"LHS != {how_}(measured components) at {len(bad)} cells ({basis}): components "
                       "overlap, omit a piece, or cross terms exist (set lhs_additive false and "
                       "measure the cross term as its own component)" if bad else
                       f"measured components reconstruct the LHS at every cell ({basis})"),
                      cells=bad[:10]))
    else:
        out.append(_r("reconcile.lhs", NA if not spec.get("lhs_additive", True) else NOT_CHECKED,
                      "LHS reconciliation not requested or no envelope; a term-level claim "
                      "(TL) cannot be reached without it"))
    return out


def check_term(rows, spec, term):
    name, params = term["name"], list(spec["params"])
    alpha = spec.get("alpha", 0.05)
    tols = spec.get("tolerances", {})
    rtol, stol, etol = tols.get("ratio", 0.10), tols.get("slope", 0.10), tols.get("exponent", 0.15)
    fit_min = spec.get("fit_min", {})
    keep = [i for i, r in enumerate(rows) if all(float(r[p]) >= v for p, v in fit_min.items())]
    sub = [rows[i] for i in keep]
    n = len(sub)
    out = []
    if fit_min:
        out.append(_t(name, "fit_window", PASS if n else NOT_CHECKED,
                      f"term diagnostics use {n} of {len(rows)} cells (fit_min={fit_min}); "
                      "excluded cells are reported, not hidden", excluded=len(rows) - n))
    meas, mse, ana = _col(sub, term["measured"]), _col(sub, term["measured_mcse"]), _col(sub, term["analytic"])
    if any(m <= 0 for m in meas) or any(a <= 0 for a in ana):
        return out + [_t(name, "positivity", FAIL, "measured and analytic term values must be positive")]

    # analytic uncertainty
    a_mse = None
    if term.get("analytic_mcse"):
        a_mse = _col(sub, term["analytic_mcse"])
        out.append(_t(name, "analytic", PASS, "analytic term's own error included via analytic_mcse "
                      "(assumed independent of the measured error)"))
    elif term.get("analytic_exact"):
        out.append(_t(name, "analytic", PASS, "analytic term declared exact"))
    else:
        out.append(_t(name, "analytic", WARN, "analytic term's own error is not declared "
                      "(analytic_exact or analytic_mcse): ratio intervals ignore it, so TL "
                      "cannot pass"))
    a_rel = [(a_mse[i] / ana[i]) if a_mse else 0.0 for i in range(n)]

    # usable path variables (a constant variable cannot be fitted)
    logs_all = {p: [math.log(float(r[p])) for r in sub] for p in params}
    fit_params = [p for p in params if n and max(logs_all[p]) - min(logs_all[p]) > 1e-9]
    dropped = [p for p in params if p not in fit_params]
    k = 1 + len(fit_params)
    if n - k < 1 or not fit_params:
        return out + [_t(name, "grid", NOT_CHECKED,
                         f"{n} cells cannot fit {k} coefficients with a residual degree of freedom "
                         "(reason code: grid)")]
    means = {p: sum(logs_all[p]) / n for p in fit_params}
    tq_c = t_quantile_two_sided(alpha / max(1, len(fit_params)), n - k)   # simultaneous slopes
    tq_i = t_quantile_two_sided(alpha, n - k)

    try:
        ratio_y = [math.log(m / a) for m, a in zip(meas, ana)]
        cols = [[1.0] * n] + [[logs_all[p][i] - means[p] for i in range(n)] for p in fit_params]
        log_ana = [math.log(a) for a in ana]
        beta, cov, df, chi2r, rss = wls_two_stage(cols, ratio_y, mse, log_ana, a_rel)
        y2 = [math.log(m) for m in meas]
        cols2 = [[1.0] * n] + [logs_all[p] for p in fit_params]
        b2, c2, df2, chi2r2, rss2 = wls_two_stage(cols2, y2, mse, [0.0] * n, [0.0] * n)
    except ValueError as e:
        return out + [_t(name, "grid", NOT_CHECKED,
                         f"design is degenerate ({e}); path variables are collinear on this grid "
                         "(reason code: grid)")]

    # lack of fit is reported on its own and is never absorbed silently
    p_fit = sc.p_from_chi2(rss, df) if df > 0 else 1.0
    out.append(_t(name, "fit", WARN if p_fit < 0.01 else PASS,
                  ("residual scatter of the log ratio exceeds the stated MCSE (lack of fit, "
                   f"reduced chi-square {chi2r:.2f}); the intervals below are inflated, so a PASS is less "
                   "credible and the term's form should be re-examined" if p_fit < 0.01 else
                   "residual scatter consistent with stated MCSE"), reduced_chi2=chi2r, p_lack_of_fit=p_fit))

    # form: drift of the ratio in each path variable (equivalence to 0 within slope tolerance)
    drift, st = {}, []
    for j, p in enumerate(fit_params, start=1):
        half = tq_c * math.sqrt(cov[j][j])
        drift[p] = {"est": beta[j], "lo": beta[j] - half, "hi": beta[j] + half}
        st.append(_equiv(beta[j] - half, beta[j] + half, 0.0, stol))
    status = _worst(st)
    bad = [p for p, s in zip(fit_params, st) if s != PASS]
    out.append(_t(name, "form", status,
                  {PASS: f"ratio measured/analytic shows no drift beyond +/-{stol} in any path variable",
                   WARN: "drift not excluded at this precision for " + ", ".join(bad) +
                         " (reason code: precision)",
                   FAIL: "ratio drifts beyond tolerance with " + ", ".join(bad) +
                         ": dependence on that variable is not the stated one"}[status],
                  drift_slopes=drift, dropped_constant_params=dropped))

    # level: grid-centre ratio against 1 within the ratio tolerance (equivalence)
    half0 = tq_i * math.sqrt(cov[0][0])
    lo_c, hi_c = beta[0] - half0, beta[0] + half0
    centre = {"est": math.exp(beta[0]), "lo": math.exp(lo_c), "hi": math.exp(hi_c)}
    claim, const = term.get("claim", "attained"), term.get("constant", "explicit")
    band = math.log(1 + rtol)
    if const == "implicit":
        out.append(_t(name, "constant", WARN,
                      f"implicit constant ESTIMATED at {centre['est']:.4g} "
                      f"[{centre['lo']:.4g}, {centre['hi']:.4g}] at the grid centre. An estimate, "
                      "never a verification; check stability across path variables (form) and "
                      "DGP families", centre_ratio=centre))
    elif claim == "attained":
        s = _equiv(lo_c, hi_c, 0.0, band)
        out.append(_t(name, "constant", s,
                      {PASS: f"grid-centre ratio interval within a factor 1+{rtol:g} of 1",
                       WARN: f"ratio {centre['est']:.4g} [{centre['lo']:.4g}, {centre['hi']:.4g}] not "
                             f"decidable against a factor 1+{rtol:g} of 1 (reason code: precision)",
                       FAIL: f"ratio {centre['est']:.4g} [{centre['lo']:.4g}, {centre['hi']:.4g}] "
                             f"entirely outside a factor 1+{rtol:g} of 1: constant or form is off"}[s],
                      centre_ratio=centre))
    else:    # explicit upper-bound term: ratio must stay below 1 (simultaneous one-sided)
        z = z_one_sided(alpha / n)
        sd = [math.sqrt(mse[i] ** 2 + (a_mse[i] ** 2 if a_mse else 0.0)) for i in range(n)]
        shown = [i for i in range(n) if meas[i] - z * sd[i] > ana[i]]
        unc = [i for i in range(n) if i not in shown and meas[i] + z * sd[i] > ana[i]]
        med = sorted(m / a for m, a in zip(meas, ana))[n // 2]
        s = FAIL if shown else (WARN if unc else PASS)
        out.append(_t(name, "upper", s,
                      {FAIL: f"{len(shown)} cells exceed the stated upper term beyond MC error",
                       WARN: f"{len(unc)} cells cannot be certified below the stated term "
                             "(reason code: precision)",
                       PASS: f"measured term stays below its stated value at every fitted cell; "
                             f"median ratio {med:.3g} (empirical tightness)"}[s]))

    # exponent vector (equivalence to the claimed exponent within the exponent tolerance)
    claimed = term.get("exponents")
    if claimed:
        miss = [p for p in claimed if p in dropped]
        res, st2 = {}, []
        tq_e = t_quantile_two_sided(alpha / max(1, sum(p in claimed for p in fit_params)), n - k)
        for j, p in enumerate(fit_params, start=1):
            if p not in claimed:
                continue
            half = tq_e * math.sqrt(c2[j][j])
            res[p] = {"est": b2[j], "lo": b2[j] - half, "hi": b2[j] + half, "claimed": claimed[p]}
            st2.append((p, _equiv(b2[j] - half, b2[j] + half, claimed[p], etol)))
        s2 = _worst([s for _, s in st2])
        if miss:
            out.append(_t(name, "exponents", NOT_CHECKED,
                          "claimed exponent on a path variable that does not vary on this grid: "
                          + ", ".join(miss) + " (reason code: grid)", exponents=res))
        else:
            badp = [p for p, s in st2 if s != PASS]
            out.append(_t(name, "exponents", s2,
                          {PASS: f"all claimed exponents inside their intervals and intervals inside "
                                 f"claimed +/-{etol}",
                           WARN: "claimed exponent not decidable within the tolerance for "
                                 + ", ".join(badp) + " (reason code: grid/precision)",
                           FAIL: "interval entirely outside the claimed exponent for "
                                 + ", ".join(badp)}[s2], exponents=res, reduced_chi2=chi2r2))
    return out


def check_shares(rows, spec):
    terms = spec.get("terms", [])
    if len(terms) < 2:
        return [_r("shares", NA, "fewer than two terms")]
    how = spec.get("aggregator", "sum")
    ana = {t["name"]: _col(rows, t["analytic"]) for t in terms}
    ms, iso = spec.get("min_share", 0.05), spec.get("isolation_ratio", 10)
    nrow = len(rows)
    table, sts = {}, []
    for t in terms:
        k = t["name"]
        share, dom = [], []
        for i in range(nrow):
            others = [ana[o][i] for o in ana if o != k]
            tot = _agg([ana[o][i] for o in ana], how)
            share.append(ana[k][i] / tot if tot else 0.0)
            ref = _agg(others, how)
            dom.append(ana[k][i] / ref if ref > 0 else float("inf"))
        exercised, isolated = max(share) >= ms, max(dom) >= iso
        declared = t.get("isolated_by", "none") in ("component", "switch-off")
        table[k] = {"max_share": max(share), "max_dominance_ratio": max(dom),
                    "isolated_by": t.get("isolated_by", "none")}
        if not exercised:
            sts.append((k, FAIL, "never exercised (share below min_share in every cell)"))
        elif isolated or declared:
            sts.append((k, PASS, ""))
        else:
            sts.append((k, WARN, f"exercised but never dominant by {iso}x and no isolating device "
                                 "declared; its constant and form are confounded with other terms"))
    worst = _worst([s for _, s, _ in sts])
    msgs = [f"{k}: {m}" for k, s, m in sts if s != PASS]
    return [_r("shares", worst, "; ".join(msgs) if msgs else
               f"every term exercised and isolated (dominance >= {iso}x in some cell, or by design)",
               shares=table)]


def check_exceedance(rows, spec):
    ex = spec.get("exceedance")
    if not ex:
        return [_r("exceedance", NA, "no exceedance block in spec")]
    cnt, bb = _col(rows, ex["count"]), _col(rows, ex["B"])
    delta, alpha = ex["delta"], spec.get("alpha", 0.05) / max(1, len(rows))
    fails, others = [], []
    for i, (x, b) in enumerate(zip(cnt, bb)):
        x, b = int(x), int(b)
        if not (0 <= x <= b) or b <= 0:
            return [_r("exceedance", FAIL, f"invalid counts at cell {i}: X={x}, B={b}")]
        lo, up = cp_lower(x, b, alpha), cp_upper(x, b, alpha)
        cell = {"cell": i, "x": x, "B": b, "lower": lo, "upper": up}
        if lo > delta:
            fails.append(cell)
        elif up > delta:
            others.append(cell)
    if fails:
        return [_r("exceedance", FAIL, f"{len(fails)} cells: exceedance probability shown to be above "
                   f"delta={delta} (lower limit above delta)", cells=fails)]
    if others:
        return [_r("exceedance", WARN, f"{len(others)} cells cannot certify exceedance <= delta={delta}"
                   " at this B (reason code: precision); not a violation", cells=others)]
    return [_r("exceedance", PASS, f"Clopper-Pearson upper limit <= delta={delta} at all cells")]


def check_match_level(checks, spec):
    """Mechanical level from structured results (never from parsing ids).

    E  : envelope PASS (and exceedance PASS when an exceedance block exists).
    TL-candidate: E, RHS and LHS reconciliation PASS, shares PASS, and for every term every
    required check PASS: analytic, fit, form, constant (explicit/attained: PASS; implicit:
    WARN allowed because it is only estimated; upper: the `upper` check), exponents when
    claimed. A missing check counts as not PASS.
    """
    req = spec.get("required_level", "TL")
    st = {}
    for c in checks:
        st.setdefault(c["id"], []).append(c["status"])

    def ok(cid, allow=(PASS,)):
        v = st.get(cid)
        return bool(v) and all(x in allow for x in v)

    e_ok = ok("envelope") and (not spec.get("exceedance") or ok("exceedance"))
    tl_ok = e_ok and ok("reconcile.rhs") and ok("reconcile.lhs") and ok("shares", (PASS, NA))
    missing = []
    if tl_ok:
        for t in spec.get("terms", []):
            n = t["name"]
            need = [f"{n}.analytic", f"{n}.fit", f"{n}.form"]
            if t.get("claim", "attained") == "upper" and t.get("constant", "explicit") != "implicit":
                need.append(f"{n}.upper")
            elif t.get("constant", "explicit") != "implicit":
                need.append(f"{n}.constant")
            if t.get("exponents"):
                need.append(f"{n}.exponents")
            for cid in need:
                if not ok(cid):
                    tl_ok = False
                    missing.append(cid)
    reached = "TL-candidate" if tl_ok else ("E" if e_ok else "none")
    if req == "T":
        return _r("match_level", NOT_CHECKED,
                  "required level T (trend) is assessed by Step 1C (weighted slope, local slopes, "
                  "normalized loss), not by this tool; nothing here can establish it",
                  reached=reached, required=req)
    reached_ok = reached == "TL-candidate" or (req == "E" and reached == "E")
    status = PASS if reached_ok else (NOT_CHECKED if ok("envelope", (NOT_CHECKED,)) else WARN)
    return _r("match_level", status,
              f"mechanical level reached: {reached}; required: {req}. Trend level T (slope, local "
              "slopes, normalized loss) is assessed by Step 1C, not by this tool. A TL-candidate "
              "still needs the ledger judgment on every adequacy dimension."
              + (f" Not PASS: {', '.join(missing)}." if missing else ""),
              reached=reached, required=req)


def validate(spec, rows):
    """Reject malformed input loudly; never truncate, coerce, or let NaN/inf through."""
    import re as _re

    def bad(msg):
        raise SystemExit(f"spec error: {msg}")

    def finite(x):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)

    if spec.get("aggregator", "sum") not in ("sum", "max"):
        bad("aggregator must be sum|max")
    if spec.get("required_level", "TL") not in ("T", "E", "TL"):
        bad("required_level must be T|E|TL")
    terms = spec.get("terms", [])
    if (terms or spec.get("required_level", "TL") in ("T", "TL")) and not spec.get("params"):
        bad("params is required when terms are given or the required level is T/TL")
    names = [t.get("name", "") for t in terms]
    if len(set(names)) != len(names) or any(not _re.fullmatch(r"[A-Za-z0-9_-]+", n) for n in names):
        bad("term names must be unique and match [A-Za-z0-9_-]+")
    for key in ("lhs_additive", "lhs_identity"):
        if key in spec and not isinstance(spec[key], bool):
            bad(f"{key} must be a JSON boolean")
    for key, lo, hi in (("alpha", 0.0, 1.0), ("min_share", 0.0, 1.0)):
        if key in spec and not (finite(spec[key]) and lo < spec[key] <= hi if key == "min_share"
                                else finite(spec[key]) and lo < spec[key] < hi):
            bad(f"{key} out of range")
    for key in ("isolation_ratio", "rhs_factor"):
        if key in spec and not (finite(spec[key]) and spec[key] > 0):
            bad(f"{key} must be a positive finite number")
    known_tol = {"ratio", "slope", "exponent", "reconcile"}
    for k, v in spec.get("tolerances", {}).items():
        if k not in known_tol:
            bad(f"unknown tolerance '{k}' (allowed: {sorted(known_tol)})")
        if not (finite(v) and v > 0):
            bad(f"tolerance '{k}' must be a positive finite number")
    for k in spec.get("fit_min", {}):
        if k not in spec.get("params", []):
            bad(f"fit_min key '{k}' is not in params")
    cols = list(spec.get("params", []))
    env = spec.get("envelope")
    if env:
        cols += [env["lhs"], env["lhs_mcse"], env["rhs"]]
    if spec.get("lhs_diff_mcse"):
        cols.append(spec["lhs_diff_mcse"])
    for t in terms:
        if t.get("claim", "attained") not in ("attained", "upper"):
            bad(f"term {t['name']}: claim must be attained|upper")
        if t.get("constant", "explicit") not in ("explicit", "implicit"):
            bad(f"term {t['name']}: constant must be explicit|implicit")
        if t.get("claim") == "upper" and t.get("constant") == "implicit":
            bad(f"term {t['name']}: an upper-bound term needs an explicit stated value; "
                "'upper' with an implicit constant has nothing to test")
        if t.get("isolated_by", "none") not in ("regime", "component", "switch-off", "none"):
            bad(f"term {t['name']}: bad isolated_by")
        for p, v in t.get("exponents", {}).items():
            if p not in spec["params"]:
                bad(f"term {t['name']}: exponent key '{p}' is not in params")
            if not finite(v):
                bad(f"term {t['name']}: exponent for '{p}' must be finite")
        cols += [t["analytic"], t["measured"], t["measured_mcse"]]
        if t.get("analytic_mcse"):
            cols.append(t["analytic_mcse"])
    ex = spec.get("exceedance")
    if ex:
        if not (finite(ex["delta"]) and 0 < ex["delta"] < 1):
            bad("exceedance.delta must lie in (0,1)")
        cols += [ex["count"], ex["B"]]
    for c in cols:
        vals = _col(rows, c)
        if any(not math.isfinite(v) for v in vals):
            bad(f"column '{c}' contains NaN or infinite values")
    for t in terms:
        if any(v <= 0 for v in _col(rows, t["measured_mcse"])):
            bad(f"column '{t['measured_mcse']}' must be strictly positive (zero MCSE gives infinite weight)")
        if t.get("analytic_mcse") and any(v < 0 for v in _col(rows, t["analytic_mcse"])):
            bad(f"column '{t['analytic_mcse']}' must be non-negative")
    if env and any(v < 0 for v in _col(rows, env["lhs_mcse"])):
        bad(f"column '{env['lhs_mcse']}' must be non-negative")
    if spec.get("lhs_diff_mcse") and any(v < 0 for v in _col(rows, spec["lhs_diff_mcse"])):
        bad("lhs_diff_mcse must be non-negative")
    if ex:
        for c in (ex["count"], ex["B"]):
            if any(not float(x).is_integer() for x in _col(rows, c)):
                bad(f"column '{c}' must hold integers (no truncation is applied)")


def run_rows(spec: dict, rows: list[dict]) -> dict:
    if not rows:
        raise SystemExit("spec error: no rows")
    validate(spec, rows)
    for p in spec.get("params", []):
        if any(float(r[p]) <= 0 for r in rows):
            raise SystemExit(f"spec error: path variable '{p}' must be positive")
    checks = []
    checks += check_envelope(rows, spec)
    checks += check_reconcile(rows, spec)
    for term in spec.get("terms", []):
        checks += check_term(rows, spec, term)
    checks += check_shares(rows, spec)
    checks += check_exceedance(rows, spec)
    checks.append(check_match_level(checks, spec))
    counts = {s: sum(c["status"] == s for c in checks) for s in (PASS, FAIL, WARN, NOT_CHECKED, NA)}
    return {"script_version": SCRIPT_VERSION, "cells": len(rows), "counts": counts, "checks": checks,
            "note": "Check results only; ledger states are assigned by the skill, never by this tool."}


def run(spec: dict, base: Path) -> dict:
    with open(base / spec["csv"], newline="") as fh:
        return run_rows(spec, list(csv.DictReader(fh)))


def to_markdown(rep: dict) -> str:
    lines = ["| check | status | detail |", "|---|---|---|"]
    for c in rep["checks"]:
        lines.append(f"| {c['id']} | {c['status']} | {c['detail']} |")
    lines += ["", "Counts: " + ", ".join(f"{k}={v}" for k, v in rep["counts"].items()), rep["note"]]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Self-test (in memory, read-only): injected faults and the regressions Codex asked for
# ---------------------------------------------------------------------------

def _synthetic(fault: str, seed: int = 7):
    """Bound  mse <= 1.2 * (T1 + T2)  with variance T1 = 2d/n and bias T2 = 4000(1+d/10)/n^2."""
    rng = random.Random(seed)
    rows = []
    for n in (100, 200, 400, 800, 1600, 3200):
        for d in (1, 5, 10, 20, 40):
            t1, t2 = 2.0 * d / n, 4000.0 * (1 + d / 10) / n ** 2
            if fault == "unexercised":
                t2 *= 1e-4
            mv, mb = t1, t2
            rel = 0.01
            if fault == "wrong_exponent":
                mv = t1 * d / 40.0
            if fault == "wrong_constant":
                mv = 1.35 * t1
            if fault == "lowprec":
                mv, rel = 1.2 * t1, 0.5
            v = mv * math.exp(rng.gauss(0, rel)) if fault == "lowprec" else mv * (1 + rng.gauss(0, rel))
            b = mb * (1 + rng.gauss(0, 0.01))
            lhs = v + b
            rhs = 1.2 * (t1 + t2)
            if fault == "envelope" and n == 100 and d == 40:
                lhs = rhs * 1.5
            if fault == "undecided":
                lhs = rhs * 0.97
            if fault == "nonadditive":
                lhs = (v + b) * 1.3
            col_d = 2 * n if fault == "collinear" else d
            rows.append({"n": n, "d": col_d, "T1": t1, "T2": t2, "var": v, "var_mcse": rel * mv,
                         "bias": b, "bias_mcse": 0.01 * mb, "mse": lhs,
                         "mse_mcse": (0.12 if fault == "undecided" else 0.01) * lhs, "bound": rhs,
                         "exc": 0, "B": 400})
    return rows


def _spec(**kw) -> dict:
    s = {"params": ["n", "d"], "alpha": 0.05, "required_level": "TL", "aggregator": "sum",
         "rhs_factor": 1.2, "min_share": 0.05, "isolation_ratio": 10, "lhs_identity": True,
         "envelope": {"lhs": "mse", "lhs_mcse": "mse_mcse", "rhs": "bound"},
         "terms": [
             {"name": "variance", "analytic": "T1", "analytic_exact": True, "measured": "var",
              "measured_mcse": "var_mcse", "claim": "attained", "constant": "explicit",
              "exponents": {"n": -1, "d": 1}},
             {"name": "bias", "analytic": "T2", "analytic_exact": True, "measured": "bias",
              "measured_mcse": "bias_mcse", "claim": "attained", "constant": "explicit"}],
         "exceedance": {"count": "exc", "B": "B", "delta": 0.05}}
    s.update(kw)
    return s


def selftest() -> int:
    failures = []

    def status_of(fault, spec=None):
        rep = run_rows(spec or _spec(), _synthetic(fault))
        return {c["id"]: c["status"] for c in rep["checks"]}

    def expect(fault, cid, want, spec=None):
        got = status_of(fault, spec).get(cid)
        if got not in (want if isinstance(want, tuple) else (want,)):
            failures.append(f"fault={fault!r}: {cid} expected {want}, got {got}")

    for cid in ("envelope", "reconcile.rhs", "reconcile.lhs", "variance.form", "variance.constant",
                "variance.exponents", "bias.form", "bias.constant", "shares", "exceedance",
                "match_level"):
        expect("clean", cid, PASS)
    # injected faults caught by the designed check
    expect("wrong_exponent", "variance.exponents", FAIL)
    expect("wrong_exponent", "variance.form", FAIL)
    expect("wrong_constant", "variance.constant", FAIL)
    expect("wrong_constant", "variance.form", PASS)
    expect("envelope", "envelope", FAIL)
    expect("unexercised", "shares", FAIL)
    # low precision never passes and is never reported as a violation
    expect("lowprec", "variance.constant", WARN)
    expect("lowprec", "match_level", (WARN, NOT_CHECKED))
    # an undecided inequality is not CONTRADICTED
    expect("undecided", "envelope", WARN)
    # non-additive measured components are reported
    expect("nonadditive", "reconcile.lhs", WARN)
    # collinear path variables degrade to NOT_CHECKED instead of crashing
    expect("collinear", "variance.grid", NOT_CHECKED)
    # missing envelope: no level above T is reachable
    sp = _spec()
    sp.pop("envelope")
    expect("clean", "envelope", NOT_CHECKED, sp)
    expect("clean", "match_level", (NOT_CHECKED, WARN), sp)
    # undeclared analytic uncertainty blocks a clean TL
    sp = _spec()
    for t in sp["terms"]:
        t.pop("analytic_exact")
    expect("clean", "variance.analytic", WARN, sp)
    # a confounded term (regime isolation absent, none declared) is flagged
    sp = _spec(isolation_ratio=1e6)
    expect("clean", "shares", WARN, sp)
    # fit window excludes small-n cells and says so
    expect("clean", "variance.fit_window", PASS, _spec(fit_min={"n": 400}))

    # match_level cannot be reached through silent paths (Codex round 2)
    expect("clean", "match_level", PASS)
    expect("clean", "reconcile.lhs", NOT_CHECKED, _spec(lhs_identity=False))
    expect("clean", "match_level", (WARN, NOT_CHECKED), _spec(lhs_identity=False))
    expect("clean", "reconcile.lhs", NA, _spec(lhs_additive=False))
    expect("clean", "match_level", (WARN, NOT_CHECKED), _spec(lhs_additive=False))
    sp = _spec()
    sp["terms"][0]["constant"] = "explicit"
    expect("lowprec", "match_level", (WARN, NOT_CHECKED), sp)           # explicit constant WARN
    rows_bad_exc = _synthetic("clean")
    for r in rows_bad_exc:
        r["exc"] = 40
    rep = run_rows(_spec(), rows_bad_exc)
    st = {c["id"]: c["status"] for c in rep["checks"]}
    if st["exceedance"] != FAIL or st["match_level"] == PASS:
        failures.append("exceedance FAIL must also block match_level")
    for bad_spec, label in ((_spec(terms=[dict(_spec()["terms"][0], name="a.b")]), "dotted term name"),
                            (_spec(terms=[dict(_spec()["terms"][0], exponents={"zz": 1})]), "unknown exponent key"),
                            (_spec(required_level="TLX"), "bad required_level")):
        try:
            run_rows(bad_spec, _synthetic("clean"))
            failures.append(f"validation should reject: {label}")
        except SystemExit:
            pass
    rows_frac = _synthetic("clean")
    rows_frac[0]["exc"] = 6.9
    try:
        run_rows(_spec(), rows_frac)
        failures.append("non-integer exceedance count must be rejected, not truncated")
    except SystemExit:
        pass
    # analytic uncertainty must not leak into the exponent fit
    a = run_rows(_spec(), _synthetic("clean"))
    sp = _spec()
    rows_a = _synthetic("clean")
    for r in rows_a:
        r["T1_mcse"] = 0.3 * r["T1"]
    sp["terms"][0].pop("analytic_exact")
    sp["terms"][0]["analytic_mcse"] = "T1_mcse"
    b = run_rows(sp, rows_a)
    ea = [c for c in a["checks"] if c["id"] == "variance.exponents"][0]["numbers"]["exponents"]["n"]
    eb = [c for c in b["checks"] if c["id"] == "variance.exponents"][0]["numbers"]["exponents"]["n"]
    if abs(ea["hi"] - eb["hi"]) > 1e-9:
        failures.append("analytic MCSE leaked into the exponent regression")
    # high relative MCSE: finite, deterministic, no crash
    r1 = run_rows(_spec(), _synthetic("lowprec"))
    r2 = run_rows(_spec(), _synthetic("lowprec"))
    if json.dumps(r1, sort_keys=True) != json.dumps(r2, sort_keys=True):
        failures.append("high-MCSE fit is not deterministic")

    # round-3 regressions
    r_t = run_rows({"params": ["n"], "required_level": "T"}, [{"n": 1.0}])
    if [c for c in r_t["checks"] if c["id"] == "match_level"][0]["status"] == PASS:
        failures.append("required_level T must never PASS mechanically")
    rows_nan = _synthetic("clean")
    rows_nan[3]["mse"] = float("nan")
    try:
        run_rows(_spec(), rows_nan)
        failures.append("NaN in LHS must be rejected")
    except SystemExit:
        pass
    rows_zero = _synthetic("clean")
    rows_zero[2]["var_mcse"] = 0.0
    try:
        run_rows(_spec(), rows_zero)
        failures.append("zero measured MCSE must be rejected")
    except SystemExit:
        pass
    sp = _spec()
    for t in sp["terms"]:
        t.pop("analytic_exact")
        t["analytic_mcse"] = t["analytic"] + "_mcse"
    rows_am = _synthetic("clean")
    for r in rows_am:
        r["T1_mcse"], r["T2_mcse"] = 1e-4 * r["T1"], 1e-4 * r["T2"]
    expect_rows = {c["id"]: c["status"] for c in run_rows(sp, rows_am)["checks"]}
    if expect_rows.get("variance.analytic") != PASS or expect_rows.get("match_level") != PASS:
        failures.append("analytic_mcse spec must yield .analytic PASS and a reachable TL")
    try:
        run_rows(_spec(terms=[dict(_spec()["terms"][0], claim="upper", constant="implicit")]),
                 _synthetic("clean"))
        failures.append("upper + implicit must be rejected")
    except SystemExit:
        pass
    rep_e = run_rows({"required_level": "E", "envelope": _spec()["envelope"]}, _synthetic("clean"))
    if [c for c in rep_e["checks"] if c["id"] == "match_level"][0]["status"] != PASS:
        failures.append("a pure-E spec (no params, no terms) must be accepted and reach E")
    for bad_kw, label in (({"lhs_identity": "false"}, "string boolean"), ({"tolerances": {"raito": 0.1}}, "misspelt tolerance"),
                          ({"min_share": 2}, "min_share out of range")):
        try:
            run_rows(_spec(**bad_kw), _synthetic("clean"))
            failures.append(f"validation should reject: {label}")
        except SystemExit:
            pass
    # extreme pilot cannot overflow
    wls_two_stage([[1.0] * 5, [-8.551274, -6.983017, -3.523345, .71764, 3.018689]],
                  [700, 700, 700, -700, -700], [1e-3] * 5, [0.0] * 5, [0.0] * 5)

    # exceedance: undecided is WARN, shown violation is FAIL, X=0 with small B cannot certify
    def ex(x, b, delta):
        return check_exceedance([{"exc": x, "B": b}], {"exceedance": {"count": "exc", "B": "B",
                                "delta": delta}, "alpha": 0.05})[0]["status"]
    if ex(6, 100, 0.05) != WARN:
        failures.append("exceedance X=6,B=100,delta=.05 should be WARN (undecided)")
    if ex(15, 100, 0.05) != FAIL:
        failures.append("exceedance X=15,B=100,delta=.05 should be FAIL")
    if ex(0, 100, 0.01) != WARN:
        failures.append("exceedance X=0,B=100,delta=.01 should be WARN (cannot certify)")
    if ex(0, 1000, 0.01) != PASS:
        failures.append("exceedance X=0,B=1000,delta=.01 should be PASS")
    # numerical sanity
    if abs(cp_upper(0, 100, 0.05) - (1 - 0.05 ** (1 / 100))) > 1e-6:
        failures.append("cp_upper(0,100)")
    if abs(cp_lower(100, 100, 0.05) - 0.05 ** (1 / 100)) > 1e-6:
        failures.append("cp_lower(100,100)")
    if abs(t_quantile_two_sided(0.05, 10) - 2.228) > 2e-3:
        failures.append("t quantile")

    if failures:
        print("SELFTEST FAILED")
        for f in failures:
            print("  -", f)
        return 1
    print("SELFTEST OK (clean run; injected faults; low-precision, undecided, non-additive, "
          "collinear, missing-envelope, undeclared-analytic, exceedance and quantile regressions)")
    return 0


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--spec", metavar="FILE")
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("--out", metavar="FILE")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    if not args.spec:
        ap.print_usage()
        return 2
    sp = Path(args.spec)
    try:
        rep = run(json.loads(sp.read_text()), sp.parent)
    except SystemExit as e:
        print(e, file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError) as e:
        print(f"spec error: {e}", file=sys.stderr)
        return 2
    if args.out:
        Path(args.out).write_text(json.dumps(rep, indent=2))
    print(to_markdown(rep) if args.markdown else json.dumps(rep, indent=2))
    if rep["counts"][FAIL]:
        return 1
    ml = [c for c in rep["checks"] if c["id"] == "match_level"][0]
    return 0 if ml["status"] == PASS else 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
