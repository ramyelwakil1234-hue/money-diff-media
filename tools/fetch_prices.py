#!/usr/bin/env python3
"""Fetch daily BTC/USD prices from several public sources and compute drawdowns.

Runs in GitHub Actions (open internet). Standard library only.
Writes data/prices/:
  coinmetrics_btc_usd_daily.csv   Coin Metrics community API, PriceUSD, from 2010
  coingecko_btc_usd_daily.csv     CoinGecko public API, last 365 days (no key)
  fred_cbbtcusd_daily.csv         FRED series CBBTCUSD (Coinbase), from Dec 2014
  kraken_btc_usd_daily.csv        Kraken public OHLC, last ~720 days (close)
  btc_drawdowns.csv               peak-to-trough falls of 25%+ from the running all-time high
  recent_comparison.csv           last 21 days, every source side by side
  sources.json                    fetch time (UTC), URL, rows, first/last date, error per source
Educational data use only. No predictions are made from this data.
"""
import csv, json, os, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone

OUT = os.path.join(os.path.dirname(__file__), "..", "data", "prices")
UA = {"User-Agent": "money-diff-media-price-fetch/1.0 (educational; github actions)"}
now = datetime.now(timezone.utc)

def get(url, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8")
        except Exception as e:  # noqa
            last = e
            time.sleep(3 * (i + 1))
    raise last

def coinmetrics():
    url = ("https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc"
           "&metrics=PriceUSD&frequency=1d&start_time=2010-01-01&page_size=10000")
    rows, nxt = [], url
    while nxt:
        j = json.loads(get(nxt))
        for d in j.get("data", []):
            if d.get("PriceUSD"):
                rows.append((d["time"][:10], float(d["PriceUSD"])))
        nxt = j.get("next_page_url")
    return url, rows, "PriceUSD is Coin Metrics' reference rate at 00:00 UTC for that date"

def coingecko():
    url = ("https://api.coingecko.com/api/v3/coins/bitcoin/market_chart?vs_currency=usd"
           "&days=365&interval=daily")
    j = json.loads(get(url))
    rows, pts = {}, j["prices"]
    for i, (ms, p) in enumerate(pts):
        t = datetime.fromtimestamp(ms / 1000, timezone.utc)
        is_live = i == len(pts) - 1 and (t.hour or t.minute)
        if is_live:
            rows[t.strftime("%Y-%m-%d") + " (live)"] = float(p)
        else:
            # CoinGecko's 00:00 UTC point on day D is the close of day D-1; label it D-1
            rows[datetime.fromtimestamp(ms / 1000 - 86400, timezone.utc).strftime("%Y-%m-%d")] = float(p)
    return url, sorted(rows.items()), ("CoinGecko 00:00 UTC points relabelled as the previous UTC day's close, "
                                       "to line up with the other sources; a final '(live)' row is an intraday price")

def fred():
    url = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CBBTCUSD"
    rows = []
    for r in csv.DictReader(get(url).splitlines()):
        v = r.get("CBBTCUSD") or r.get("value")
        d = r.get("observation_date") or r.get("DATE")
        if v and v != ".":
            rows.append((d, float(v)))
    return url, rows, "FRED CBBTCUSD: Coinbase Bitcoin price, daily (as published by FRED)"

def kraken():
    url = "https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=1440"
    j = json.loads(get(url))
    if j.get("error"):
        raise RuntimeError(j["error"])
    key = [k for k in j["result"] if k != "last"][0]
    rows = [(datetime.fromtimestamp(int(c[0]), timezone.utc).strftime("%Y-%m-%d"), float(c[4]))
            for c in j["result"][key]]
    return url, rows, "Kraken XBTUSD daily candle close (UTC day); last row is the still-open candle"

def write(name, rows):
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["date_utc", "price_usd"]); w.writerows(rows)

def drawdowns(rows, threshold=0.25):
    out, peak_d, peak, trough_d, trough = [], None, 0.0, None, None
    def close(ongoing):
        if peak and trough is not None and (peak - trough) / peak >= threshold:
            out.append({"peak_date": peak_d, "peak_usd": round(peak, 2),
                        "trough_date": trough_d, "trough_usd": round(trough, 2),
                        "drawdown_pct": round(100 * (peak - trough) / peak, 1),
                        "days_peak_to_trough": (datetime.fromisoformat(trough_d) - datetime.fromisoformat(peak_d)).days,
                        "status": "ongoing (no new all-time high since)" if ongoing else "ended at a new all-time high"})
    for d, p in rows:
        if "live" in d:
            continue
        if p > peak:
            close(False)
            peak_d, peak, trough_d, trough = d, p, None, None
        elif trough is None or p < trough:
            trough_d, trough = d, p
    close(True)
    return out

def main():
    os.makedirs(OUT, exist_ok=True)
    status, series = {"fetched_at_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "sources": {}}, {}
    for name, fn, fname in [("coinmetrics", coinmetrics, "coinmetrics_btc_usd_daily.csv"),
                            ("coingecko", coingecko, "coingecko_btc_usd_daily.csv"),
                            ("fred_cbbtcusd", fred, "fred_cbbtcusd_daily.csv"),
                            ("kraken", kraken, "kraken_btc_usd_daily.csv")]:
        try:
            url, rows, note = fn()
            if not rows:
                raise RuntimeError("no rows")
            write(fname, rows); series[name] = rows
            status["sources"][name] = {"ok": True, "url": url, "file": fname, "rows": len(rows),
                                       "first": rows[0][0], "last": rows[-1][0], "note": note}
        except Exception as e:  # keep going; record the failure
            status["sources"][name] = {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]}
    base = next((series[k] for k in ("coinmetrics", "fred_cbbtcusd", "coingecko") if k in series), None)
    if base:
        dd = drawdowns(base)
        with open(os.path.join(OUT, "btc_drawdowns.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(dd[0].keys()) if dd else ["none"]); w.writeheader(); w.writerows(dd)
        status["drawdowns_basis"] = next(k for k in ("coinmetrics", "fred_cbbtcusd", "coingecko") if k in series)
        status["drawdowns_rule"] = ("Each row is the largest fall from an all-time high (daily data) before the next "
                                    "all-time high; rows of 25% or more only. Historical record, not a forecast.")
    dates = sorted({d for s in series.values() for d, _ in s if "live" not in d})[-21:]
    look = {k: dict(v) for k, v in series.items()}
    with open(os.path.join(OUT, "recent_comparison.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["date_utc"] + list(look))
        for d in dates:
            w.writerow([d] + [("%.2f" % look[k][d]) if d in look[k] else "" for k in look])
    json.dump(status, open(os.path.join(OUT, "sources.json"), "w"), indent=2)
    print(json.dumps(status, indent=2))
    if not series:
        sys.exit(1)

if __name__ == "__main__":
    main()
