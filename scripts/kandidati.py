"""Týždenný zoznam kandidátov na články (bez AI, len verejné zdroje).

Prejde regulátorov, tlačové správy a publikované štúdie, vyradí zjavný šum
(financovanie, personálie, investorské konferencie) a zoradí zvyšok podľa dôležitosti.
Výstup: Markdown v logu a v súhrne behu na GitHub Actions (GITHUB_STEP_SUMMARY).
"""
import argparse
import datetime as dt
import email.utils
import html
import json
import os
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET

import requests
from pathlib import Path

UA = {"User-Agent": "BiotechSpravy-digest (+https://github.com/DeFonds-Chaux/biotechspravy)"}
MAX_OUT = 15

# (názov, typ, [adresy na vyskúšanie v poradí], váha zdroja)
RSS_SOURCES = [
    ("FDA – oznamy", "regulátor",
     ["https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/press-releases/rss.xml"], 3),
    ("EMA – novinky", "regulátor",
     ["https://www.ema.europa.eu/en/news.xml", "https://www.ema.europa.eu/en/rss.xml",
      "https://www.ema.europa.eu/en/news-events/news/rss.xml"], 3),
    ("PR Newswire – schválenia FDA", "firma",
     ["https://www.prnewswire.com/rss/health-latest-news/fda-approval-list.rss"], 0),
    ("PR Newswire – klinické štúdie", "firma",
     ["https://www.prnewswire.com/rss/health-latest-news/clinical-trials-medical-discoveries-list.rss"], 0),
    ("PR Newswire – biotechnológie", "firma",
     ["https://www.prnewswire.com/rss/health-latest-news/biotechnology-list.rss"], 0),
    ("PR Newswire – farmácia", "firma",
     ["https://www.prnewswire.com/rss/health-latest-news/medical-pharmaceuticals-list.rss"], 0),
]
PUBMED_JOURNALS = ['"N Engl J Med"', '"Lancet"', '"Lancet Oncol"', '"JAMA"', '"J Clin Oncol"',
                   '"Nat Med"', '"Ann Oncol"', '"JAMA Oncol"', '"Cell"', '"Nature"']

# Šum, ktorý nikoho nezaujíma (vyradí sa úplne)
NOISE = re.compile(
    r"undervalued|overvalued|fair value|reiterates|price target|buy rating|"
    r"(stock|shares) (jumps|falls|surges|drops|rises)|public offering|private placement|registered direct|financing|raises \$|prices \$|"
    r"financial results|earnings|quarter|fiscal year|dividend|appoints|appointment|"
    r"board of directors|annual (general )?meeting|investor (conference|presentation|day)|"
    r"to present at|webcast|conference call|stock repurchase|nasdaq (listing|compliance|minimum)|"
    r"reverse (stock )?split|inducement grant|stock option|warrant|shareholder|to participate in|"
    r"fireside chat|class action|investor alert|law firm|pomerantz|rosen|bragar|faruqi|"
    r"business hours|expressions? of interest|completes integration|congratulates|"
    r"acquisition of|to acquire|merger|completes (the )?(sale|purchase)|guidances?\b|"
    r"call for (nominations|applications|experts)|vacanc|webinar|workshop|"
    r"price target|short interest|institutional|stake in|shares (sold|bought|acquired)|"
    r"position in|holdings|analyst|upgrade|downgrade|510\(k\)|\bcorrection\b|nominated",
    re.I)

# (vzor, body, dôvod)
RULES = [
    (r"fda approv|approves|receives (fda )?approval|marketing authori[sz]ation|"
     r"european commission (approv|grant)|chmp|positive opinion", 5, "schválenie / rozhodnutie regulátora"),
    (r"commercial availability|now available|launch(es|ed)?\b|reimbursement|marketing authori", 3, "dostupnosť / uvedenie na trh"),
    (r"\bapproved (in|by|for)\b|\bapproval\b|\bclearance\b", 3, "schválenie"),
    (r"met (its |the )?primary endpoint|primary endpoint (was )?met|statistically significant", 3, "splnený primárny cieľ"),
    (r"phase\s*(3|iii)\b", 3, "fáza 3"),
    (r"overall survival|progression[- ]free survival|complete response|remission", 2, "klinický prínos"),
    (r"top-?line|interim (data|results|analysis)|results from", 2, "výsledky štúdie"),
    (r"first[- ]in[- ]class|first and only|breakthrough therapy|orphan|novel|first patient", 1, "nový typ / vzácna choroba"),
    (r"phase\s*(1|2|i|ii)\b", 1, "skorá fáza"),
    (r"cancer|oncolog|tumou?r|carcinoma|leukemia|lymphoma|myeloma|melanoma", 1, "onkológia"),
    (r"abstract|poster|selected for|accepted for", -3, "len konferenčný abstrakt"),
]



GENERIC_QUERIES = [
    '"FDA approves" OR "FDA approval" (cancer OR drug OR therapy OR treatment)',
    '"primary endpoint" (met OR positive) "phase 3"',
    '"CHMP" "positive opinion"',
    '"European Commission" approval (drug OR cancer OR therapy)',
    'breakthrough cancer drug trial results',
]


def gnews_url(query, days):
    q = urllib.parse.quote(f"{query} when:{days}d")
    return f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"


def fetch_gnews(query, days):
    items, st = fetch_rss([gnews_url(query, days)])
    for it in items:
        m = re.match(r"^(.*) - ([^-]{2,40})$", it["title"])
        if m:
            it["title"], it["summary"] = m.group(1).strip(), f"{m.group(2).strip()} {it['summary']}"
    return items, st


def watchlist():
    raw = os.environ.get("WATCHLIST", "") + "," + os.environ.get("EXTRA_TICKERS", "")
    return sorted({t.strip().upper() for t in re.split(r"[,\s]+", raw) if t.strip()})


def clean(text):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text or ""))).strip()


def parse_date(s):
    if not s:
        return None
    s = s.strip()
    try:
        d = email.utils.parsedate_to_datetime(s)
    except Exception:
        try:
            d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d


def tag(el):
    return el.tag.split("}")[-1]


def fetch_rss(urls):
    last = "žiadna adresa nefungovala"
    for url in urls:
        try:
            r = requests.get(url, headers=UA, timeout=30)
            if r.status_code != 200:
                last = f"HTTP {r.status_code}"
                continue
            root = ET.fromstring(r.content)
        except Exception as e:
            last = type(e).__name__
            continue
        items = []
        for it in root.iter():
            if tag(it) not in ("item", "entry"):
                continue
            f = {tag(c): c for c in it}
            title = clean(f["title"].text if "title" in f else "")
            link = ""
            if "link" in f:
                link = (f["link"].text or f["link"].get("href") or "").strip()
            date = parse_date(next((f[k].text for k in ("pubDate", "published", "updated", "date") if k in f), None))
            summ = clean(next((f[k].text for k in ("description", "summary", "encoded") if k in f), ""))[:300]
            if title:
                items.append({"title": title, "link": link, "date": date, "summary": summ})
        if items:
            return items, f"OK ({len(items)} položiek)"
        last = "prázdny feed"
    return [], f"CHYBA: {last}"


def fetch_pubmed(days):
    term = "(" + " OR ".join(f"{j}[ta]" for j in PUBMED_JOURNALS) + ") AND " \
           '("clinical trial"[pt] OR "randomized controlled trial"[pt])'
    try:
        base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
        ids = requests.get(base + "esearch.fcgi", headers=UA, timeout=30, params={
            "db": "pubmed", "term": term, "datetype": "edat", "reldate": days, "retmax": 40, "retmode": "json"
        }).json()["esearchresult"]["idlist"]
        if not ids:
            return [], "OK (0 položiek)"
        data = requests.get(base + "esummary.fcgi", headers=UA, timeout=30, params={
            "db": "pubmed", "id": ",".join(ids), "retmode": "json"}).json()["result"]
        items = []
        for i in ids:
            d = data.get(i, {})
            items.append({
                "title": clean(d.get("title", "")),
                "link": f"https://pubmed.ncbi.nlm.nih.gov/{i}/",
                "date": parse_date(d.get("sortpubdate", "").replace(" ", "T").split("T")[0]) or dt.datetime.now(dt.timezone.utc),
                "summary": f"{d.get('source', '')} {d.get('pubdate', '')}",
            })
        return items, f"OK ({len(items)} položiek)"
    except Exception as e:
        return [], f"CHYBA: {type(e).__name__}"


def score(item, weight):
    text = f"{item['title']} {item['summary']}".lower()
    if NOISE.search(item["title"]):
        return None, []
    pts, why = weight, []
    for pat, p, reason in RULES:
        if re.search(pat, text, re.I):
            pts += p
            why.append(reason)
    return pts, why



STOP = set("with from that this have will announces announced receives receive after their about first only more into"
           " than over plus also been being were those them they says said inc corp ltd plc".split())


def words(t):
    return {w for w in re.findall(r"[a-z0-9]+", t.lower()) if len(w) > 3 and w not in STOP}


def cluster(rows):
    """rows sú zoradené od najlepšieho; podobné titulky (rovnaký príbeh) sa zlúčia."""
    kept = []
    for row in rows:
        w = words(row[1]["title"])
        for k in kept:
            kw = k["w"]
            if w and kw and len(w & kw) / len(w | kw) >= 0.45:
                k["extra"] += 1
                break
        else:
            kept.append({"row": row, "w": w, "extra": 0})
    return [(k["row"], k["extra"]) for k in kept]


def build(days, only_new=False):
    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    status, pool = [], []
    for name, kind, urls, weight in RSS_SOURCES:
        items, st = fetch_rss(urls)
        status.append((name, st))
        pool += [(i, name, kind, weight, None) for i in items]
    items, st = fetch_pubmed(days)
    status.append(("PubMed – top časopisy", st))
    pool += [(i, "PubMed – top časopisy", "štúdia", 4, None) for i in items]

    for q in GENERIC_QUERIES:
        items, st = fetch_gnews(q, days)
        status.append((f"Správy – {q[:38]}…", st))
        pool += [(i, "Správy (Google News)", "správa", 0, None) for i in items]
    wl = watchlist()
    wl_ok = 0
    for t in wl:
        items, st = fetch_gnews(f'{t} (FDA OR approval OR trial OR results OR data OR launch OR approved)', days)
        wl_ok += st.startswith("OK")
        pool += [(i, "Správy (Google News)", f"sledovaná firma {t}", 3, t) for i in items]
    if wl:
        status.append((f"Sledované firmy ({len(wl)})", f"OK pre {wl_ok}"))

    seen_state = load_seen()
    seen, ranked = set(), []
    for it, name, kind, weight, ticker in pool:
        if it["date"] and it["date"] < since:
            continue
        key = re.sub(r"\W+", "", it["title"].lower())[:60]
        if key in seen:
            continue
        seen.add(key)
        pts, why = score(it, weight)
        if pts is None or pts <= 0:
            continue
        if ticker:
            why = [f"sledovaná firma {ticker}"] + why
        if only_new and key in seen_state:
            continue
        ranked.append((pts, it, name, kind, why, key))
    ranked.sort(key=lambda r: (-r[0], -(r[1]["date"].timestamp() if r[1]["date"] else 0)))
    groups = cluster(ranked)
    watch = [g for g in groups if g[0][3].startswith("sledovaná")]
    per, wsel = {}, []
    for g in watch:
        t = g[0][3]
        if per.get(t, 0) < 3:
            per[t] = per.get(t, 0) + 1
            wsel.append(g)
    rest = [g for g in groups if g not in wsel][: MAX_OUT]
    chosen = wsel + rest
    for g in chosen:
        seen_state[g[0][5]] = dt.date.today().isoformat()
    save_seen(seen_state)
    ranked = [(g[0][0], g[0][1], g[0][2], g[0][3], g[0][4] + ([f"+{g[1]} ďalších zdrojov"] if g[1] else []), g[0][5]) for g in chosen]
    return [r[:5] for r in ranked], status, len(pool)


SEEN_FILE = Path(os.environ.get("SEEN_FILE", ".digest_seen.json"))


def load_seen():
    try:
        d = json.loads(SEEN_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}
    cutoff = (dt.date.today() - dt.timedelta(days=60)).isoformat()
    return {k: v for k, v in d.items() if v >= cutoff}


def save_seen(d):
    try:
        SEEN_FILE.write_text(json.dumps(d), encoding="utf-8")
    except Exception:
        pass


def telegram(ranked, days):
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not (token and chat):
        print("Telegram: tajomstvá nie sú nastavené, preskakujem.")
        return
    today = dt.date.today().strftime("%d. %m. %Y")
    if not ranked:
        msgs = [f"📋 <b>Kandidáti na články – {today}</b>\nNič nové."]
    else:
        msgs, cur = [], f"📋 <b>Kandidáti na články – {today}</b>\n\n"
        for i, (pts, it, name, kind, why) in enumerate(ranked, 1):
            d = it["date"].strftime("%d.%m.") if it["date"] else "?"
            block = (f"<b>{i}. {html.escape(it['title'])}</b>\n"
                     f"{d} · {html.escape(name)} · {pts:g}\n"
                     f"{html.escape(', '.join(why) or '—')}\n"
                     f"{html.escape(it['link'])}\n\n")
            if len(cur) + len(block) > 3800:
                msgs.append(cur)
                cur = ""
            cur += block
        msgs.append(cur)
    for m in msgs:
        try:
            r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", timeout=20,
                              json={"chat_id": chat, "text": m, "parse_mode": "HTML",
                                    "disable_web_page_preview": True})
            print(f"Telegram: HTTP {r.status_code}")
        except Exception as e:
            print(f"Telegram: chyba {type(e).__name__}")


def render(ranked, status, total, days):
    today = dt.date.today().strftime("%d. %m. %Y")
    out = [f"# Kandidáti na články – {today} (posledných {days} dní)", ""]
    for i, (pts, it, name, kind, why) in enumerate(ranked, 1):
        d = it["date"].strftime("%d. %m.") if it["date"] else "?"
        out.append(f"**{i}. {it['title']}**  ")
        out.append(f"{d} · {name} ({kind}) · skóre {pts:g} · {', '.join(why) or '—'}  ")
        out.append(it["link"] or "(bez odkazu)")
        out.append("")
    if not ranked:
        out += ["Žiadni kandidáti.", ""]
    out += ["---", f"Prehľadaných položiek: {total}. Stav zdrojov:", ""]
    out += [f"- {n}: {s}" for n, s in status]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--only-new", action="store_true", help="ukáž len to, čo ešte nebolo")
    args = ap.parse_args()
    ranked, status, total = build(args.days, args.only_new)
    md = render(ranked, status, total, args.days)
    print(md)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(md + "\n")
    telegram(ranked, args.days)
    return 0


if __name__ == "__main__":
    sys.exit(main())
