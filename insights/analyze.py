"""Все расчёты для отчёта. На входе — операции из выписок, на выходе — словарь для страницы."""
import re
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

WD = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]
WD_FULL = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]
WD_PL = ["по понедельникам", "по вторникам", "по средам", "по четвергам", "по пятницам", "по субботам", "по воскресеньям"]
INTERNAL = re.compile(r"внутренн\w* перевод|перевод себе|перевод с договора|между своими|между счетами|инвесткопилк|"
                      r"погашение (?:задолженности|кредита)|пополнение копилки|перевод на копилку", re.I)
NOT_MERCHANT = {"переводы людям", "наличные"}


# ---------- подготовка данных
def load_rules(path):
    rules = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line: continue
        cat, pat = line.split(":", 1)
        if pat.strip(): rules.append((cat.strip(), re.compile(pat.strip(), re.I)))
    return rules


def merchant(desc):
    s = re.sub(r"^Оплата (в|услуг)\s+", "", desc)
    s = re.sub(r"https?://|www\.|\.ru/?|\.com/?|\.net|\.io", " ", s)
    s = re.sub(r"\s+(MOSCOW|MOSKVA|Москва|SANKT-PETERBU\w*|St Petersburg|RUS|RU)\b.*$", "", s, flags=re.I)
    s = re.sub(r"[^0-9A-Za-zА-Яа-яЁё&]+", " ", s)
    toks = [t for t in s.split() if not t.isdigit() and len(t) > 1]
    name = " ".join(toks[:3]) or desc[:24]
    return name.title() if name.isupper() else name


def merge(files_rows):
    """Одна и та же операция может быть в нескольких выписках (пересекающиеся периоды) — берём её один раз."""
    best = {}
    for contract, rows in files_rows:
        cnt = Counter((contract, r["date"], r["time"], r["amount"], r["description"]) for r in rows)
        for k, n in cnt.items():
            best[k] = max(best.get(k, 0), n)
    out = [dict(contract=k[0], date=k[1], time=k[2], amount=k[3], description=k[4]) for k, n in best.items() for _ in range(n)]
    d = pd.DataFrame(out)
    d["dt"] = pd.to_datetime(d.date + " " + d.time.replace("", "12:00"), format="%d.%m.%Y %H:%M")
    return d.sort_values("dt").reset_index(drop=True)


def classify(d, rules):
    d = d.copy()
    d["internal"] = d.description.str.contains(INTERNAL)

    def cat(desc):
        for c, rx in rules:
            if rx.search(desc): return c
        return "прочее"
    d["category"] = d.description.map(cat)
    d["day"] = d.dt.dt.normalize()
    d["is_purchase"] = d.description.str.startswith("Оплата") & ~d.category.isin(NOT_MERCHANT)
    d["merchant"] = np.where(d.is_purchase, d.description.map(merchant), "")
    return d


# ---------- блоки отчёта
def overview(d, sp, inc):
    first, last = d.day.min(), d.day.max()
    days = (last - first).days + 1
    months = sp.groupby(sp.dt.dt.to_period("M")).a.sum()
    full = months.iloc[1:-1] if len(months) > 2 else months
    return {"from": first.strftime("%d.%m.%Y"), "to": last.strftime("%d.%m.%Y"), "days": int(days), "ops": int(len(d)),
            "spent": round(sp.a.sum()), "per_day": round(sp.a.sum() / days), "per_month": round(full.mean()),
            "income_per_month": round(inc.groupby(inc.dt.dt.to_period("M")).amount.sum().iloc[1:-1].mean())
            if inc.dt.dt.to_period("M").nunique() > 2 else round(inc.amount.sum() / max(days, 1) * 30.4),
            "purchases": int(sp.is_purchase.sum())}


def categories(sp):
    per_m = sp.groupby([sp.dt.dt.to_period("M"), "category"]).a.sum().unstack(fill_value=0)
    nmon = max(len(per_m), 1)
    tot = sp.groupby("category").a.sum().sort_values(ascending=False)
    top = list(tot.index[:7])
    months = [str(m) for m in per_m.index]
    stack = {c: [round(v) for v in per_m.get(c, pd.Series(0, index=per_m.index))] for c in top}
    rest = per_m.drop(columns=[c for c in top if c in per_m.columns]).sum(axis=1)
    if rest.sum() > 0: stack["остальное"] = [round(v) for v in rest]
    return {"rows": [{"category": c, "total": round(v), "per_month": round(v / nmon), "share": round(v / tot.sum() * 100, 1),
                      "count": int((sp.category == c).sum())} for c, v in tot.items()],
            "months": months, "stack": stack}


def daily_series(sp, start, end):
    return sp.groupby("day").a.sum().reindex(pd.date_range(start, end), fill_value=0.0)


def rhythm(sp, start, end):
    y = daily_series(sp, start, end)
    by_wd = [round(float(y[y.index.dayofweek == i].mean())) for i in range(7)]
    p = sp[sp.is_purchase]
    heat = [[int(((p.dt.dt.dayofweek == w) & (p.dt.dt.hour == h)).sum()) for h in range(24)] for w in range(7)]
    by_dom = y.groupby(y.index.day).mean()
    return {"by_weekday": by_wd, "heat": heat, "by_dom": [round(float(by_dom.get(i, 0))) for i in range(1, 32)],
            "avg": round(float(y.mean()))}


def habits(sp, last, top=10):
    p = sp[sp.is_purchase & (sp.day > last - pd.Timedelta(days=180))]
    rows = []
    for m, g in p.groupby("merchant"):
        days = sorted(set(g.day))
        if len(days) < 6: continue
        iv = np.diff(days).astype("timedelta64[D]").astype(int)
        rows.append({"merchant": m, "category": g.category.mode().iat[0], "count": int(len(g)),
                     "per_month": round(len(g) / 6, 1), "every_days": round(float(np.median(iv)), 1) if len(iv) else None,
                     "check": round(float(g.a.median())), "month_sum": round(g.a.sum() / 6),
                     "weekday": WD_FULL[int(g.dt.dt.dayofweek.mode().iat[0])], "hour": int(g.dt.dt.hour.median()),
                     "last": g.day.max().strftime("%d.%m")})
    return sorted(rows, key=lambda r: -r["count"])[:top]


def subscriptions(sp, last):
    """Регулярные списания: одна и та же сумма (±10%) примерно раз в месяц или раз в неделю, хотя бы 3 раза."""
    out = []
    for m, g in sp[sp.is_purchase].groupby("merchant"):
        if len(g) < 3: continue
        med = g.a.median()
        same = g[(g.a - med).abs() <= med * 0.1].drop_duplicates("day")
        if len(same) < 3: continue
        iv = np.diff(sorted(same.day)).astype("timedelta64[D]").astype(int)
        mi = float(np.median(iv))
        for lo, hi, name in ((26, 35, "раз в месяц"), (6, 8, "раз в неделю"), (350, 380, "раз в год")):
            if lo <= mi <= hi and (iv >= lo * 0.7).mean() > 0.7:
                nxt = same.day.max() + pd.Timedelta(days=round(mi))
                if nxt < last - pd.Timedelta(days=mi): break     # давно не списывается — видимо, отменена
                out.append({"merchant": m, "amount": round(float(same.a.median())), "period": name,
                            "per_month": round(float(same.a.median()) * 30.4 / mi), "next": nxt.strftime("%d.%m"),
                            "since": same.day.min().strftime("%m.%Y")})
                break
    return sorted(out, key=lambda r: -r["per_month"])


def tomorrow(sp, last, days=120):
    """Что, скорее всего, купишь завтра: по паузе с прошлой покупки и по дню недели."""
    t0 = last + pd.Timedelta(days=1)
    p = sp[sp.is_purchase & (sp.day > last - pd.Timedelta(days=days))]
    nwd = sum(1 for dd in pd.date_range(last - pd.Timedelta(days=days - 1), last) if dd.dayofweek == t0.dayofweek)
    rows = []
    for m, g in p.groupby("merchant"):
        ds = sorted(set(g.day))
        if len(ds) < 6 or (t0 - ds[-1]).days > 30: continue
        iv = np.diff(ds).astype("timedelta64[D]").astype(int); gap = (t0 - ds[-1]).days
        ge = iv[iv >= gap]
        if len(ge) < 3: continue
        wd_rate = len({x for x in ds if x.dayofweek == t0.dayofweek}) / max(nwd, 1)
        pr = 0.5 * float((ge == gap).mean()) + 0.5 * wd_rate
        bill = float(g.groupby("day").a.sum().median())
        rows.append({"merchant": m, "p": round(pr * 100), "bill": round(bill, -1), "exp": pr * bill})
    exp = round(sum(r["exp"] for r in rows), -1)
    rows = sorted([r for r in rows if r["p"] >= 25], key=lambda r: -r["p"])[:6]
    for r in rows: r.pop("exp")
    return {"date": t0.strftime("%d.%m"), "weekday": WD_FULL[t0.dayofweek], "rows": rows, "expected": exp}


def pace(sp, last):
    """Темп текущего месяца по категориям: сколько потрачено к этому числу против обычного к тому же числу."""
    month = last.to_period("M"); day = last.day
    cur = sp[sp.dt.dt.to_period("M") == month]
    prev = sp[(sp.dt.dt.to_period("M") < month) & (sp.dt.dt.to_period("M") >= month - 6)]
    if prev.empty: return {"rows": [], "day": day}
    nprev = prev.dt.dt.to_period("M").nunique()
    rows = []
    for c in sp.category.unique():
        pc = prev[(prev.category == c) & (prev.dt.dt.day <= day)]
        usual = pc.a.sum() / nprev
        now = cur[cur.category == c].a.sum()
        full = prev[prev.category == c].a.sum() / nprev
        if usual < 300 and now < 300: continue
        rows.append({"category": c, "now": round(now), "usual": round(usual), "month_usual": round(full),
                     "ratio": round(now / usual, 2) if usual > 0 else None})
    rows.sort(key=lambda r: -(r["now"] + r["usual"]))
    return {"rows": rows[:10], "day": day, "month": str(month), "months_base": int(nprev)}


def montecarlo(sp, last, horizon=30, n=20000, seed=7):
    """Прогноз трат на 30 дней: 20 000 вариантов, склеенных из настоящих недель последних 90 дней."""
    start = last - pd.Timedelta(days=89)
    y = daily_series(sp, start, last).values
    rng = np.random.default_rng(seed)
    blocks = np.lib.stride_tricks.sliding_window_view(y, 7)
    nb = int(np.ceil(horizon / 7))
    sims = blocks[rng.integers(0, len(blocks), size=(n, nb))].reshape(n, -1)[:, :horizon]
    cum = np.cumsum(sims, axis=1)
    q = lambda p: [round(float(v)) for v in np.percentile(cum, p, axis=0)]
    end = np.sort(cum[:, -1])
    hist, edges = np.histogram(end, bins=40)
    return {"days": horizon, "from": (last + pd.Timedelta(days=1)).strftime("%d.%m"),
            "p10": q(10), "p25": q(25), "p50": q(50), "p75": q(75), "p90": q(90),
            "paths": [[round(float(v)) for v in cum[i, ::1]] for i in rng.choice(n, 60, replace=False)],
            "end_sample": [round(float(v)) for v in end[::max(1, n // 1000)]],
            "hist": {"counts": hist.tolist(), "edges": [round(float(e)) for e in edges]},
            "naive": round(float(y.mean() * horizon))}


def changepoints(sp, last, weeks=30, top=4):
    end = last.normalize() - pd.Timedelta(days=last.weekday())
    idx = pd.date_range(end - pd.Timedelta(weeks=weeks), end - pd.Timedelta(weeks=1), freq="7D")
    if sp.day.min() > idx[0] + pd.Timedelta(weeks=4): idx = idx[idx >= sp.day.min()]
    out = []
    for cat, g in sp.groupby("category"):
        wk = g.day - pd.to_timedelta(g.day.dt.weekday, unit="D")
        y = g.groupby(wk).a.sum().reindex(idx, fill_value=0).values.astype(float)
        best = None
        for k in range(4, len(y) - 3):
            a, b = y[:k], y[k:]
            se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
            if se == 0: continue
            t = (b.mean() - a.mean()) / se
            if best is None or abs(t) > abs(best[0]): best = (t, k, a.mean(), b.mean())
        if not best: continue
        t, k, m0, m1 = best
        if abs(t) >= 3 and abs(m1 - m0) * 4.35 >= 1500 and (m0 == 0 or abs(m1 / max(m0, 1) - 1) >= 0.3):
            out.append({"category": cat, "since": idx[k].strftime("%d.%m.%Y"), "before": round(m0 * 4.35, -2),
                        "after": round(m1 * 4.35, -2), "series": [round(v) for v in y], "k": int(k)})
    return {"rows": sorted(out, key=lambda r: -abs(r["after"] - r["before"]))[:top],
            "weeks": [d.strftime("%d.%m") for d in idx]}


def inflation(sp, last, top=8):
    p = sp[sp.is_purchase]
    new = p[p.day > last - pd.Timedelta(days=90)]
    old = p[(p.day <= last - pd.Timedelta(days=150)) & (p.day > last - pd.Timedelta(days=270))]
    rows = []
    for m, g in new.groupby("merchant"):
        o = old[old.merchant == m]
        if len(g) >= 6 and len(o) >= 6:
            a, b = float(o.a.median()), float(g.a.median())
            rows.append({"merchant": m, "old": round(a), "new": round(b), "pct": round((b / a - 1) * 100), "w": float(g.a.sum())})
    rows.sort(key=lambda r: -r["w"]); rows = rows[:top]
    w = sum(r["w"] for r in rows) or 1
    idx = round(sum(r["pct"] * r["w"] for r in rows) / w, 1) if rows else None
    for r in rows: r.pop("w")
    return {"rows": rows, "index": idx}


def day_effects(sp, inc, start, last, seed=3):
    """Какие дни дороже обычного. Показываем только то, что не похоже на случайность (перестановочный тест)."""
    y = daily_series(sp, start, last); y = y.clip(upper=y.quantile(0.97))
    idx, v = y.index, y.values
    big_in = set(inc[inc.amount >= max(10000, inc.amount.quantile(0.8) if len(inc) else 0)].day)
    hi = y.quantile(0.8)
    prev = lambda dd: dd - pd.Timedelta(days=1)
    feats = {WD_PL[i]: (lambda dd, i=i: dd.dayofweek == i) for i in range(7)}
    feats.update({"в день крупного поступления денег": lambda dd: dd in big_in,
                  "на следующий день после поступления": lambda dd: prev(dd) in big_in,
                  "на следующий день после дорогого дня": lambda dd: y.get(prev(dd), 0) > hi,
                  "в первую неделю месяца": lambda dd: dd.day <= 7,
                  "в последнюю неделю месяца": lambda dd: dd.day >= 24})
    rng = np.random.default_rng(seed); base = float(v.mean()); rows = []
    for name, f in feats.items():
        m = np.array([bool(f(dd)) for dd in idx]); k = int(m.sum())
        if k < 6 or k > len(m) - 6: continue
        a, b = v[m].mean(), v[~m].mean()
        if b <= 0: continue
        perm = np.array([(lambda pp: v[pp[:k]].mean() - v[pp[k:]].mean())(rng.permutation(len(v))) for _ in range(2000)])
        pv = float((np.abs(perm) >= abs(a - b)).mean())
        if pv <= 0.05 and abs(a / b - 1) >= 0.15:
            rows.append({"label": name, "avg": round(a, -1), "pct": round((a / b - 1) * 100), "n": k, "p": round(pv, 3)})
    rows.sort(key=lambda r: -abs(r["pct"]))
    return {"rows": rows[:6], "base": round(base, -1)}


def tail(sp, last):
    p = sp[sp.day > last - pd.Timedelta(days=90)]
    if p.empty: return {}
    a = np.sort(p.a.values)[::-1]; n10 = max(1, len(a) // 10)
    big = p.nlargest(5, "a")
    return {"share": round(a[:n10].sum() / a.sum() * 100), "n": int(len(a)), "n10": int(n10),
            "rows": [{"what": r.merchant or r.category, "amount": round(r.a), "date": r.day.strftime("%d.%m")} for r in big.itertuples()]}


def other(sp, top=12):
    o = sp[sp.category == "прочее"]
    g = o.groupby("description").a.agg(["count", "sum"]).sort_values("sum", ascending=False).head(top)
    return [{"description": i, "count": int(r["count"]), "sum": round(r["sum"])} for i, r in g.iterrows()]


def build(d):
    sp = d[(d.amount < 0) & ~d.internal].copy(); sp["a"] = -sp.amount
    inc = d[(d.amount > 0) & ~d.internal].copy()
    start, last = d.day.min(), d.day.max()
    return {"overview": overview(d, sp, inc), "categories": categories(sp), "rhythm": rhythm(sp, start, last),
            "habits": habits(sp, last), "subscriptions": subscriptions(sp, last), "tomorrow": tomorrow(sp, last),
            "pace": pace(sp, last), "montecarlo": montecarlo(sp, last), "changepoints": changepoints(sp, last),
            "inflation": inflation(sp, last), "days": day_effects(sp, inc, start, last), "tail": tail(sp, last),
            "other": other(sp), "wd": WD}
