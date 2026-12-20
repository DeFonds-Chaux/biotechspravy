"""Týždenný zoznam kandidátov na články (bez AI, len verejné zdroje).

Prejde regulátorov, tlačové správy a publikované štúdie, vyradí zjavný šum
(financovanie, personálie, investorské konferencie) a zoradí zvyšok podľa dôležitosti.
Výstup: Markdown v logu a v súhrne behu na GitHub Actions (GITHUB_STEP_SUMMARY).
"""
import argparse
import datetime as dt
import email.utils
import html
import os
import re
import sys
import xml.etree.ElementTree as ET

import requests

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
    ("GlobeNewswire – klinické štúdie", "firma",
     ["https://www.globenewswire.com/RssFeed/subjectcode/14-Clinical%20Study/feedTitle/GlobeNewswire%20-%20Clinical%20Study",
      "https://www.globenewswire.com/RssFeed/subjectcode/14-Clinical%20Study%20Results/feedTitle/GlobeNewswire%20-%20Clinical%20Study%20Results"], 0),
    ("GlobeNewswire – schválenia", "firma",
     ["https://www.globenewswire.com/RssFeed/subjectcode/18-Regulatory%20Approvals/feedTitle/GlobeNewswire%20-%20Regulatory%20Approvals",
      "https://www.globenewswire.com/RssFeed/subjectcode/16-Regulatory%20Approvals/feedTitle/GlobeNewswire%20-%20Regulatory%20Approvals"], 0),
]
PUBMED_JOURNALS = ['"N Engl J Med"', '"Lancet"', '"Lancet Oncol"', '"JAMA"', '"J Clin Oncol"',
                   '"Nat Med"', '"Ann Oncol"', '"JAMA Oncol"', '"Cell"', '"Nature"']

# Šum, ktorý nikoho nezaujíma (vyradí sa úplne)
NOISE = re.compile(
    r"public offering|private placement|registered direct|financing|raises \$|prices \$|"
    r"financial results|earnings|quarter|fiscal year|dividend|appoints|appointment|"
    r"board of directors|annual (general )?meeting|investor (conference|presentation|day)|"
    r"to present at|webcast|conference call|stock repurchase|nasdaq (listing|compliance|minimum)|"
    r"reverse (stock )?split|inducement grant|stock option|warrant|shareholder|to participate in|"
    r"fireside chat|class action|investor alert|law firm|pomerantz|rosen|bragar|faruqi",
    re.I)

# (vzor, body, dôvod)
RULES = [
    (r"fda approv|approves|receives (fda )?approval|marketing authori[sz]ation|"
     r"european commission (approv|grant)|chmp|positive opinion", 5, "schválenie / rozhodnutie regulátora"),
    (r"met (its |the )?primary endpoint|primary endpoint (was )?met|statistically significant", 3, "splnený primárny cieľ"),
    (r"phase\s*(3|iii)\b", 3, "fáza 3"),
    (r"overall survival|progression[- ]free survival|complete response|remission", 2, "klinický prínos"),
    (r"top-?line|interim (data|results|analysis)|results from", 2, "výsledky štúdie"),
    (r"first[- ]in[- ]class|first and only|breakthrough therapy|orphan|novel|first patient", 1, "nový typ / vzácna choroba"),
    (r"phase\s*(1|2|i|ii)\b", 1, "skorá fáza"),
    (r"cancer|oncolog|tumou?r|carcinoma|leukemia|lymphoma|myeloma|melanoma", 1, "onkológia"),
    (r"abstract|poster|selected for|accepted for", -3, "len konferenčný abstrakt"),
]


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
           '("clinical trial, phase iii"[pt] OR "clinical trial, phase ii"[pt] OR "randomized controlled trial"[pt])'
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


def build(days):
    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    status, pool = [], []
    for name, kind, urls, weight in RSS_SOURCES:
        items, st = fetch_rss(urls)
        status.append((name, st))
        pool += [(i, name, kind, weight) for i in items]
    items, st = fetch_pubmed(days)
    status.append(("PubMed – top časopisy", st))
    pool += [(i, "PubMed – top časopisy", "štúdia", 4) for i in items]

    seen, ranked = set(), []
    for it, name, kind, weight in pool:
        if it["date"] and it["date"] < since:
            continue
        key = re.sub(r"\W+", "", it["title"].lower())[:80]
        if key in seen:
            continue
        seen.add(key)
        pts, why = score(it, weight)
        if pts is None or pts <= 0:
            continue
        ranked.append((pts, it, name, kind, why))
    ranked.sort(key=lambda r: (-r[0], -(r[1]["date"].timestamp() if r[1]["date"] else 0)))
    return ranked[:MAX_OUT], status, len(pool)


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
    args = ap.parse_args()
    ranked, status, total = build(args.days)
    md = render(ranked, status, total, args.days)
    print(md)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(md + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
