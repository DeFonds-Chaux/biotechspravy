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
import time
from pathlib import Path

import requests

WINDOW_DAYS = 30
DATA = Path(__file__).resolve().parent.parent / "src" / "data"
OUT = DATA / "catalysts.json"
MANUAL = DATA / "translations_manual.json"  # ručné opravy, majú prednosť (v repozitári)
AUTO = DATA / "translations_auto.json"      # preklady z Gemini, uchovávajú sa medzi nasadeniami
GEMINI_MODEL = "gemini-3.5-flash"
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


TYPE_SK = {
    "Topline Data": "Hlavné výsledky štúdie",
    "Interim Data": "Predbežné výsledky",
    "Initial Data": "Úvodné výsledky",
    "Full Results": "Úplné výsledky",
    "Submission": "Podanie žiadosti",
    "Regulatory Decision": "Rozhodnutie regulátora",
    "End of Phase Meeting": "Stretnutie na konci fázy",
    "Conference Presentation": "Prezentácia na konferencii",
    "AdCom": "Poradný panel FDA",
    "PDUFA": "PDUFA",
}
STAGE_SK = {
    "NDA Filing": "Podanie NDA",
    "sNDA Filing": "Podanie sNDA",
    "BLA Filing": "Podanie BLA",
    "ANDA Filing": "Podanie ANDA",
    "PDUFA": "PDUFA",
    "PDUFA priority review": "PDUFA (prioritné posúdenie)",
    "BsUFA": "BsUFA",
    "Approved": "Schválené",
    "CRL": "Zamietnutie (CRL)",
    "Preclinical": "Predklinická fáza",
    "IND-Enabling": "Príprava na klinické skúšky",
    "Biosimilar": "Biosimilár",
}


def type_sk(label):
    return TYPE_SK.get(label, label or "Iná udalosť")


def stage_sk(label):
    label = (label or "").strip()
    if label in STAGE_SK:
        return STAGE_SK[label]
    if label.startswith("Phase "):
        return "Fáza " + label[len("Phase "):]
    return label


def is_pdufa(ev):
    return bool(ev.get("pdufa_date")) or "pdufa" in str(ev.get("next_catalyst", "")).lower()


def event_type(ev):
    if ev.get("advisory_committee_date"):
        return "AdCom"
    if is_pdufa(ev):
        return "PDUFA"
    label = str(ev.get("next_catalyst") or "").strip()
    return label[:40]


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
            "stage": stage_sk(ev.get("stage")),
            "type": type_sk(event_type(ev)),
        })
    out.sort(key=lambda e: (e["date"], e["ticker"]))
    return out


def fetch(url, key, attempts=3):
    """API občas vráti dočasnú chybu, preto sa pokus zopakuje s čakaním."""
    for i in range(attempts):
        r = requests.get(url, params={"key": key.strip()}, timeout=30)
        if r.status_code == 200:
            data = r.json()
            if isinstance(data, dict):
                data = data.get("data") or data.get("results") or []
            return data if isinstance(data, list) else []
        body = " ".join(r.text.split())[:150]
        print(f"HTTP {r.status_code}: {body}")
        if i < attempts - 1:
            wait = 15 * (i + 1)
            print(f"skúšam znova o {wait}s...")
            time.sleep(wait)
    raise RuntimeError(f"HTTP {r.status_code}")


def load_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def gemini_translate(texts):
    """Preloží zoznam indikácií do slovenčiny. Vráti {pôvodný: preklad}."""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    prompt = (
        "Preložte nasledujúce názvy chorôb a indikácií liekov z angličtiny do slovenčiny pre "
        "webovú stránku pre bežných čitateľov. Používajte správnu slovenskú lekársku terminológiu. "
        "Skratky (napr. NSCLC, HCC, MPN) a vlastné mená nechajte. Nič nepridávajte ani nevymýšľajte, "
        "ak si nie ste istí, preložte doslovne.\n"
        'Vráťte VÝHRADNE JSON objekt, kde kľúč je pôvodný text presne ako v zadaní a hodnota je '
        "slovenský preklad.\n\n" + json.dumps(texts, ensure_ascii=False, indent=1)
    )
    for attempt in range(3):
        try:
            resp = client.models.generate_content(
                model=GEMINI_MODEL, contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            data = json.loads(resp.text)
            return {k: v.strip() for k, v in data.items() if k in texts and isinstance(v, str) and v.strip()}
        except Exception as e:
            print(f"Preklad: pokus {attempt + 1} zlyhal ({type(e).__name__}).")
            time.sleep(10 * (attempt + 1))
    return {}


def apply_translations(records, translator=gemini_translate):
    """Doplní 'indication' v slovenčine; pôvodný text ostáva v 'indication_en'.
    Ručné preklady > uložené automatické > nové z Gemini > pôvodný text."""
    manual, auto = load_json(MANUAL), load_json(AUTO)
    missing = sorted({r["indication"] for r in records
                      if r["indication"] and r["indication"] not in manual and r["indication"] not in auto})
    if missing and (os.environ.get("GEMINI_API_KEY") or translator is not gemini_translate):
        new = {}
        for i in range(0, len(missing), 40):
            new.update(translator(missing[i:i + 40]))
        for en, sk in new.items():
            print(f"Preklad: {en}  ->  {sk}")
        auto.update(new)
        if new:
            AUTO.write_text(json.dumps(auto, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for r in records:
        en = r["indication"]
        r["indication_en"] = en
        r["indication"] = manual.get(en) or auto.get(en) or en
    return records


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
    try:
        result = apply_translations(result)
    except Exception as e:  # preklad nesmie pokaziť nasadenie
        print(f"Preklad preskočený: {type(e).__name__}")
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Zapísaných {len(result)} záznamov na najbližších {WINDOW_DAYS} dní (PDUFA: {sum(r['category'] == 'pdufa' for r in result)}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
