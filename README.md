# CT 200-day cap: a 10-minute sample

This samples the validity periods of precertificates logged to public Certificate Transparency logs in one fixed window, 2026-12-10 18:00:00Z to 18:10:00Z (by leaf timestamp), after the CA/B Forum 200-day maximum took effect on 2026-03-15.

It reads straight from the public logs, using read-only RFC 6962 `get-sth` and `get-entries` calls. It's sequential and paced. No private data or third-party index is involved.

## Logs sampled

Two temporal shards each, from two operators. Shards split by expiry date, so the 2026h2 and 2027h1 shards together accept every certificate with a validity of 199 days or less issued that day to that log.

| Shard | URL |
|---|---|
| Sectigo Elephant 2026h2 | https://elephant2026h2.ct.sectigo.com/ |
| Sectigo Elephant 2027h1 | https://elephant2027h1.ct.sectigo.com/ |
| DigiCert Wyvern 2026h2 | https://wyvern.ct.digicert.com/2026h2/ |
| DigiCert Wyvern 2027h1 | https://wyvern.ct.digicert.com/2027h1/ |

## Method

1. For each shard, binary-search `get-entries` for the first index with a leaf timestamp at or after 18:00:00Z, and the first at or after 18:10:00Z. That gives the window's exact index range.
2. Fetch 5 evenly spaced chunks of 200 entries per shard. Parse the precertificate from `extra_data`, then compute notAfter minus notBefore.
3. Scale each shard's sample to its window entry count and combine.

Logs are append-only, so the same index ranges return the same entries on every fetch.

## Run it

```
pip install cryptography
python3 window_validity.py      # about 10-12 minutes; writes window_rows.json and window_shards.json
python3 summarize.py            # prints the shares quoted below
python3 check_entry.py https://elephant2027h1.ct.sectigo.com/ 1364523688   # decode one entry
```

## Results

See `results.txt` for the output of the run that produced the published numbers.

## Limits

- CAs choose which logs they submit to, so this covers two log operators, not the whole Web PKI.
- A precertificate entry isn't a distinct certificate. The same certificate is usually logged to more than one log.
- Leaf timestamps aren't strictly ordered within a log, so the binary-searched window edges can shift by a few entries between runs. This happened once, by 2 entries, on the 2027h1 Wyvern shard.
- It covers one 10-minute window on one day. Percentages are scaled estimates, and the raw per-shard counts are in `window_shards.json`.

## Background

- CA/B Forum Baseline Requirements, section 6.3.2: https://cabforum.org/working-groups/server/baseline-requirements/requirements/
- The maximum drops to 100 days for certificates issued on or after 2027-03-15.

Ben Ennis, CertIndex (ctindex.io)
