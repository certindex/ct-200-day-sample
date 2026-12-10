#!/usr/bin/env python3
"""Summarize window_rows.json + window_shards.json (written by window_validity.py).
Each shard's sample is scaled to its window entry count (count / sampled entries)."""
import json, collections
rows = json.load(open("window_rows.json")); shards = json.load(open("window_shards.json"))
w = {n: s["count"] / s["sampled"] for n, s in shards.items() if s["sampled"]}
def share(pred):
    num = sum(w[r["shard"]] for r in rows if pred(r["days"])); den = sum(w[r["shard"]] for r in rows)
    return round(100 * num / den, 1)
print("precerts parsed:", len(rows))
for label, f in [("<=7 days", lambda d: d <= 7), ("7-47.5 days", lambda d: 7 < d <= 47.5),
                 ("47.5-100 days", lambda d: 47.5 < d <= 100), ("100-200 days", lambda d: 100 < d <= 200.0001),
                 ("197-199 days", lambda d: 197 <= d <= 199.0001), ("~90 days (89.5-90.5)", lambda d: 89.5 <= d <= 90.5)]:
    print(f"  {label}: {share(f)}%")
print("max validity days:", max(r["days"] for r in rows), "| over 199.0001:", sum(r["days"] > 199.0001 for r in rows))
band = [r for r in rows if 197 <= r["days"] <= 199.0001]
org = collections.Counter(next((p[2:] for p in r["issuer"].split(",") if p.startswith("O=")), "?") for r in band)
print("sampled 197-199d precerts:", len(band), "| by issuer O:", dict(org.most_common(5)))
