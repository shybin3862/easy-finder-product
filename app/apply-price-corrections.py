#!/usr/bin/env python3
"""Apply ex-VAT / incl-VAT corrections to pf-data.json after the assets tarball is unpacked."""
import json, sys
from pathlib import Path

def main():
    pf_path = Path(sys.argv[1] if len(sys.argv) > 1 else "site/pf-data.json")
    corr_path = Path(sys.argv[2] if len(sys.argv) > 2 else "app/price-corrections.json")
    pf = json.loads(pf_path.read_text(encoding="utf-8"))
    corr = json.loads(corr_path.read_text(encoding="utf-8"))
    n = 0
    for sku, rec in corr.get("prices", {}).items():
        if sku in pf.get("prices", {}):
            row = list(pf["prices"][sku])
            row[0] = rec["v"]
            row[1] = rec["e"]
            pf["prices"][sku] = row
            n += 1
    pf_path.write_text(json.dumps(pf, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print("price corrections applied", n)

if __name__ == "__main__":
    main()
