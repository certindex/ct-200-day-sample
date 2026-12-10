#!/usr/bin/env python3
"""Fetch ONE entry from a public RFC 6962 log and print issuer + validity period.
Usage: python3 check_entry.py <log_base_url> <index>
e.g.   python3 check_entry.py https://elephant2027h1.ct.sectigo.com/ 1364523788"""
import base64, json, sys, urllib.request
from cryptography import x509
base, i = sys.argv[1], int(sys.argv[2])
req = urllib.request.Request(f"{base}ct/v1/get-entries?start={i}&end={i}", headers={"User-Agent": "ct-check/0.1 (research)"})
e = json.load(urllib.request.urlopen(req))["entries"][0]
leaf = base64.b64decode(e["leaf_input"]); extra = base64.b64decode(e["extra_data"])
if int.from_bytes(leaf[10:12], "big") == 1:
    der = extra[3:3 + int.from_bytes(extra[0:3], "big")]
else:
    der = leaf[15:15 + int.from_bytes(leaf[12:15], "big")]
c = x509.load_der_x509_certificate(der)
print("issuer:", c.issuer.rfc4514_string()); print("not_before:", c.not_valid_before_utc); print("not_after:", c.not_valid_after_utc)
print("validity_days:", (c.not_valid_after_utc - c.not_valid_before_utc).total_seconds() / 86400)
