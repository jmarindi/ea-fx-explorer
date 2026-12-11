#!/usr/bin/env python3
"""Build the East Africa FX explorer (static site for GitHub Pages).

    python build.py                 # writes ./docs (public, no data) and ./drive_upload (private)
    python -m http.server -d docs   # preview (set API_URL in docs/config.js first)

Reads private/Dollar_rates_EA.xlsx, which is git-ignored and never published.
  docs/          the public site: page, scripts, countries, events, leaders. No rate data at all.
  drive_upload/  eight JSON files (weekly/monthly/quarterly/yearly x average/end of period)
                 to upload to a PRIVATE Google Drive folder, served by apps_script/Code.gs.
Every sheet named <Country>_USD or <Country>_EUR(O) is picked up automatically.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).parent
XLSX = ROOT / "private" / "Dollar_rates_EA.xlsx"  # git-ignored
LEADERS_CSV = ROOT / "config" / "leaders.csv"  # country,name,short,start,end,photo (end blank = in office)
GEOJSON = ROOT / "config" / "boundaries.geojson"  # optional: drawn under the map bubbles
OUT = ROOT / "docs"
DRIVE = ROOT / "drive_upload"
FREQS = {"W": "W-SUN", "M": "M", "Q": "Q", "Y": "Y"}  # no daily view: raw daily data is never published
DECIMALS = 3  # rate precision shipped to the browser

# Map position (centroid) per country. Unknown countries still chart; they just
# are not placed on the map until a lon/lat is added here.
COUNTRIES = {
    "Kenya": {"iso": "KE", "lon": 37.9, "lat": 0.2},
    "Tanzania": {"iso": "TZ", "lon": 34.9, "lat": -6.4},
    "Uganda": {"iso": "UG", "lon": 32.3, "lat": 1.4},
    "Rwanda": {"iso": "RW", "lon": 29.9, "lat": -2.0},
    "Burundi": {"iso": "BI", "lon": 29.9, "lat": -3.4},
    "Ethiopia": {"iso": "ET", "lon": 39.6, "lat": 8.6},
}
SHEET_RE = re.compile(r"^(?P<country>.+?)_(?P<base>usd|euro|eur)$", re.I)
EPOCH = pd.Timestamp("1970-01-01")


def read_sheet(xl: pd.ExcelFile, sheet: str) -> tuple[pd.Series, str]:
    """One sheet -> (daily rate series indexed by date, currency code)."""
    raw = pd.read_excel(xl, sheet, header=None)
    if str(raw.iloc[0, 0]).strip().lower() == "date":  # some sheets have no header row
        raw = raw.iloc[1:]
    raw = raw.iloc[:, :3]
    raw.columns = ["date", "open", "close"]
    parsed = raw["close"].astype(str).str.extract(r"1\s+(?P<base>[A-Z]{3})\s*=\s*(?P<rate>[\d.,]+)\s*(?P<code>[A-Z]{3})")
    dates = pd.to_datetime(raw["date"], format="%a %d %b %Y", errors="coerce")
    rate = pd.to_numeric(parsed["rate"].str.replace(",", ""), errors="coerce")
    if dates.isna().any() or rate.isna().any():
        raise ValueError(f"{sheet}: unreadable rows ({dates.isna().sum()} dates, {rate.isna().sum()} rates)")
    s = pd.Series(rate.values, index=dates.values).sort_index()
    s = s[~s.index.duplicated(keep="last")]  # sheets are partly in reverse order: always sort
    return s, parsed["code"].iloc[0]


def load() -> tuple[pd.DataFrame, dict[str, str]]:
    xl = pd.ExcelFile(XLSX)
    cols, codes = {}, {}
    for sheet in xl.sheet_names:
        m = SHEET_RE.match(sheet.strip())
        if not m:
            print(f"skip sheet {sheet!r} (name is not <Country>_USD / <Country>_EUR)")
            continue
        country = m["country"].replace("_", " ").title()
        base = "USD" if m["base"].lower() == "usd" else "EUR"
        s, code = read_sheet(xl, sheet)
        cols[(country, base)] = s
        codes[country] = code
    df = pd.DataFrame(cols).sort_index()
    return df, codes


def checks(df: pd.DataFrame) -> list[str]:
    notes = []
    if df.isna().any().any():
        n = int(df.isna().sum().sum())
        notes.append(f"{n} missing values after aligning sheets; forward-filled")
        df.ffill(inplace=True)
    gaps = df.index.to_series().diff().dt.days
    notes.append(f"largest gap between observations: {int(gaps.max())} days")
    countries = sorted({c for c, _ in df.columns})
    cross = {c: df[(c, "EUR")] / df[(c, "USD")] for c in countries if (c, "EUR") in df and (c, "USD") in df}
    if len(cross) > 1:
        ref = next(iter(cross.values()))
        spread = max(float((v / ref - 1).abs().max()) for v in cross.values())
        notes.append(f"implied EUR/USD identical across countries (max spread {spread:.1e}); range "
                     f"{ref.min():.3f}-{ref.max():.3f}")
    return notes


def spikes(df: pd.DataFrame, codes: dict[str, str]) -> list[dict]:
    """Single-day moves above 5% that mostly reverse: likely feed noise, reported not removed."""
    out = []
    for c in sorted({c for c, _ in df.columns}):
        s = df[(c, "USD")] if (c, "USD") in df else df[(c, "EUR")]
        ret = s.pct_change()
        big = ret[ret.abs() > 0.05]
        rev = 0
        for dt in big.index:
            i = s.index.get_loc(dt)
            pre = s.iloc[i - 1]
            if ((s.iloc[i + 1:i + 31] - pre).abs() / pre < 0.03).any():
                rev += 1
        if len(big):
            out.append({"country": c, "n": int(len(big)), "reversed": rev,
                        "largest": f"{big.abs().idxmax():%d %b %Y} ({big[big.abs().idxmax()]:+.1%})"})
    return out


def events(df: pd.DataFrame, codes: dict[str, str]) -> list[dict]:
    ev = [
        {"d": "2008-09-15", "label": "Lehman Brothers collapses",
         "text": "Peak of the global financial crisis; the dollar and euro both swing sharply.", "scope": None},
        {"d": "2020-03-11", "label": "COVID-19 declared a pandemic",
         "text": "WHO declares COVID-19 a pandemic; risk-off move out of emerging-market currencies.", "scope": None},
        {"d": "2022-02-24", "label": "Russia invades Ukraine",
         "text": "Start of a strong-dollar phase and higher global food and fuel prices.", "scope": None},
    ]
    if ("Kenya", "USD") in df:
        k = df[("Kenya", "USD")]
        a = k["2011-08-01":"2011-12-31"]
        b = k["2023-10-01":"2024-06-30"]
        ev.append({"d": f"{a.idxmax():%Y-%m-%d}", "label": "Kenya shilling slump, 2011",
                   "text": f"KES reaches {a.max():.1f} per USD ({a.idxmax():%d %b %Y}), then recovers to about "
                           f"{a.iloc[-1]:.0f} by year-end.", "scope": ["KE"]})
        ev.append({"d": f"{b.idxmax():%Y-%m-%d}", "label": "Kenya shilling peak weakness, 2024",
                   "text": f"KES touches {b.max():.1f} per USD ({b.idxmax():%d %b %Y}), its weakest in this data, "
                           f"then rallies to about {b.min():.0f} by {b.idxmin():%b %Y}.", "scope": ["KE"]})
    if ("Tanzania", "USD") in df:
        t = df[("Tanzania", "USD")]
        ev.append({"d": "2015-06-30", "label": "Possible data glitch (TZS, Jun-Jul 2015)",
                   "text": f"TZS/USD drops from {t['2015-06-29']:.0f} to {t['2015-06-30']:.0f} in a day and "
                           f"jumps back to {t['2015-07-08']:.0f} on 8 Jul. Looks like feed noise; left as supplied.",
                   "scope": ["TZ"]})
    ev.sort(key=lambda e: e["d"])
    return ev


def leaders(iso_of: dict[str, str]) -> list[dict]:
    """Heads of state per country (data/leaders.csv); photos live in static/img/leaders/."""
    if not LEADERS_CSV.exists():
        return []
    df = pd.read_csv(LEADERS_CSV, dtype=str).fillna("")
    out = []
    for r in df.itertuples():
        if r.country not in iso_of:
            print(f"leaders: skip {r.name} ({r.country} not in the FX data)")
            continue
        photo = r.photo if (ROOT / "static" / "img" / "leaders" / r.photo).exists() else ""
        if not photo:
            print(f"leaders: no photo for {r.name} ({r.photo!r}); an initial will be shown instead")
        out.append({"iso": iso_of[r.country], "name": r.name, "short": r.short or r.name.split()[-1],
                    "start": r.start, "end": r.end or None, "photo": photo})
    return out


def rolling_vol(s: pd.Series) -> pd.Series:
    """90-calendar-day realised volatility, annualised (%), on the DAILY series.
    Same maths as the old browser code, now run once here so the browser never sees daily data."""
    t = ((s.index - EPOCH).days).values.astype(float)
    a = s.values.astype(float)
    n = len(a)
    r2 = np.zeros(n); dd = np.zeros(n)
    r = np.log(a[1:] / a[:-1]); r2[1:] = r * r; dd[1:] = np.diff(t)
    out = np.full(n, np.nan); lo = 1; sr = sd = 0.0
    for i in range(1, n):
        sr += r2[i]; sd += dd[i]
        while lo < i and t[lo] <= t[i] - 90:
            sr -= r2[lo]; sd -= dd[lo]; lo += 1
        if t[i] - t[0] >= 60:
            out[i] = np.sqrt(sr / sd * 365) * 100
    return pd.Series(out, index=s.index)


def make_view(df: pd.DataFrame, vol: pd.DataFrame, freq: str, agg: str, iso_of: dict) -> dict:
    """One precomputed view. Mirrors the old browser collapse(): average or last valid value of each period,
    stamped with the last observed day in the period."""
    g = df.index.to_period(FREQS[freq])
    last_day = df.index.to_series().groupby(g).max()
    if agg == "avg":
        raw, v = df.groupby(g).mean(), vol.groupby(g).mean()
    else:
        raw, v = df.groupby(g).last(), vol.groupby(g).last()
    days = ((last_day.values - np.datetime64("1970-01-01")) / np.timedelta64(1, "D")).astype(int).tolist()
    ids = {f"{iso_of[c]}_{b}": (c, b) for c, b in df.columns}
    clean = lambda x: [None if not np.isfinite(y) else y for y in np.round(x.values.astype(float), DECIMALS)]
    return {"freq": freq, "agg": agg, "days": days,
            "raw": {k: clean(raw[cb]) for k, cb in ids.items()},
            "vol": {k: clean(v[cb]) for k, cb in ids.items()}}


def main() -> None:
    df, codes = load()
    notes = checks(df)
    dates = df.index

    countries = []
    for name in sorted({c for c, _ in df.columns}):
        meta = COUNTRIES.get(name, {"iso": name[:2].upper(), "lon": None, "lat": None})
        countries.append({"name": name, "iso": meta["iso"], "code": codes[name],
                          "lon": meta["lon"], "lat": meta["lat"]})
    iso_of = {c["name"]: c["iso"] for c in countries}

    # Public metadata only: no rates. Event text quotes a few headline levels; the full series is not included.
    payload = {
        "first": int((dates[0] - EPOCH).days), "last": int((dates[-1] - EPOCH).days),
        "countries": countries, "events": events(df, codes), "spikes": spikes(df, codes), "notes": notes,
        "leaders": leaders(iso_of), "geo": json.loads(GEOJSON.read_text()) if GEOJSON.exists() else None,
    }
    blob = json.dumps(payload, separators=(",", ":")).replace("</", "<\\/")

    # ---- public site: static assets + page, and nothing else ----
    if OUT.exists():
        shutil.rmtree(OUT)  # make sure no old CSV or data file survives
    shutil.copytree(ROOT / "static", OUT)
    (OUT / ".nojekyll").touch()
    cfg = ROOT / "config" / "config.js"
    shutil.copy(cfg, OUT / "config.js")
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["html", "j2"]))
    html = env.get_template("index.html.j2").render(
        blob=blob, first=f"{dates[0]:%B %Y}", last=f"{dates[-1]:%d %B %Y}", n=len(dates),
        names=", ".join(c["name"] for c in countries), ncountries=len(countries))
    (OUT / "index.html").write_text(html, encoding="utf-8")

    # ---- private upload set for Google Drive ----
    if DRIVE.exists():
        shutil.rmtree(DRIVE)
    DRIVE.mkdir()
    vol = pd.DataFrame({k: rolling_vol(df[k]) for k in df.columns})
    total = 0
    for f in FREQS:
        for agg in ("avg", "end"):
            view = make_view(df, vol, f, agg, iso_of)
            p = DRIVE / f"{f}_{agg}.json"
            p.write_text(json.dumps(view, separators=(",", ":")), encoding="utf-8")
            total += p.stat().st_size
            print(f"  {p.name}: {len(view['days'])} points, {p.stat().st_size / 1e3:.0f} KB")

    for n in notes:
        print("check:", n)
    for s in payload["spikes"]:
        print(f"spikes: {s['country']}: {s['n']} single-day moves >5% ({s['reversed']} reversed)")
    print(f"Built public site in {OUT} ({(OUT / 'index.html').stat().st_size / 1e3:.0f} KB page, no rate data)")
    print(f"Built {DRIVE} ({total / 1e3:.0f} KB): upload these 8 files to the private Drive folder")


if __name__ == "__main__":
    main()
