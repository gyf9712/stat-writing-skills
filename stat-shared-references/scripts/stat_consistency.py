#!/usr/bin/env python3
"""Deterministic statistical-consistency core for ccf-integrity-auditor.

Ported (conceptually) from ARIS integrity-forensics' deterministic
GRIM/GRIMMER/statcheck core. Pure-Python, zero dependencies, so it runs as a
mechanical pre-pass before the semantic claim-evidence audit.

What it does, and only what it does:

  GRIM      Given a reported mean, sample size, and decimal precision for an
            integer-item scale, decide whether that mean is arithmetically
            achievable at all. (Brown & Heathers, 2017.)

  GRIMMER   Conservative granularity check on a reported SD given mean and n:
            flags only when NO integer sum-of-squares can reproduce the SD's
            rounding interval, i.e. a clear impossibility. (Anaya, 2016;
            deliberately under-powered here to avoid false positives.)

  statcheck Recompute the p-value from a reported test statistic + df and
            compare against the reported p. Flags inconsistencies and, more
            severely, "decision errors" where the recomputed p lands on the
            other side of alpha from what was reported. (Nuijten et al., 2016.)

This tool NEVER repairs anything. It reports arithmetic facts: GRIM, GRIMMER, statcheck
and the rounding-aware arithmetic checks are contradictions given the stated inputs; the
mcse_blocks check is a model-conditional incompatibility (see below). It feeds the
"Numeric consistency findings" section of the skill's output contract.

Usage:
  stat_consistency.py --selftest
  stat_consistency.py --json INPUT.json        # structured batch (see SCHEMA below)
  stat_consistency.py --grim MEAN N DECIMALS [--items K]
  stat_consistency.py --statcheck STAT VALUE df1 [df2] --p REPORTED [--tail two|one]

INPUT.json SCHEMA:
  {
    "means":  [{"id": "T1.mean", "mean": 1.83, "n": 10, "decimals": 2, "items": 1,
                "sd": 0.79}],        # sd optional -> also runs GRIMMER
    "stats":  [{"id": "t.p1", "stat": "t", "value": 2.05, "df1": 28,
                "p": 0.04, "p_op": "=", "tail": "two"}]
  }
  stat is one of: t, F, chi2, r, z. df2 only for F. r uses df1 = n (sample size).

  Arithmetic and Monte-Carlo-table checks (all rounding-aware; WARN unless noted):
    "count_pct": [{"id": "T1.a", "count": 37, "total": 120, "pct": 30.8, "decimals": 1}]
    "ci_contains": [{"id": "T2.b", "est": 1.2, "lo": 0.8, "hi": 1.5,
                     "est_decimals": 2, "ci_decimals": 2}]
    "or_coef":   [{"id": "T2.c", "coef": 0.45, "or": 1.57, "decimals": 2,
                   "coef_decimals": 2}]
    "est_se_p":  [{"id": "T2.d", "est": 0.45, "se": 0.2, "p": 0.03, "df": 50,
                   "est_decimals": 2, "se_decimals": 2}]    # df omitted -> normal
    "mcse_blocks": [{"id": "T4", "entries": [{"label": "n=200", "p": 0.952, "se": 0.010}],
                     "p_decimals": 3, "se_decimals": 3,
                     "same_experiment": true, "se_method": "wald_binomial",
                     "R": 500}]                                 # R optional
  mcse_blocks: coverage / rejection tables printed as `p (SE)`. MODEL-CONDITIONAL: entries
  are flagged only when the block declares same_experiment=true and se_method="wald_binomial"
  (the paper, caption or code says one R and Wald SE). Without both, the tool only reports the
  compatible R window of the largest cluster and flags nothing. Flags need a strict-majority
  R window (or a supplied R); informative entries only (very coarse SE rounding is excluded);
  no preference for round values of R. Gate is REVIEW when a block is not conclusive.
  Do not use for means, Wilson/Jeffreys intervals, bootstrap SEs, or correlated replications.

Classes of finding: GRIM, GRIMMER, statcheck, count_pct, ci_contains, or_coef and est_se_p are
arithmetic contradictions given the stated inputs and rounding. mcse_blocks is a
model-conditional incompatibility. Neither asserts why the numbers disagree.
"""
from __future__ import annotations

import argparse
import json
import math
import sys

# ---------------------------------------------------------------------------
# Special functions (Numerical Recipes style, pure Python)
# ---------------------------------------------------------------------------

def _gammln(x: float) -> float:
    cof = [76.18009172947146, -86.50532032941677, 24.01409824083091,
           -1.231739572450155, 0.1208650973866179e-2, -0.5395239384953e-5]
    y = x
    tmp = x + 5.5
    tmp -= (x + 0.5) * math.log(tmp)
    ser = 1.000000000190015
    for c in cof:
        y += 1.0
        ser += c / y
    return -tmp + math.log(2.5066282746310005 * ser / x)


def _gser(a: float, x: float) -> float:
    if x <= 0:
        return 0.0
    gln = _gammln(a)
    ap = a
    total = 1.0 / a
    delta = total
    for _ in range(2000):
        ap += 1.0
        delta *= x / ap
        total += delta
        if abs(delta) < abs(total) * 1e-16:
            break
    return total * math.exp(-x + a * math.log(x) - gln)


def _gcf(a: float, x: float) -> float:
    gln = _gammln(a)
    fpmin = 1e-300
    b = x + 1.0 - a
    c = 1.0 / fpmin
    d = 1.0 / b
    h = d
    for i in range(1, 2000):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < fpmin:
            d = fpmin
        c = b + an / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-16:
            break
    return math.exp(-x + a * math.log(x) - gln) * h


def gammp(a: float, x: float) -> float:
    """Regularized lower incomplete gamma P(a, x)."""
    if x < 0 or a <= 0:
        raise ValueError("gammp domain")
    if x < a + 1.0:
        return _gser(a, x)
    return 1.0 - _gcf(a, x)


def gammq(a: float, x: float) -> float:
    """Regularized upper incomplete gamma Q(a, x) = 1 - P(a, x)."""
    return 1.0 - gammp(a, x)


def _betacf(a: float, b: float, x: float) -> float:
    fpmin = 1e-300
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d
    for m in range(1, 500):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-16:
            break
    return h


def betai(a: float, b: float, x: float) -> float:
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(_gammln(a + b) - _gammln(a) - _gammln(b)
                  + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


# ---------------------------------------------------------------------------
# p-values from test statistics
# ---------------------------------------------------------------------------

def p_from_z(z: float) -> float:
    """Two-tailed p for a standard-normal z."""
    return math.erfc(abs(z) / math.sqrt(2.0))


def p_from_t(t: float, df: float) -> float:
    """Two-tailed p for Student t."""
    x = df / (df + t * t)
    return betai(df / 2.0, 0.5, x)


def p_from_chi2(chi2: float, df: float) -> float:
    """Upper-tail p for chi-square (inherently one-tailed)."""
    return gammq(df / 2.0, chi2 / 2.0)


def p_from_F(f: float, df1: float, df2: float) -> float:
    """Upper-tail p for F (inherently one-tailed)."""
    x = df2 / (df2 + df1 * f)
    return betai(df2 / 2.0, df1 / 2.0, x)


def p_from_r(r: float, n: float) -> float:
    """Two-tailed p for a Pearson correlation from sample size n."""
    df = n - 2.0
    if df <= 0 or abs(r) >= 1.0:
        return float("nan")
    t = r * math.sqrt(df / (1.0 - r * r))
    return p_from_t(t, df)


# ---------------------------------------------------------------------------
# GRIM / GRIMMER
# ---------------------------------------------------------------------------

def grim(mean: float, n: int, decimals: int, items: int = 1) -> dict:
    """Is `mean` reachable as (integer total) / (n*items) at `decimals`?"""
    N = n * items
    unit = 10.0 ** (-decimals)
    half = unit / 2.0
    target = mean * N
    lo = int(math.floor(target)) - 2
    hi = int(math.ceil(target)) + 2
    for total in range(lo, hi + 1):
        recon = total / N
        if abs(recon - mean) < half - 1e-12 or abs(abs(recon - mean) - half) < 1e-12:
            return {"consistent": True, "n_eff": N}
    return {"consistent": False, "n_eff": N,
            "detail": f"no integer total over {N} rounds to {mean} at {decimals}dp"}


def grimmer(mean: float, sd: float, n: int, decimals: int, items: int = 1) -> dict:
    """Conservative GRIMMER: flag only a clear impossibility.

    Reconstruct the integer grand total from the mean, then test whether ANY
    integer sum-of-squares lands inside the SD's rounding interval. If none
    does, the SD is arithmetically impossible for integer items. We do not do
    the parity refinement, so we under-report rather than risk a false flag.
    """
    N = n * items
    if N < 2:
        return {"consistent": True, "note": "n<2, GRIMMER not applicable"}
    unit = 10.0 ** (-decimals)
    half = unit / 2.0
    # Integer grand total consistent with the mean (nearest; GRIM should gate first).
    total = round(mean * N)
    # SD rounding interval -> variance interval -> sum-of-squares interval.
    sd_lo = max(sd - half, 0.0)
    sd_hi = sd + half
    var_lo = sd_lo * sd_lo
    var_hi = sd_hi * sd_hi
    # sample variance = (SS - total^2/N) / (N-1)
    ss_lo = var_lo * (N - 1) + (total * total) / N
    ss_hi = var_hi * (N - 1) + (total * total) / N
    # Is there an integer in [ss_lo, ss_hi]?
    has_int = math.floor(ss_hi + 1e-9) >= math.ceil(ss_lo - 1e-9)
    if has_int:
        return {"consistent": True, "n_eff": N}
    return {"consistent": False, "n_eff": N,
            "detail": (f"no integer sum-of-squares in [{ss_lo:.4f}, {ss_hi:.4f}] "
                       f"for mean={mean}, sd={sd}, n={N}")}


# ---------------------------------------------------------------------------
# statcheck
# ---------------------------------------------------------------------------

_TWO_TAILED = {"t", "r", "z"}
_ONE_TAILED = {"chi2", "f"}


def _compute_p(stat: str, value: float, df1: float, df2: float | None) -> float:
    stat = stat.lower()
    if stat == "t":
        return p_from_t(value, df1)
    if stat == "z":
        return p_from_z(value)
    if stat == "r":
        return p_from_r(value, df1)  # df1 carries n for r
    if stat == "chi2":
        return p_from_chi2(value, df1)
    if stat == "f":
        if df2 is None:
            raise ValueError("F needs df2")
        return p_from_F(value, df1, df2)
    raise ValueError(f"unknown stat {stat}")


def statcheck(stat: str, value: float, df1: float, p_reported: float,
              df2: float | None = None, p_op: str = "=", tail: str = "two",
              alpha: float = 0.05) -> dict:
    """Recompute p, compare to reported, classify severity."""
    stat = stat.lower()
    computed_two = _compute_p(stat, value, df1, df2)
    if math.isnan(computed_two):
        return {"consistent": None, "severity": "advisory",
                "detail": "could not recompute (out of domain)"}

    # For inherently one-tailed stats, "computed_two" already IS the reported
    # tail. For t/r/z, offer both one- and two-tailed to avoid false positives.
    candidates = {"two": computed_two}
    if stat in _TWO_TAILED:
        candidates["one"] = computed_two / 2.0
    computed = candidates.get(tail, computed_two)

    # Decimal tolerance from the reported p's own precision.
    p_str = repr(p_reported)
    dp = len(p_str.split(".")[1]) if "." in p_str else 3
    tol = 0.5 * 10.0 ** (-dp) + 1e-9

    def _matches(cp: float) -> bool:
        if p_op == "=":
            return abs(cp - p_reported) <= tol
        if p_op == "<":
            return cp < p_reported + tol
        if p_op == ">":
            return cp > p_reported - tol
        return False

    consistent = any(_matches(cp) for cp in candidates.values())

    # Decision error: does the reported p and the (best-matching or two-tailed)
    # computed p fall on opposite sides of alpha?
    ref_computed = computed
    reported_sig = (p_reported < alpha) if p_op in ("=", "<") else (p_reported <= alpha)
    computed_sig = ref_computed < alpha
    decision_error = (reported_sig != computed_sig) and not consistent

    severity = "ok"
    if not consistent:
        severity = "block" if decision_error else "warn"

    return {
        "consistent": consistent,
        "severity": severity,
        "decision_error": decision_error,
        "computed_two_tailed": round(computed_two, 6),
        "computed_used": round(ref_computed, 6),
        "reported": p_reported,
        "reported_op": p_op,
        "tail": tail,
    }



# ---------------------------------------------------------------------------
# Arithmetic checks (B6) and Monte-Carlo SE reconciliation (B2)
# ---------------------------------------------------------------------------

def _half(decimals: int) -> float:
    return 0.5 * 10.0 ** (-int(decimals)) + 1e-12


def check_count_pct(count, total, pct, decimals=1) -> dict:
    exact = 100.0 * count / total
    ok = abs(exact - pct) <= _half(decimals)
    return {"consistent": ok, "severity": "ok" if ok else "warn",
            "recomputed_pct": round(exact, 4), "reported_pct": pct}


def check_ci_contains(est, lo, hi, est_decimals=2, ci_decimals=None) -> dict:
    """Contradiction only if the estimate's rounding box lies entirely outside the interval's."""
    ci_decimals = est_decimals if ci_decimals is None else ci_decimals
    he, hc = _half(est_decimals), _half(ci_decimals)
    outside = (est + he < lo - hc) or (est - he > hi + hc)
    return {"consistent": not outside, "severity": "warn" if outside else "ok",
            "detail": f"est={est} outside [{lo}, {hi}] beyond rounding" if outside else "contained"}


def check_or_coef(coef, or_, decimals=2, coef_decimals=2) -> dict:
    lo, hi = coef - _half(coef_decimals), coef + _half(coef_decimals)
    rng = (math.exp(lo), math.exp(hi))
    ok = (rng[0] - _half(decimals)) <= or_ <= (rng[1] + _half(decimals))
    return {"consistent": ok, "severity": "ok" if ok else "warn",
            "exp_coef_range": [round(rng[0], 4), round(rng[1], 4)], "reported_or": or_}


def check_est_se_p(est, se, p, df=None, est_decimals=2, se_decimals=2,
                   p_op="=", alpha=0.05, p_decimals=None) -> dict:
    """z/t = est/se, two-tailed p; searches the rounding box of est and se.

    |est|/se is monotone in |est| and decreasing in se, so its extremes over the box are
    analytic: the minimum is 0 when the est interval spans 0, else min|est|/max se.
    """
    e1, e2 = est - _half(est_decimals), est + _half(est_decimals)
    s1, s2 = max(se - _half(se_decimals), 1e-12), se + _half(se_decimals)
    zmin = 0.0 if e1 <= 0.0 <= e2 else min(abs(e1), abs(e2)) / s2
    zmax = max(abs(e1), abs(e2)) / s1
    pf = (lambda z: p_from_z(z)) if df is None else (lambda z: p_from_t(z, df))
    p_hi, p_lo = pf(zmin), pf(zmax)           # p decreases in |z|
    if p_decimals is None:
        p_str = repr(p)
        p_decimals = len(p_str.split(".")[1]) if "." in p_str else 3
    tol = _half(p_decimals) + 1e-9
    if p_op == "=":
        ok = (p_lo - tol) <= p <= (p_hi + tol)
    elif p_op == "<":
        ok = p_lo < p + tol
    else:
        ok = p_hi > p - tol
    # reported p as an interval: '=' uses its rounding box, '<' means [0, p), '>' means (p, 1]
    rep_lo, rep_hi = {"=": (p - tol, p + tol), "<": (0.0, p), ">": (p, 1.0)}[p_op]
    rep_sig = rep_hi < alpha or (p_op == "<" and rep_hi <= alpha)    # [0, p) with p <= alpha
    dec = (not ok) and ((p_hi < alpha and rep_lo >= alpha) or (p_lo >= alpha and rep_sig))
    return {"consistent": ok, "severity": "ok" if ok else ("block" if dec else "warn"),
            "decision_error": dec, "recomputed_p_range": [round(p_lo, 6), round(p_hi, 6)],
            "reported_p": p}


def _r_interval(p, se, p_dec, se_dec):
    """Interval of R = p(1-p)/se^2 compatible with rounding of p and se; None if n/a."""
    if not (0.0 < p < 1.0) or se <= 0:
        return None
    pl, ph = max(p - _half(p_dec), 1e-12), min(p + _half(p_dec), 1 - 1e-12)
    vmin = min(pl * (1 - pl), ph * (1 - ph))
    vmax = 0.25 if pl <= 0.5 <= ph else max(pl * (1 - pl), ph * (1 - ph))
    sl = se - _half(se_dec)
    if sl <= 0:
        return (vmin / (se + _half(se_dec)) ** 2, float("inf"))
    return (vmin / (se + _half(se_dec)) ** 2, vmax / sl ** 2)


def mcse_block(entries, p_decimals=3, se_decimals=3, R=None, same_experiment=False,
               se_method=None) -> dict:
    """Reconcile printed `p (SE)` pairs with a common replication count R.

    Model-conditional: the check is valid only when the table is ONE experiment (one R) and
    the SE is the Wald binomial SE sqrt(p(1-p)/R). Without both declarations the function
    reports the compatible R clusters and flags nothing. Entries whose R-interval is too
    wide to be informative (coarse SE rounding) take no part in the consensus.
    """
    if R is not None and (not float(R).is_integer() or R < 1):
        return {"conclusive": False, "skipped": [], "flagged": [],
                "detail": "supplied R must be a positive integer"}
    raw = [(e.get("label", str(i)), e["p"], e["se"], _r_interval(e["p"], e["se"], p_decimals, se_decimals))
           for i, e in enumerate(entries)]
    declared = bool(same_experiment) and se_method == "wald_binomial"
    # replication counts are integers: work on integer windows
    ivs, no_integer = [], []
    for lab, p, se, iv in raw:
        if iv is None:
            continue
        if iv[1] == float("inf") or iv[1] > 3.0 * iv[0]:
            continue                                   # too coarse to inform R
        lo_i, hi_i = math.ceil(iv[0] - 1e-9), math.floor(iv[1] + 1e-9)
        if lo_i > hi_i:
            no_integer.append({"label": lab, "p": p, "se": se,
                               "R_interval": [round(iv[0], 2), round(iv[1], 2)],
                               "detail": "no integer replication count reproduces this printed pair"})
        else:
            ivs.append((lab, p, se, (lo_i, hi_i)))
    skipped = [x[0] for x in raw if x[0] not in {y[0] for y in ivs} | {y["label"] for y in no_integer}]
    noint = [x["label"] for x in no_integer]
    if R is not None and not declared:
        return {"conclusive": False, "skipped": skipped, "flagged": [], "no_integer_pairs": noint,
                "detail": "R supplied but the block does not declare same_experiment=true and "
                          "se_method='wald_binomial'; nothing flagged"}
    if len(ivs) < 4 and R is None:
        if declared and no_integer:
            # an impossible pair is incompatible with ANY integer R, so no consensus is needed
            return {"conclusive": True, "R_window": None, "skipped": skipped,
                    "flagged": [dict(x, **{"class": "model-conditional incompatibility"})
                                for x in no_integer],
                    "detail": f"{len(no_integer)} pair(s) reproducible by no integer R "
                              "(declared Wald binomial SE, model-conditional)"}
        return {"conclusive": False, "detail": "fewer than 4 informative entries to infer R",
                "skipped": skipped, "flagged": [], "no_integer_pairs": noint}
    pts = sorted({x[3][0] for x in ivs} | {x[3][1] for x in ivs})
    best_set = []
    for pt in pts:
        cover = [x for x in ivs if x[3][0] <= pt <= x[3][1]]
        if len(cover) > len(best_set):
            best_set = cover
    window = (max(x[3][0] for x in best_set), min(x[3][1] for x in best_set)) if best_set else None
    clusters = {"largest_cluster_size": len(best_set), "n_informative": len(ivs),
                "R_window": list(window) if window else None}
    if not declared:
        return {"conclusive": False, **clusters, "skipped": skipped, "flagged": [],
                "no_integer_pairs": noint,
                "detail": "no flags: block does not declare same_experiment=true and "
                          "se_method='wald_binomial'. Integer R window of the largest cluster "
                          f"({len(best_set)} of {len(ivs)} informative entries): {clusters['R_window']}"}
    if R is None:
        if len(best_set) * 2 <= len(ivs):
            return {"conclusive": False, **clusters, "skipped": skipped, "flagged": [],
                    "detail": f"no integer R window is shared by a strict majority of {len(ivs)} "
                              "informative entries"}
        R_lo, R_hi = window
    else:
        R_lo = R_hi = int(R)
    flagged = [dict(x, **{"class": "model-conditional incompatibility"}) for x in no_integer]
    ref_R = (R_lo + R_hi) / 2
    for lab, p, se, iv in ivs:
        if iv[1] < R_lo or iv[0] > R_hi:
            disc = 1 - 4 * se * se * ref_R
            rates = ([round(1 - (1 + math.sqrt(disc)) / 2, 3), round((1 + math.sqrt(disc)) / 2, 3)]
                     if disc >= 0 else None)
            flagged.append({"label": lab, "p": p, "se": se, "R_interval": list(iv),
                            "rates_with_this_se_at_R": rates})
    return {"conclusive": True, **clusters, "R_window": [R_lo, R_hi],
            "skipped": skipped, "flagged": flagged,
            "detail": f"{len(flagged)} of {len(ivs) + len(no_integer)} informative entries incompatible "
                      f"with the declared-common integer R window [{R_lo}, {R_hi}] (model-conditional)"}


# ---------------------------------------------------------------------------
# Batch runner
# ---------------------------------------------------------------------------

def run_batch(spec: dict) -> dict:
    findings = []
    for m in spec.get("means", []):
        gid = m.get("id", "mean")
        g = grim(m["mean"], int(m["n"]), int(m["decimals"]), int(m.get("items", 1)))
        if not g["consistent"]:
            findings.append({"id": gid, "check": "GRIM", "severity": "block", **g})
        if "sd" in m and m["sd"] is not None:
            gm = grimmer(m["mean"], m["sd"], int(m["n"]), int(m["decimals"]),
                         int(m.get("items", 1)))
            if not gm["consistent"]:
                findings.append({"id": gid, "check": "GRIMMER",
                                 "severity": "block", **gm})
    for s in spec.get("stats", []):
        sid = s.get("id", "stat")
        r = statcheck(s["stat"], float(s["value"]), float(s["df1"]),
                      float(s["p"]), df2=(float(s["df2"]) if s.get("df2") is not None else None),
                      p_op=s.get("p_op", "="), tail=s.get("tail", "two"))
        if r.get("consistent") is False:
            findings.append({"id": sid, "check": "statcheck", **r})
    for x in spec.get("count_pct", []):
        r = check_count_pct(float(x["count"]), float(x["total"]), float(x["pct"]),
                            int(x.get("decimals", 1)))
        if not r["consistent"]:
            findings.append({"id": x.get("id", "count_pct"), "check": "count_pct", **r})
    for x in spec.get("ci_contains", []):
        r = check_ci_contains(float(x["est"]), float(x["lo"]), float(x["hi"]),
                              int(x.get("est_decimals", 2)),
                              (int(x["ci_decimals"]) if x.get("ci_decimals") is not None else None))
        if not r["consistent"]:
            findings.append({"id": x.get("id", "ci_contains"), "check": "ci_contains", **r})
    for x in spec.get("or_coef", []):
        r = check_or_coef(float(x["coef"]), float(x["or"]), int(x.get("decimals", 2)),
                          int(x.get("coef_decimals", 2)))
        if not r["consistent"]:
            findings.append({"id": x.get("id", "or_coef"), "check": "or_coef", **r})
    for x in spec.get("est_se_p", []):
        r = check_est_se_p(float(x["est"]), float(x["se"]), float(x["p"]),
                           (float(x["df"]) if x.get("df") is not None else None),
                           int(x.get("est_decimals", 2)), int(x.get("se_decimals", 2)),
                           x.get("p_op", "="),
                           p_decimals=(int(x["p_decimals"]) if x.get("p_decimals") is not None else None))
        if not r["consistent"]:
            findings.append({"id": x.get("id", "est_se_p"), "check": "est_se_p", **r})
    inconclusive = []
    for b in spec.get("mcse_blocks", []):
        r = mcse_block(b["entries"], int(b.get("p_decimals", 3)), int(b.get("se_decimals", 3)),
                       b.get("R"), bool(b.get("same_experiment")), b.get("se_method"))
        if not r["conclusive"]:
            inconclusive.append({"id": b.get("id", "mcse_block"), "detail": r["detail"],
                                 "no_integer_pairs": r.get("no_integer_pairs", [])})
            continue
        for fl in r["flagged"]:
            findings.append({"id": f"{b.get('id', 'mcse_block')}:{fl['label']}",
                             "check": "mcse_block", "severity": "warn",
                             "class": "model-conditional incompatibility",
                             "R_window": r["R_window"], **fl})
    n_block = sum(1 for f in findings if f.get("severity") == "block")
    n_warn = sum(1 for f in findings if f.get("severity") == "warn")
    return {
        "findings": findings,
        "not_conclusive": inconclusive,
        "summary": {"total_flagged": len(findings),
                    "block": n_block, "warn": n_warn},
        "gate": ("BLOCK" if n_block else "WARN" if n_warn else
                 "REVIEW" if inconclusive else "PASS"),
    }


# ---------------------------------------------------------------------------
# Self-test
# ---------------------------------------------------------------------------

def selftest() -> int:
    ok = True

    def check(name, cond):
        nonlocal ok
        status = "PASS" if cond else "FAIL"
        if not cond:
            ok = False
        print(f"  [{status}] {name}")

    print("p-value cross-checks (known critical values ~ p=0.05):")
    check("z=1.96 -> ~0.05", abs(p_from_z(1.96) - 0.05) < 2e-3)
    check("t=2.228,df=10 -> ~0.05", abs(p_from_t(2.228, 10) - 0.05) < 2e-3)
    check("chi2=3.841,df=1 -> ~0.05", abs(p_from_chi2(3.841, 1) - 0.05) < 2e-3)
    check("F=4.965,df=1,10 -> ~0.05", abs(p_from_F(4.965, 1, 10) - 0.05) < 2e-3)
    check("r=0.5,n=20 -> ~0.0246", abs(p_from_r(0.5, 20) - 0.02458) < 2e-3)
    check("t=2.05,df=28 -> ~0.0498", abs(p_from_t(2.05, 28) - 0.04976) < 2e-3)

    print("GRIM:")
    check("mean=1.80,n=10 consistent", grim(1.80, 10, 2)["consistent"] is True)
    check("mean=1.83,n=10 INCONSISTENT", grim(1.83, 10, 2)["consistent"] is False)
    check("mean=5.19,n=28 INCONSISTENT", grim(5.19, 28, 2)["consistent"] is False)
    check("mean=5.18,n=28 consistent", grim(5.18, 28, 2)["consistent"] is True)

    print("GRIMMER (conservative):")
    # A plainly possible SD should never be flagged.
    check("mean=3.0,sd=1.0,n=20 consistent",
          grimmer(3.0, 1.0, 20, 1)["consistent"] is True)

    print("statcheck:")
    r1 = statcheck("t", 2.05, 28, 0.04, p_op="=", tail="two")
    check("t(28)=2.05 vs p=.04 flagged inconsistent", r1["consistent"] is False)
    r2 = statcheck("t", 2.05, 28, 0.05, p_op="=", tail="two")
    check("t(28)=2.05 vs p=.05 consistent", r2["consistent"] is True)
    r3 = statcheck("t", 1.50, 28, 0.02, p_op="=", tail="two")
    check("t(28)=1.50 vs p=.02 is DECISION ERROR (block)",
          r3["consistent"] is False and r3["severity"] == "block")

    print("Arithmetic (B6):")
    check("37/120 = 30.8% consistent", check_count_pct(37, 120, 30.8, 1)["consistent"])
    check("37/120 = 31.8% flagged", not check_count_pct(37, 120, 31.8, 1)["consistent"])
    check("CI [0.8,1.5] contains 1.2", check_ci_contains(1.2, 0.8, 1.5)["consistent"])
    check("CI [0.8,1.0] excludes 1.2 flagged", not check_ci_contains(1.2, 0.8, 1.0)["consistent"])
    check("exp(0.45)=1.57 consistent", check_or_coef(0.45, 1.57, 2, 2)["consistent"])
    check("exp(0.45)=1.90 flagged", not check_or_coef(0.45, 1.90, 2, 2)["consistent"])
    check("est/se=2.25 vs p=.024 consistent",
          check_est_se_p(0.45, 0.20, 0.024, None, 2, 2)["consistent"])
    r4 = check_est_se_p(0.45, 0.30, 0.03, None, 2, 2)
    check("est/se=1.5 vs p=.03 is DECISION ERROR (block)",
          (not r4["consistent"]) and r4["severity"] == "block")

    print("MCSE reconciliation (B2):")
    ents = []
    for i in range(12):
        pp = round(0.90 + 0.008 * i, 3)
        ents.append({"label": f"c{i}", "p": pp, "se": round(math.sqrt(pp * (1 - pp) / 500), 3)})
    decl = dict(same_experiment=True, se_method="wald_binomial")
    clean = mcse_block(ents, 3, 3, **decl)
    check("clean declared block: conclusive, nothing flagged",
          clean["conclusive"] and not clean["flagged"] and clean["R_window"][0] <= 500 <= clean["R_window"][1])
    bad = [dict(e) for e in ents]
    bad[4] = {"label": "c4", "p": 0.552, "se": 0.010}      # SE belongs to ~0.95
    res = mcse_block(bad, 3, 3, **decl)
    check("0.552 (0.010) flagged in a declared block of R=500",
          res["conclusive"] and [f["label"] for f in res["flagged"]] == ["c4"])
    rates = res["flagged"][0]["rates_with_this_se_at_R"] if res["flagged"] else None
    check("suggested rates with that SE include ~0.95",
          rates is not None and any(abs(r - 0.95) < 0.01 for r in rates))
    check("same block WITHOUT declarations: nothing flagged, not conclusive",
          (lambda r: (not r["conclusive"]) and not r["flagged"])(mcse_block(bad, 3, 3)))
    mixed = [{"label": f"a{i}", "p": 0.95, "se": round(math.sqrt(.95 * .05 / R), 4)}
             for i, R in enumerate([100, 200, 500, 1000, 2000, 5000])]
    check("entries from different experiments: NOT conclusive even if declared",
          not mcse_block(mixed, 3, 4, **decl)["conclusive"])
    mix64 = [{"label": f"m{i}", "p": 0.95, "se": round(math.sqrt(.95 * .05 / (500 if i < 6 else 1000)), 4)}
             for i in range(10)]
    check("60/40 mixed R, undeclared: nothing flagged",
          not mcse_block(mix64, 3, 4)["flagged"])
    check("p=0.00 / 1.00 entries are skipped, not flagged",
          not mcse_block(ents + [{"label": "z", "p": 1.0, "se": 0.0}], 3, 3, **decl)["flagged"])

    print("est_se_p rounding box:")
    check("est=0.00, se=0.01, p=.99 consistent (estimate interval spans 0)",
          check_est_se_p(0.00, 0.01, 0.99, None, 2, 2)["consistent"])
    check("p_decimals is honoured: .030 at 3 decimals is inside the box, .035 is not",
          check_est_se_p(0.45, 0.20, 0.030, None, 2, 2, p_decimals=3)["consistent"] is True
          and check_est_se_p(0.45, 0.20, 0.035, None, 2, 2, p_decimals=3)["consistent"] is False)

    print("Round-2 regressions:")
    r5 = check_est_se_p(0.07, 0.03, 0.070, None, 2, 2)
    check("est=.07, se=.03, p=.070: recomputed range straddles alpha, so not a BLOCK",
          r5["severity"] != "block")
    four = [{"label": f"q{i}", "p": 0.5, "se": 0.07036} for i in range(4)]   # R ~ 50.5, no integer
    r6 = mcse_block(four, 3, 5, same_experiment=True, se_method="wald_binomial")
    check("four identical pairs with no integer R: flagged, not 'conclusive and clean'",
          r6["conclusive"] and len(r6["flagged"]) == 4)
    r7 = mcse_block([{"label": f"w{i}", "p": 0.051, "se": 0.038} for i in range(4)], 3, 3,
                    same_experiment=True, se_method="wald_binomial")
    check("coarse SE rounding keeps integers R=33,34 feasible: nothing flagged",
          r7["conclusive"] and not r7["flagged"])
    check("supplied non-integer R rejected", not mcse_block(ents, 3, 3, R=500.5, **decl)["conclusive"])
    check("CI boundary within rounding is not a contradiction",
          check_ci_contains(1.51, 0.8, 1.50, 2, 2)["consistent"])
    check("CI clearly excluded is a contradiction",
          not check_ci_contains(1.60, 0.8, 1.50, 2, 2)["consistent"])
    r8 = check_est_se_p(0.1, 1.0, 0.05, None, 2, 2, p_op="<", p_decimals=2)
    check("reported 'p < .05' against recomputed p ~ .92: decision error (BLOCK)",
          (not r8["consistent"]) and r8["severity"] == "block")
    ug = mcse_block([{"label": f"q{i}", "p": 0.5, "se": 0.07036} for i in range(4)], 3, 5)
    check("undeclared block still reports pairs with no integer R, flags nothing",
          (not ug["conclusive"]) and not ug["flagged"] and len(ug.get("no_integer_pairs", [])) == 4)
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Deterministic GRIM/GRIMMER/statcheck core.")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", metavar="FILE", help="batch spec (see module docstring)")
    ap.add_argument("--grim", nargs=3, metavar=("MEAN", "N", "DECIMALS"))
    ap.add_argument("--items", type=int, default=1)
    ap.add_argument("--statcheck", nargs="+",
                    metavar="STAT VALUE df1 [df2]",
                    help="e.g. --statcheck t 2.05 28")
    ap.add_argument("--p", type=float, help="reported p for --statcheck")
    ap.add_argument("--p-op", default="=", choices=["=", "<", ">"])
    ap.add_argument("--tail", default="two", choices=["two", "one"])
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    if args.json:
        with open(args.json, "r", encoding="utf-8") as fh:
            spec = json.load(fh)
        print(json.dumps(run_batch(spec), indent=2))
        return 0

    if args.grim:
        mean, n, dec = float(args.grim[0]), int(args.grim[1]), int(args.grim[2])
        print(json.dumps(grim(mean, n, dec, args.items), indent=2))
        return 0

    if args.statcheck:
        sc = args.statcheck
        stat = sc[0]
        value = float(sc[1])
        df1 = float(sc[2])
        df2 = float(sc[3]) if len(sc) > 3 else None
        if args.p is None:
            ap.error("--statcheck requires --p")
        print(json.dumps(statcheck(stat, value, df1, args.p, df2=df2,
                                   p_op=args.p_op, tail=args.tail), indent=2))
        return 0

    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
