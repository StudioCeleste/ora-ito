"""Ajoute une meta description (champ `description:`) aux pages qui n'en ont pas.

Usage : python3 scripts/seo_descriptions.py [--force]
--force réécrit aussi les descriptions existantes générées automatiquement
(celles marquées `description_auto: true`). Une description écrite à la main
(sans ce marqueur) n'est jamais touchée.
"""
import glob, html, re, sys

FORCE = "--force" in sys.argv
MAX = 158
BRAND_RE = re.compile(r"\bORA[\s-]*[IÏ]TO\b|\bOra[\s-]+[iïI]to\b|\bOra[\s-]*Ito\b", re.I)
EMPTY = {"pas de contenu.", "pas de description disponible.", "no description available.", "no content."}

def field(fm, key):
    m = re.search(rf'^{key}:\s*"(.*)"\s*$', fm, re.M)
    return m.group(1).replace('\\"', '"') if m else ""

def clean(body):
    t = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", body, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(t).replace("\u00ad", "")
    t = re.sub(r"\s+", " ", t).strip()
    t = BRAND_RE.sub("Ora-ïto", t)
    t = re.sub(r"^(Red Dot Design Award Winner \d{4}|Best of the best[^.]*?\d{4})\s*", "", t, flags=re.I)
    t = re.sub(r"\s+([,.])", r"\1", t)
    return "" if t.lower() in EMPTY else t

def fit(lead, text):
    out = lead
    if text:
        out = (lead + " " + text).strip() if lead else text
    if len(out) <= MAX:
        return out
    cut = out[: MAX - 1]
    cut = cut[: cut.rfind(" ")].rstrip(" ,;:–—-«(")
    return cut + "…"

def lower_first(s):
    return s[:1].lower() + s[1:] if s else s

def lead_for(path, fm, en):
    title = field(fm, "title").strip()
    brand = field(fm, "brand")
    cat = field(fm, "category")
    year = field(fm, "year")
    gamme = field(fm, "Gamme")
    ora = bool(BRAND_RE.search(brand))
    if "/studio/" in path:
        parts = [lower_first(cat)] if cat else []
        if en:
            parts.append(f"designed by Ora-ïto for {brand}" if brand and not ora else "designed by Ora-ïto")
        else:
            parts.append(f"design Ora-ïto pour {brand}" if brand and not ora else "design Ora-ïto")
        y = f" ({year})" if year else ""
        return f"{title} — {', '.join(parts)}{y}."
    if "/products/" in path:
        g = (f", {gamme} range" if en else f", gamme {gamme}") if gamme else ""
        return f"{title}{g} — design Ora-ïto." if en else f"{title}{g} — design Ora-ïto."
    return ""  # actualités : le texte de l'article suffit

def news_fallback(fm, en):
    title = field(fm, "title")
    date = field(fm, "published_date")
    rub = field(fm, "Rubrique")
    if en:
        return f"{title}: Ora-ïto news" + (f", {date}." if date else ".")
    kind = "Événement" if "vén" in rub else "Presse"
    return f"{title} — {kind}, actualité d’Ora-ïto" + (f" du {date}." if date else ".")

def q(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'

def main():
    done = 0
    for path in sorted(glob.glob("src/**/*.md", recursive=True)):
        raw = open(path, encoding="utf-8").read()
        if not raw.startswith("---"):
            continue
        _, fm, body = raw.split("---", 2)
        has = re.search(r"^description:", fm, re.M)
        auto = re.search(r"^description_auto:\s*true", fm, re.M)
        if has and not (FORCE and auto):
            continue
        en = path.startswith("src/en/")
        text = clean(body)
        if "/news/" in path:
            desc = fit("", text) if len(text) >= 60 else fit(news_fallback(fm, en), text)
        else:
            desc = fit(lead_for(path, fm, en), text)
        fm = re.sub(r"^description(_auto)?:.*\n", "", fm, flags=re.M)
        fm = re.sub(r'(^title:.*\n)', lambda m: m.group(1) + f"description: {q(desc)}\ndescription_auto: true\n", fm, count=1, flags=re.M)
        open(path, "w", encoding="utf-8").write("---" + fm + "---" + body)
        done += 1
    print(f"{done} descriptions écrites")

if __name__ == "__main__":
    main()
