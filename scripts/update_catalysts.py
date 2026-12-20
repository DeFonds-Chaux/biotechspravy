"""Stiahne najbližšie katalyzátory z BioPharmCatalyst a zapíše src/data/catalysts.json.

Beží pri každom nasadení webu (GitHub Actions). Ak chýba kľúč alebo API zlyhá,
existujúci súbor sa nezmení, aby web nikdy nezostal bez dát kvôli chybe.
Na web sa exportujú len základné fakty (dátum, firma, liek, indikácia, typ),
nie popisy ani odkazy z BPC.
"""
import datetime
import json
import os
import re
import sys
from pathlib import Path

import requests

WINDOW_DAYS = 30
OUT = Path(__file__).resolve().parent.parent / "src" / "data" / "catalysts.json"
ENDPOINTS = [
    "https://api.biopharmcatalyst.com/api/user/v1/fda-calendar",
    "https://api.biopharmcatalyst.com/api/user/v1/pdufa-calendar",
]
DATE_PATTERNS = [
    (r"\d{4}-\d{2}-\d{2}", ["%Y-%m-%d"]),
    (r"\d{2}/\d{2}/\d{4}", ["%m/%d/%Y"]),
    (r"[A-Za-z]{3,9} \d{1,2},? \d{4}", ["%B %d %Y", "%b %d %Y"]),
    (r"\d{1,2} [A-Za-z]{3,9},? \d{4}", ["%d %B %Y", "%d %b %Y"]),
]


def parse_exact_date(text):
    """Len presné dátumy. Približné (Q3, H2...) sa na web nedávajú."""
    text = str(text or "").strip()
    for pattern, fmts in DATE_PATTERNS:
        m = re.search(pattern, text)
        if not m:
            continue
        cleaned = m.group().replace(",", "")
        for fmt in fmts:
            try:
                return datetime.datetime.strptime(cleaned, fmt).date()
            except ValueError:
                continue
    return None


def is_pdufa(ev):
    return bool(ev.get("pdufa_date")) or "pdufa" in str(ev.get("next_catalyst", "")).lower()


def event_type(ev):
    if ev.get("advisory_committee_date"):
        return "AdCom"
    if is_pdufa(ev):
        return "PDUFA"
    label = str(ev.get("next_catalyst") or "").strip()
    return label[:40] or "FDA"


def build(events, today, window=WINDOW_DAYS):
    seen, out = set(), []
    for ev in events:
        pdufa = is_pdufa(ev)
        date_str = (ev.get("pdufa_date") if pdufa else None) or ev.get("catalyst_date") \
            or ev.get("pdufa_date") or ev.get("advisory_committee_date")
        d = parse_exact_date(date_str)
        if d is None or not (0 <= (d - today).days <= window):
            continue
        ticker = str(ev.get("company_ticker", "")).upper()
        drug = str(ev.get("drug", "")).strip()
        category = "pdufa" if pdufa else "fda"
        key = (category, ticker, d, drug.lower())
        if not ticker or key in seen:
            continue
        seen.add(key)
        out.append({
            "category": category,
            "date": d.isoformat(),
            "ticker": ticker,
            "company": str(ev.get("company_name", "")).strip(),
            "drug": drug,
            "indication": str(ev.get("indication", "")).strip(),
            "stage": str(ev.get("stage", "") or "").strip(),
            "type": event_type(ev),
        })
    out.sort(key=lambda e: (e["date"], e["ticker"]))
    return out


def fetch(url, key):
    r = requests.get(url, params={"key": key.strip()}, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}")
    data = r.json()
    if isinstance(data, dict):
        data = data.get("data") or data.get("results") or []
    return data if isinstance(data, list) else []


def main():
    key = os.environ.get("BPC_API_KEY")
    if not key:
        print("BPC_API_KEY nie je nastavený - ponechávam existujúce dáta.")
        return 0
    events = []
    for url in ENDPOINTS:
        try:
            events.extend(fetch(url, key))
        except Exception as e:  # kľúč sa nikdy nevypisuje
            print(f"Chyba pri {url.rsplit('/', 1)[-1]}: {type(e).__name__} {e} - ponechávam existujúce dáta.")
            return 0
    result = build(events, datetime.date.today())
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Zapísaných {len(result)} záznamov na najbližších {WINDOW_DAYS} dní (PDUFA: {sum(r['category'] == 'pdufa' for r in result)}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
