"""Heat catastrophe model for five European data centre hubs.

  python catmodel.py --data temperature.csv     run the model and write the report
  python catmodel.py --selftest                 check the code on synthetic data

Version A: hubs independent.  Version B: hubs linked by a t-copula.
Stage 1: direct losses.       Stage 2: work moves between hubs and can overload them.
Insurance: premium and capital for full cover, and the price of an excess-of-loss layer.
"""
import argparse, re, sqlite3, sys, tempfile
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import minimize

HERE = Path(__file__).resolve().parent
WEEKS = 13                                   # 7-day blocks from 1 June; the last one has 8 days, so all 92 days are used
BASE = dict(
    q=0.90,                                  # extreme threshold (quantile of weekly maxima)
    copula="t",
    p_design=0.01, p_plus3=0.10,             # ASSUMED failed share at D and at D + 3 degC
    cost=0.44,                               # USD m per failed MW (Prometheus, London 2022)
    move=0.30, spare=0.05, overload=0.50,    # ASSUMED stage 2 parameters
    now=2026, design_years=(1980, 2010),
    local=0.0,                               # extra degC at the site from data centre waste heat
    coc=0.0475,                              # cost of capital, Solvency II review (from 30 Jan 2027)
    multiple=2.27,                           # cat bond spread / expected loss, Artemis Q3 2026
)

# ---------------------------------------------------------------- data
def load_temperature(path, hubs):
    """Read an Open-Meteo CSV (one or many locations) -> DataFrame date x hub."""
    blocks = [b.strip().splitlines() for b in re.split(r"\n\s*\n", Path(path).read_text(encoding="utf-8-sig").replace("\r", "")) if b.strip()]
    if len(blocks) < 2:
        raise ValueError(f"{path}: expected an Open-Meteo CSV with a location table and a data table")
    from io import StringIO
    loc, dat = (pd.read_csv(StringIO("\n".join(b))) for b in blocks[:2])
    for d in (loc, dat):
        if "location_id" not in d: d["location_id"] = 0
    tcol = [c for c in dat if c.startswith("temperature_2m_max")]
    if not tcol: raise ValueError(f"{path}: no temperature_2m_max column")
    if "F" in tcol[0].split("(")[-1]: raise ValueError(f"{path}: temperatures are in Fahrenheit, download in Celsius")
    out = {}
    for _, h in hubs.iterrows():
        dist = np.hypot(loc.latitude - h.latitude, (loc.longitude - h.longitude) * np.cos(np.radians(h.latitude)))
        k = dist.idxmin()
        if dist[k] > 0.35: continue
        d = dat[dat.location_id == loc.location_id[k]]
        out[h.hub] = pd.Series(d[tcol[0]].to_numpy(float), pd.to_datetime(d.time))
    return pd.DataFrame(out)

def weekly_maxima(daily):
    """-> years (n,), array (n_years, 13, n_hubs). Incomplete summers are refused, not filled."""
    s = daily[daily.index.month.isin([6, 7, 8])]
    years, rows = [], []
    for y, g in s.groupby(s.index.year):
        if len(g) != 92 or g.isna().any().any(): 
            print(f"note: summer {y} is incomplete and is left out"); continue
        wk = np.minimum(np.arange(92) // 7, WEEKS - 1)
        rows.append(g.groupby(wk).max().to_numpy()); years.append(y)
    return np.array(years), np.array(rows)

# ---------------------------------------------------------------- hazard
def fit_trend(years, x):
    """Linear warming trend of the summer mean of weekly maxima, per hub."""
    m = x.mean(axis=1)
    b = np.array([np.polyfit(years, m[:, j], 1) for j in range(x.shape[2])])
    return b[:, 0], b[:, 1]                  # slope, intercept

def fit_marginal(sample, q):
    s = np.sort(sample); u = np.quantile(s, q); exc = s[s > u] - u
    def nll(t):                              # GPD likelihood, shape kept in a physical range
        xi, sg = t[0], np.exp(t[1]); z = 1 + xi * exc / sg
        if z.min() <= 0 or not -0.9 < xi < 0.5: return 1e10
        return len(exc) * np.log(sg) + ((1 + 1 / xi) * np.log(z).sum() if abs(xi) > 1e-6 else exc.sum() / sg)
    r = min((minimize(nll, [x0, np.log(exc.mean())], method="Nelder-Mead") for x0 in (-0.2, 0.05)), key=lambda r: r.fun)
    return dict(sorted=s, u=u, zeta=len(exc) / len(s), xi=r.x[0], sigma=float(np.exp(r.x[1])))

def quantile(m, p):
    """Inverse distribution: empirical below the threshold, GPD above it."""
    body = np.interp(p, np.linspace(0, 1, len(m["sorted"])), m["sorted"])
    tail = np.clip((1 - p) / m["zeta"], 1e-12, 1)
    xi, sg = m["xi"], m["sigma"]
    g = m["u"] + (sg * (tail ** -xi - 1) / xi if abs(xi) > 1e-6 else -sg * np.log(tail))
    return np.where(p > 1 - m["zeta"], g, np.minimum(body, m["u"]))

def fit_copula(obs, kind):
    """obs (n, hubs). Correlation from Kendall's tau, then degrees of freedom by likelihood."""
    n, d = obs.shape
    R = np.eye(d)
    for i in range(d):
        for j in range(i):
            R[i, j] = R[j, i] = np.sin(np.pi / 2 * stats.kendalltau(obs[:, i], obs[:, j])[0])
    w, v = np.linalg.eigh(R); R = v @ np.diag(np.maximum(w, 1e-4)) @ v.T
    R /= np.sqrt(np.outer(np.diag(R), np.diag(R)))
    if kind == "normal": return R, np.inf
    U = stats.rankdata(obs, axis=0) / (n + 1); Ri = np.linalg.inv(R)
    def ll(nu):
        t = stats.t.ppf(U, nu)
        lg = stats.multivariate_t.logpdf(t, np.zeros(d), R, nu) - stats.t.logpdf(t, nu).sum(axis=1)
        return lg.sum()
    grid = np.array([2, 3, 4, 5, 6, 8, 10, 15, 20, 30, 50, 100.])
    return R, float(grid[np.argmax([ll(g) for g in grid])])

def draw_uniform(n, d, rng, link=None):
    if link is None: return rng.random((n, d))
    R, nu = link
    z = rng.standard_normal((n, d)) @ np.linalg.cholesky(R).T
    if np.isinf(nu): return stats.norm.cdf(z)
    return stats.t.cdf(z / np.sqrt(rng.chisquare(nu, n) / nu)[:, None], nu)

def fit(years, x, par):
    """Everything the simulation needs, estimated from data only."""
    slope, icpt = fit_trend(years, x)
    anom = x - (icpt + slope * years[:, None])[:, None, :]
    flat = anom.reshape(-1, x.shape[2])
    marg = [fit_marginal(flat[:, j], par["q"]) for j in range(x.shape[2])]
    a, b = par["design_years"]; old = x[(years >= a) & (years <= b)]
    pw = 1 - (1 - 1 / 50) ** (1 / WEEKS)     # weekly probability of a 1-in-50-year level
    design = np.array([float(quantile(fit_marginal(old[:, :, j].ravel(), par["q"]), np.array(1 - pw))) for j in range(x.shape[2])])
    return dict(slope=slope, icpt=icpt, marg=marg, link=fit_copula(flat, par["copula"]), design=design, anom=anom)

def simulate(mod, par, n_years, seed, linked, year=None):
    d = len(mod["marg"]); rng = np.random.default_rng(seed)
    u = draw_uniform(n_years * WEEKS, d, rng, mod["link"] if linked else None)
    lvl = mod["icpt"] + mod["slope"] * (year or par["now"]) + par["local"]
    return np.stack([quantile(m, u[:, j]) + lvl[j] for j, m in enumerate(mod["marg"])], axis=1).reshape(n_years, WEEKS, d)

# ---------------------------------------------------------------- loss
def failed_share(t, design, par):
    lo, hi = (np.log(p / (1 - p)) for p in (par["p_design"], par["p_plus3"]))
    return np.where(t >= design, 1 / (1 + np.exp(-(lo + (hi - lo) * (t - design) / 3))), 0.0)

def weekly_loss(t, mod, cap, par, stage):
    """USD m per week. t (..., hubs)."""
    f = failed_share(t, mod["design"], par) * cap
    F = f.sum(-1)
    if stage == 1: return F * par["cost"]
    cool = np.clip((mod["design"] - t) / 5, 0, 1)        # spare capacity vanishes as heat nears design level
    S = (par["spare"] * (cap - f) * cool).sum(-1)
    want = par["move"] * F
    return (F - np.minimum(want, S) + par["overload"] * np.maximum(want - S, 0)) * par["cost"]

def rp(loss, n):                                         # 1-in-n-year loss
    return np.sort(loss)[::-1][len(loss) // n - 1]

def run_case(mod, cap, par, n_years, seed=1):
    out = {}
    for v, linked in (("A", False), ("B", True)):
        t = simulate(mod, par, n_years, seed, linked)
        for st in (1, 2): out[st, v] = weekly_loss(t, mod, cap, par, st).sum(axis=1)
    return out

def gap(res, st=1, n=100):
    a = rp(res[st, "A"], n)
    return rp(res[st, "B"], n) / a if a > 0 else np.nan

# ---------------------------------------------------------------- insurance
def price(res, par, stage=1):
    """Price the same contracts with each version's losses. Assumes the outage cost is fully insured.

    Full cover: premium = average loss + cost of capital x (1-in-200 loss - average loss).
    Layer:      pays losses between B's 1-in-50 and 1-in-200 level; price = market multiple x expected loss.
    """
    lo, hi = rp(res[stage, "B"], 50), rp(res[stage, "B"], 200)
    rows = []
    for v in "AB":
        l = res[stage, v]; aal, cap200 = l.mean(), rp(l, 200)
        el = np.clip(l - lo, 0, hi - lo).mean() if hi > lo else np.nan
        rows.append(dict(version=v, average_loss=aal, capital_1in200=cap200, full_cover_premium=aal + par["coc"] * (cap200 - aal),
                         layer_expected_loss=el, layer_price=par["multiple"] * el, layer_rate_on_line_pct=100 * par["multiple"] * el / (hi - lo) if hi > lo else np.nan))
    return pd.DataFrame(rows).set_index("version"), lo, hi

# ---------------------------------------------------------------- evaluation
def validate(years, x, par, split=2010, q=0.95, n_sim=200_000):
    """Fit up to `split`, then predict the later summers."""
    tr, te = years <= split, years > split
    m = fit(years[tr], x[tr], par); d = x.shape[2]
    lim = np.array([float(quantile(k, np.array(q))) for k in m["marg"]])
    hot = x[te] - (m["icpt"] + m["slope"] * years[te][:, None])[:, None, :] > lim
    n = hot.shape[0] * WEEKS
    hub = pd.DataFrame(dict(expected=n * (1 - q), observed=hot.sum((0, 1))))
    rng = np.random.default_rng(7)
    # 90% range for the count: refit trend and level on resampled training summers, then add sampling noise
    sim = {v: simulate(m, par, 4000, 5, l) for v, l in (("A", False), ("B", True))}; now = m["icpt"] + m["slope"] * par["now"]
    cnt, c3 = [], {"A": [], "B": []}; ytr, xtr = years[tr], x[tr]
    for _ in range(200):
        k = rng.integers(0, len(ytr), len(ytr)); sl, ic = fit_trend(ytr[k], xtr[k])
        lb = np.quantile((xtr[k] - (ic + sl * ytr[k][:, None])[:, None, :]).reshape(-1, d), q, axis=0)
        shift = (ic + sl * years[te][:, None] + lb) - (m["icpt"] + m["slope"] * years[te][:, None])   # limit in anomaly units, per test summer
        for v in "AB":
            pick = sim[v][rng.integers(0, 4000, hot.shape[0])] - now                                  # one simulated summer per test summer
            h = pick > shift[:, None, :]; c3[v].append([(h.sum(2) >= z).sum() for z in (2, 3, 4)])
            if v == "B": cnt.append(h.sum((0, 1)))
    lo, hi = np.percentile(cnt, [5, 95], axis=0); hub["range_90"] = [f"{a:.0f} to {b:.0f}" for a, b in zip(lo, hi)]
    hub["inside_range"] = ["yes" if a <= o <= b else "NO" for a, b, o in zip(lo, hi, hub.observed)]
    k3 = {v: (draw_uniform(n_sim, d, rng, l) > q).sum(1) for v, l in (("A", None), ("B", m["link"]))}
    joint = pd.DataFrame([dict(hubs_hot=f"{k} or more", observed=int((hot.sum(2) >= k).sum()),
                               version_A=n * (k3["A"] >= k).mean(), version_B=n * (k3["B"] >= k).mean(),
                               **{f"range_{v}": "{:.0f} to {:.0f}".format(*np.percentile(np.array(c3[v])[:, k - 2], [5, 95])) for v in "AB"}) for k in (2, 3, 4)])
    return hub, joint, n, int(te.sum())

def joint_history(mod, q=0.95, n_sim=400_000):
    """Weeks with several hubs above their own 95% level: full record against both versions."""
    an = mod["anom"].reshape(-1, len(mod["marg"])); hot = (an > np.quantile(an, q, axis=0)).sum(1); rng = np.random.default_rng(9)
    u = {v: (draw_uniform(n_sim, an.shape[1], rng, l) > q).sum(1) for v, l in (("A", None), ("B", mod["link"]))}
    rng90 = {}                                                       # 90% range of the count in a record of the same length
    for v, l in (("A", None), ("B", mod["link"])):
        cnt = []
        for _ in range(2000):
            z = draw_uniform(len(an), an.shape[1], rng, l); n = (z > np.quantile(z, q, axis=0)).sum(1); cnt.append([(n >= k).sum() for k in (2, 3, 4, 5)])
        rng90[v] = np.percentile(cnt, [5, 95], axis=0)
    return pd.DataFrame([dict(hubs_hot=f"{k} or more", observed=int((hot >= k).sum()), version_A=len(an) * (u["A"] >= k).mean(), range_A="{:.0f} to {:.0f}".format(*rng90["A"][:, i]),
                              version_B=len(an) * (u["B"] >= k).mean(), range_B="{:.0f} to {:.0f}".format(*rng90["B"][:, i])) for i, k in enumerate((2, 3, 4, 5))])

def second_method(years, x, mod, cap, par, n_years=200_000, seed=5):
    """The same A/B comparison without extreme-value fit or copula: resample real weeks, per hub (A) or all hubs together (B).
    Then the main model again with recent summers left out."""
    w = mod["anom"].reshape(-1, len(cap)) + mod["icpt"] + mod["slope"] * par["now"]; rng = np.random.default_rng(seed); size = (n_years, WEEKS)
    b = weekly_loss(w[rng.integers(0, len(w), size)], mod, cap, par, 1).sum(1)
    a = weekly_loss(np.stack([w[rng.integers(0, len(w), size), j] for j in range(len(cap))], -1), mod, cap, par, 1).sum(1)
    rows = [dict(check="Real weeks resampled, no copula", A_rp100=rp(a, 100), B_rp100=rp(b, 100), ratio=rp(b, 100) / rp(a, 100))]
    for name, drop in (("Without summer 2025", [2025]), ("Without summer 2026", [2026]), ("Without 2025 and 2026", [2025, 2026])):
        k = ~np.isin(years, drop); r = run_case(fit(years[k], x[k], par), cap, par, 100_000)
        rows.append(dict(check=name, A_rp100=rp(r[1, "A"], 100), B_rp100=rp(r[1, "B"], 100), ratio=gap(r)))
    return pd.DataFrame(rows)

def replay(years, x, mod, cap, par, targets):
    rows = []
    for y in targets:
        if y not in years: continue
        t = x[list(years).index(y)]; L = weekly_loss(t, mod, cap, par, 1); w = int(L.argmax()) if L.max() > 0 else int((t - mod["design"]).max(1).argmax())
        f = failed_share(t[w], mod["design"], par)
        rows.append(dict(year=y, week_from=f"{pd.Timestamp(y, 6, 1) + pd.Timedelta(days=7 * w):%d %b}", hubs_above_design=int((f > 0).sum()),
                         capacity_failed_pct=100 * (f * cap).sum() / cap.sum(), loss_usd_m=L[w]))
    return pd.DataFrame(rows)

SENS = [("Extreme threshold 85%", dict(q=.85)), ("Extreme threshold 95%", dict(q=.95)), ("Normal copula", dict(copula="normal")),
        ("Low failure curve", dict(p_design=.005, p_plus3=.05)), ("High failure curve", dict(p_design=.02, p_plus3=.20)),
        ("Half cost per MW", dict(cost=.22)), ("Double cost per MW", dict(cost=.88)), ("Equal capacity in all hubs", dict(equal=True)),
        ("Stage 2: little can move", dict(move=.1)), ("Stage 2: more can move", dict(move=.5)),
        ("Stage 2: less spare capacity", dict(spare=.02)), ("Stage 2: more spare capacity", dict(spare=.10))]

def sensitivity(years, x, cap, n_years):
    rows = []
    for name, ch in [("Base case", {})] + SENS:
        par = {**BASE, **{k: v for k, v in ch.items() if k != "equal"}}
        c = np.full_like(cap, cap.mean()) if ch.get("equal") else cap
        r = run_case(fit(years, x, par), c, par, n_years)
        rows.append(dict(case=name, A_rp100=rp(r[1, "A"], 100), B_rp100=rp(r[1, "B"], 100), gap_stage1=gap(r, 1), gap_stage2=gap(r, 2)))
    return pd.DataFrame(rows)

YEARS, LOCAL = (2026, 2035, 2050), (0.0, 0.8, 2.2)      # waste heat: none, mean and maximum measured by Sailor et al. 2026 (Phoenix)

def scenarios(years, x, cap, par, n_years, reps, seed=21):
    """Future climate (today's trend continues) and waste heat. Cooling and capacity stay as today unless `upgrade` is set."""
    def one(mod, y, l, up, n, sd, linked=True):
        t = simulate(mod, {**par, "now": y, "local": l}, n, sd, linked)
        return weekly_loss(t, {**mod, "design": mod["design"] + up}, cap, par, 1).sum(axis=1)
    mod = fit(years, x, par); rng = np.random.default_rng(seed); cases = [(y, l, 0.0) for y in YEARS for l in LOCAL] + [(2035, 0.8, 3.0), (2050, 0.8, 3.0)]
    boot = []
    for i in range(reps):
        k = np.sort(rng.integers(0, len(years), len(years)))
        try: m = fit(years[k], x[k], par); boot.append([rp(one(m, *c, 10_000, 500 + i), 100) for c in cases])
        except (ValueError, np.linalg.LinAlgError): pass
    lo, hi = np.percentile(boot, [5, 95], axis=0); rows = []
    for j, c in enumerate(cases):
        a, b = one(mod, *c, n_years, 1, False), one(mod, *c, n_years, 1)
        rows.append(dict(year=c[0], waste_heat_c=c[1], cooling_upgrade_c=c[2], average_loss=b.mean(), A_rp100=rp(a, 100), B_rp100=rp(b, 100), B_range_90=f"{lo[j]:,.0f} to {hi[j]:,.0f}", gap=rp(b, 100) / rp(a, 100)))
    return pd.DataFrame(rows)

def cover_split(mod, cap, par, n_years, seed=1):
    """Weather-only cover, hubs linked. Insured = loss the weather alone would cause; retained = the extra loss from waste heat.

    The same simulated weather is used for both, so insured + retained = total in every year.
    """
    prem = lambda l: l.mean() + par["coc"] * (rp(l, 200) - l.mean()); rows = []
    for y in YEARS:
        w = simulate(mod, {**par, "now": y, "local": 0.0}, n_years, seed, True); ins = weekly_loss(w, mod, cap, par, 1).sum(axis=1)
        for l in LOCAL[1:]:
            tot = weekly_loss(w + l, mod, cap, par, 1).sum(axis=1); keep = tot - ins
            rows.append(dict(year=y, waste_heat_c=l, average_total=tot.mean(), average_insured=ins.mean(), average_retained=keep.mean(), retained_pct=100 * keep.mean() / tot.mean(),
                             weather_1in200=rp(ins, 200), premium_weather_only=prem(ins), all_heat_1in200=rp(tot, 200), premium_all_heat=prem(tot), retained_rp100=rp(keep, 100)))
    return pd.DataFrame(rows)

def rules(mod, cap, par, n_years, year=2035, heat=0.8, seed=1):
    """What future rules could change, hubs linked: waste heat reuse and stronger cooling. Applied to all hubs, as an illustration."""
    cases = [("No new rules", 1.0, 0.0), ("20% of waste heat reused", .8, 0.0), ("50% of waste heat reused", .5, 0.0), ("Cooling built for 1 degC more", 1.0, 1.0),
             ("Cooling built for 2 degC more", 1.0, 2.0), ("20% reused and cooling 1 degC more", .8, 1.0)]
    w = simulate(mod, {**par, "now": year, "local": 0.0}, n_years, seed, True); rows = []
    for name, k, up in cases:
        l = weekly_loss(w + heat * k, {**mod, "design": mod["design"] + up}, cap, par, 1).sum(axis=1)
        rows.append(dict(rule=name, average_loss=l.mean(), rp100=rp(l, 100), rp200=rp(l, 200), premium=l.mean() + par["coc"] * (rp(l, 200) - l.mean())))
    d = pd.DataFrame(rows); d["rp100_change_pct"] = 100 * (d.rp100 / d.rp100[0] - 1); return d

def bootstrap_gap(years, x, cap, par, reps, n_years, seed=11):
    """Resample whole summers, refit everything, recompute the gap and the underpricing (%)."""
    rng = np.random.default_rng(seed); g = []
    for i in range(reps):
        k = np.sort(rng.integers(0, len(years), len(years)))
        try:
            r = run_case(fit(years[k], x[k], par), cap, par, n_years, seed=100 + i); p = price(r, par)[0]; low = 100 * (1 - p.loc["A"] / p.loc["B"])
            g.append([gap(r, 1), gap(r, 2), low.full_cover_premium, low.capital_1in200, low.layer_price])
        except (ValueError, np.linalg.LinAlgError): pass
    return np.array(g)

def save_sql(res, path):
    Path(path).unlink(missing_ok=True)
    con = sqlite3.connect(path)
    for (st, v), l in res.items():
        pd.DataFrame(dict(stage=st, version=v, sim_year=np.arange(1, len(l) + 1), loss_musd=l)).to_sql("annual_loss", con, if_exists="append", index=False)
    text = (HERE / "queries.sql").read_text(); out = {}
    for part in text.split("-- name:")[1:]:
        name, sql = part.split("\n", 1); out[name.strip()] = pd.read_sql(sql, con)
    con.close(); return out

# ---------------------------------------------------------------- report
def chart(res, pr, lo, hi, path, note=""):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, soft, grid = "#191919", "#666666", "#e4e4e4"; col = dict(A="#257de0", B="#f47230"); name = dict(A="A: hubs independent", B="B: hubs linked")
    plt.rcParams.update({"font.size": 11, "text.color": ink, "axes.labelcolor": soft, "xtick.color": soft, "ytick.color": soft})
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(11.5, 5), gridspec_kw=dict(width_ratios=[2.1, 1], wspace=.28))
    for v in "AB":
        l = np.sort(res[1, v])[::-1]; T = len(l) / np.arange(1, len(l) + 1); k = (T >= 3) & (T <= 500)
        ax.plot(T[k], l[k], color=col[v], lw=2, label=name[v])
        ax.plot(100, rp(res[1, v], 100), "o", ms=8, color=col[v], mec="white", mew=2)
        ax.annotate(f"${rp(res[1, v], 100):,.0f}m", (100, rp(res[1, v], 100)), xytext=(-8, 9) if v == "B" else (8, -16), textcoords="offset points", ha="right" if v == "B" else "left", color=ink)
    ax.set_xscale("log"); ax.set_xticks([5, 10, 20, 50, 100, 200, 500], [5, 10, 20, 50, 100, 200, 500]); ax.minorticks_off()
    ax.set_xlabel("Return period, years"); ax.set_ylabel("Annual loss, USD million"); ax.set_ylim(0); ax.legend(frameon=False, loc="upper left")
    ax.set_title("Annual loss by return period", loc="left", fontsize=12, fontweight="bold")
    bx.bar(["A", "B"], pr.layer_price, width=.5, color=[col["A"], col["B"]])
    for i, y in enumerate(pr.layer_price): bx.annotate(f"${y:,.2f}m", (i, y), xytext=(0, 5), textcoords="offset points", ha="center")
    bx.set_title("Reinsurance layer price", loc="left", fontsize=12, fontweight="bold"); bx.set_ylabel("USD million per year"); bx.margins(y=.15)
    bx.set_xlabel(f"Layer pays losses from \\${lo:,.0f}m to \\${hi:,.0f}m")
    for a in (ax, bx):
        a.spines[["top", "right"]].set_visible(False); a.spines[["left", "bottom"]].set_color("#c4c4c4"); a.grid(axis="y", color=grid, lw=.8); a.set_axisbelow(True); a.tick_params(length=0)
    if note: fig.text(.5, .97, note, ha="center", color="#d03b3b", fontweight="bold")
    fig.savefig(path, dpi=160, bbox_inches="tight", facecolor="white"); plt.close(fig)

def chart_scenarios(sc, path, note=""):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, soft = "#191919", "#666666"; col = ["#84b9f3", "#257de0", "#0e3d7e"]; name = ["No waste heat", "+0.8°C waste heat", "+2.2°C waste heat"]
    plt.rcParams.update({"font.size": 11, "text.color": ink, "axes.labelcolor": soft, "xtick.color": soft, "ytick.color": soft})
    fig, ax = plt.subplots(figsize=(9, 5)); d = sc[sc.cooling_upgrade_c == 0]
    for i, l in enumerate(LOCAL):
        v = d[d.waste_heat_c == l].B_rp100.to_numpy(); X = np.arange(len(YEARS)) + (i - 1) * .27
        ax.bar(X, v, width=.25, color=col[i], label=name[i])
        for a, b in zip(X, v): ax.annotate(f"\\${b:,.0f}m", (a, b), xytext=(0, 4), textcoords="offset points", ha="center", fontsize=10)
    ax.set_xticks(range(len(YEARS)), [f"{y} climate" for y in YEARS]); ax.set_ylabel("1-in-100-year loss, USD million"); ax.legend(frameon=False, loc="upper left"); ax.margins(y=.12)
    ax.set_title("1-in-100-year loss with hubs linked, if cooling is not upgraded", loc="left", fontsize=12, fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False); ax.spines[["left", "bottom"]].set_color("#c4c4c4"); ax.grid(axis="y", color="#e4e4e4", lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0)
    if note: fig.text(.5, .97, note, ha="center", color="#d03b3b", fontweight="bold")
    fig.savefig(path, dpi=160, bbox_inches="tight", facecolor="white"); plt.close(fig)

def md(df, digits=2, index=False):
    d = df.reset_index() if index else df
    f = lambda v: f"{v:,.{digits}f}" if isinstance(v, (float, np.floating)) else str(v)
    return "\n".join(["| " + " | ".join(map(str, d.columns)) + " |", "|" + " --- |" * d.shape[1]] + ["| " + " | ".join(f(v) for v in r) + " |" for r in d.itertuples(index=False)])

def run(data, out, n_years=100_000, reps=200, note=""):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); par = dict(BASE)
    hubs = pd.read_csv(HERE / "exposure.csv"); daily = load_temperature(data, hubs)
    missing = [h for h in hubs.hub if h not in daily]
    if missing: raise ValueError(f"no temperature data for: {', '.join(missing)}")
    cap = hubs.capacity_mw.to_numpy(float); years, x = weekly_maxima(daily)
    if len(years) < 35: raise ValueError(f"only {len(years)} complete summers found; the model needs at least 35")
    mod = fit(years, x, par); res = run_case(mod, cap, par, n_years); sql = save_sql(res, out / "results.db")
    pr, lo, hi = price(res, par); pr2, lo2, hi2 = price(res, par, 2)
    A0, B0 = pr.loc["A"], pr.loc["B"]
    hub_v, joint, n_wk, n_te = validate(years, x, par); hub_v.insert(0, "hub", hubs.hub)
    rep = replay(years, x, mod, cap, par, [2003, 2018, 2019, 2022, 2025, 2026]); sens = sensitivity(years, x, cap, max(n_years // 2, 20_000))
    bs = bootstrap_gap(years, x, cap, par, reps, 20_000); ci = np.nanpercentile(bs, [5, 95], axis=0)
    top = rep.loc[rep.loss_usd_m.idxmax()]; back = {v: 1 / max((res[1, v] >= top.loss_usd_m).mean(), 1e-9) for v in "AB"}
    low = pd.DataFrame(dict(measure=["Premium for full cover", "Capital, 1-in-200 loss", "Reinsurance layer"], priced_with_A=[A0.full_cover_premium, A0.capital_1in200, A0.layer_price],
                            priced_with_B=[B0.full_cover_premium, B0.capital_1in200, B0.layer_price]))
    low["too_low_pct"] = 100 * (1 - low.priced_with_A / low.priced_with_B); low["range_90_pct"] = [f"{a:.0f} to {b:.0f}" for a, b in ci[:, 2:].T]
    half = {k: v[: n_years // 2] for k, v in res.items()}
    summ = pd.DataFrame(dict(hub=hubs.hub, capacity_mw=cap, warming_c_per_decade=10 * mod["slope"], design_temp_c=mod["design"],
                             now_1in50_c=[float(quantile(m, np.array(1 - (1 - (1 - 1 / 50) ** (1 / WEEKS))))) + mod["icpt"][j] + mod["slope"][j] * par["now"] for j, m in enumerate(mod["marg"])], gpd_shape=[m["xi"] for m in mod["marg"]]))
    R = pd.DataFrame(mod["link"][0], index=hubs.hub, columns=hubs.hub)
    sc = scenarios(years, x, cap, par, n_years, max(reps // 2, 5)); chart_scenarios(sc, out / "chart_future.png", note)
    split = cover_split(mod, cap, par, n_years); rule = rules(mod, cap, par, n_years)
    chart(res, pr, lo, hi, out / "chart.png", note)
    A, B = pr.loc["A"], pr.loc["B"]; under = 100 * (1 - A.layer_price / B.layer_price)
    txt = f"""# Results
{("**" + note + "**" + chr(10)) if note else ""}
Data: {years[0]} to {years[-1]}, {len(years)} summers. {n_years:,} simulated years. Losses in USD million.

**1-in-100-year loss: {rp(res[1,'A'],100):,.1f} (A, independent) and {rp(res[1,'B'],100):,.1f} (B, linked). Gap: {gap(res):.2f} times (90% range {ci[0,0]:.2f} to {ci[1,0]:.2f}).**

![Chart](chart.png)

## Losses
{md(sql['average_annual_loss'].merge(sql['return_period_loss']).merge(sql['years_with_loss']))}

Stage 2 gap: {gap(res,2):.2f} times (90% range {ci[0,1]:.2f} to {ci[1,1]:.2f}).

## Insurance (stage 1)
{md(pr, 3, True)}

The layer pays losses between {lo:,.1f} and {hi:,.1f}. Priced as independent, it is {under:.0f}% too cheap.

How far too low each figure is if hubs are treated as independent:

{md(low, 1)}

## Insurance (stage 2)
{md(pr2, 3, True)}

The layer pays losses between {lo2:,.1f} and {hi2:,.1f}.

## Future climate and waste heat (stage 1)
{md(sc, 1)}

![Future](chart_future.png)

## Cover for weather only
The insurer pays the loss that the weather alone would cause. The owner keeps the extra loss from waste heat.

{md(split, 1)}

## Future rules (2035 climate, +0.8 degC waste heat)
{md(rule, 1)}

## Hubs
{md(summ)}

Link (correlation) between hubs; t-copula degrees of freedom: {mod['link'][1]:g}

{md(R, 2, True)}

## Checks
1. Weeks above the predicted 95% level, {n_te} test summers after 2010 ({n_wk} weeks):

{md(hub_v)}

2. Weeks with several hubs hot together, same test summers:

{md(joint)}

3. Average loss, A against B: {A.average_loss:.3f} and {B.average_loss:.3f}
4. Past heatwaves:

{md(rep)}

A year as costly as the {top.year} week is a 1-in-{back['A']:.0f}-year event in A and 1-in-{back['B']:.0f} in B.

5. Weeks with several hubs hot together, full record:

{md(joint_history(mod), 1)}

6. Second method and recent summers left out:

{md(second_method(years, x, mod, cap, par))}

7. 1-in-100 loss with half the simulated years: A {rp(half[1,'A'],100):,.1f}, B {rp(half[1,'B'],100):,.1f}

## Sensitivity
{md(sens)}
"""
    (out / "report.md").write_text(txt); return dict(res=res, mod=mod, pr=pr, joint=joint, hub=hub_v, sens=sens, bs=bs, rule=rule, sc=sc, split=split, rep=rep, text=txt)

# ---------------------------------------------------------------- self-test
def synthetic(path, corr, seed=3, years=range(1980, 2027)):
    """Made-up temperatures in Open-Meteo format with a known link between hubs."""
    hubs = pd.read_csv(HERE / "exposure.csv"); rng = np.random.default_rng(seed); d = len(hubs)
    t = pd.date_range(f"{years[0]}-01-01", f"{years[-1]}-08-31"); n = len(t)
    L = np.linalg.cholesky(np.full((d, d), corr) + (1 - corr) * np.eye(d)); e = np.zeros((n, d)); z = rng.standard_normal((n, d)) @ L.T
    for i in range(1, n): e[i] = .7 * e[i - 1] + z[i] * np.sqrt(1 - .49)
    doy = t.dayofyear.to_numpy(); base = 15 + 9 * np.sin(2 * np.pi * (doy - 110) / 365) + .04 * (t.year - 1980)
    v = base.to_numpy()[:, None] + np.array([2, 0, -1, 2, -4]) + 3.8 * e
    a = "location_id,latitude,longitude,elevation,utc_offset_seconds,timezone,timezone_abbreviation\n" + "".join(f"{i},{h.latitude + .05},{h.longitude - .05},50.0,0,GMT,GMT\n" for i, h in hubs.iterrows())
    b = "location_id,time,temperature_2m_max (°C)\n" + "".join("".join(f"{i},{s},{q:.1f}\n" for s, q in zip(t.strftime("%Y-%m-%d"), v[:, i])) for i in range(d))
    Path(path).write_text(a + "\n" + b, encoding="utf-8")

def selftest():
    ok = lambda c, m: print(("PASS " if c else "FAIL ") + m) or c
    r = []; par = dict(BASE)
    r.append(ok(np.allclose(failed_share(np.array([29.9, 30, 33]), 30., par), [0, .01, .10]), "failure curve: 0 below design, 1% at design, 10% at +3 degC"))
    g = np.random.default_rng(0); s = stats.genpareto.rvs(-.2, scale=2, size=60_000, random_state=g); m = fit_marginal(s, .9)
    r.append(ok(abs(m["xi"] + .2) < .04, f"extreme-value fit recovers shape -0.20 (got {m['xi']:.2f})"))
    r.append(ok(abs(np.mean(s > float(quantile(m, np.array(.999)))) - .001) < 4e-4, "1-in-1000 level is exceeded about 1 time in 1000"))
    R = np.array([[1, .6], [.6, 1]]); z = draw_uniform(8000, 2, g, (R, 4)); Rh, nu = fit_copula(z, "t")
    r.append(ok(abs(Rh[0, 1] - .6) < .04 and 3 <= nu <= 6, f"copula fit recovers correlation 0.60 and 4 degrees of freedom (got {Rh[0,1]:.2f}, {nu:g})"))
    mod = dict(design=np.array([30., 30.])); cap = np.array([1000., 1000.])
    hot, cool = np.array([33., 30.]), np.array([33., 20.])
    e = {**par, "move": .5, "spare": .08, "cost": 1.}
    r.append(ok(np.isclose(weekly_loss(cool, mod, cap, e, 2), 100 - 50), "stage 2: a cool hub absorbs the moved work (100 -> 50 MW)"))
    r.append(ok(np.isclose(weekly_loss(hot, mod, cap, e, 2), 110 + .5 * 55), "stage 2: a hot hub cannot, and overload adds loss (110 -> 137.5 MW)"))
    toy = {(1, "A"): np.r_[np.zeros(900), np.linspace(1, 100, 100)], (1, "B"): np.r_[np.zeros(900), np.linspace(2, 200, 100)]}
    p, lo, hi = price(toy, par); r.append(ok(np.isclose(p.loc["B", "average_loss"], 2 * p.loc["A", "average_loss"]) and p.loc["B", "layer_price"] > p.loc["A", "layer_price"], "pricing: larger losses give a larger price"))
    with tempfile.TemporaryDirectory() as d:
        gaps = {}
        for c in (0., .8):
            f = Path(d) / f"s{c}.csv"; synthetic(f, c); q = run(f, Path(d) / f"o{c}", 40_000, 5, "SYNTHETIC TEST DATA")
            gaps[c] = gap(q["res"]); a, b = q["pr"].average_loss
            sq = pd.read_sql("SELECT AVG(loss_musd) v FROM annual_loss WHERE stage=1 AND version='B'", sqlite3.connect(Path(d) / f"o{c}/results.db")).v[0]
            r.append(ok(abs(a / b - 1) < .12, f"data link {c}: average loss equal in A and B ({a:.2f}, {b:.2f})")); r.append(ok(np.isclose(sq, b), f"data link {c}: SQL and Python agree"))
            ins, cov = [], Path(d) / "c.csv"
        for sd in range(20):
            synthetic(cov, .7, seed=100 + sd); y, x = weekly_maxima(load_temperature(cov, pd.read_csv(HERE / "exposure.csv")))
            ins += list(validate(y, x, par, n_sim=1000)[0].inside_range == "yes")
        r.append(ok(np.mean(ins) > .8, f"hold-out range covers the truth in {100 * np.mean(ins):.0f}% of cases (target 90%)"))
    v = q["sc"].set_index(["year", "waste_heat_c", "cooling_upgrade_c"]).B_rp100
    r.append(ok(v[2026, 0., 0.] < v[2026, .8, 0.] < v[2026, 2.2, 0.] and v[2026, .8, 0.] < v[2035, .8, 0.] < v[2050, .8, 0.] and v[2050, .8, 3.] < v[2050, .8, 0.], "scenarios: more heat raises the loss, better cooling lowers it"))
    w = q["rule"]; r.append(ok(np.isclose(w.rp100[0], q["sc"].query("year==2035 and waste_heat_c==0.8 and cooling_upgrade_c==0").B_rp100.iloc[0]) and (w.rp100[1:] < w.rp100[0]).all(), "rules: base case matches the 2035 scenario and every rule lowers the loss"))
    k = q["split"]; r.append(ok(np.allclose(k.average_insured + k.average_retained, k.average_total) and (k.average_retained > 0).all() and np.isclose(k.average_insured[0], q["pr"].average_loss["B"]), "weather-only cover: insured + retained = total, and insured equals the base loss"))
    r.append(ok(np.isclose(v[2026, 0., 0.], rp(q["res"][1, "B"], 100)), "scenario without changes equals the base result"))
    r.append(ok(gaps[0.] < 1.25 < gaps[.8], f"gap is near 1 without a link and larger with one ({gaps[0.]:.2f}, {gaps[.8]:.2f})"))
    print("ALL PASSED" if all(r) else "SOME TESTS FAILED"); return all(r)

if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--data", default="temperature.csv"); a.add_argument("--out", default="output"); a.add_argument("--years", type=int, default=100_000)
    a.add_argument("--bootstrap", type=int, default=200); a.add_argument("--selftest", action="store_true"); a = a.parse_args()
    if a.selftest: sys.exit(0 if selftest() else 1)
    try: print(run(a.data, a.out, a.years, a.bootstrap)["text"])
    except (ValueError, FileNotFoundError) as e: sys.exit(f"error: {e}")
