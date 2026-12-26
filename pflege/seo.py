#!/usr/bin/env python3
"""
pflege/seo.py — Kopf, Strukturdaten und Fuß für operation-zukunft.de

Setzt den Cluster-Standard um (CLUSTER-STANDARD.md im Repo von pillkahn.de).
Läuft nur lokal; auf GitHub Pages wird ganz normales statisches HTML
ausgeliefert. Wiederholbar: Ein zweiter Lauf ändert nichts.

Je Seite:
  1. entfernt title, description, keywords, author, canonical, og:*, article:*,
     twitter:* und setzt einen vollständigen Block direkt hinter <meta viewport>
  2. ersetzt alle JSON-LD-Blöcke durch EINEN @graph vor </head>
  3. Fuß: pillkahn.com als Personenlink raus, „Ein Projekt von Prof. Dr. Ulf
     Pillkahn" → pillkahn.de rein; nackte Domainlinks im Fuß entfernen
  4. Cache-Buster für style.css

Aufruf im Repo-Root:   python3 pflege/seo.py
Bricht ab, wenn ein Title > 60 oder eine Description > 155 Zeichen hat.
"""

import html
import json
import os
import re
import sys

BASIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOMAIN = "https://operation-zukunft.de"
HEUTE = "2026-12-25"
CSS_VERSION = "2026-12-26a"

# ------------------------------------------------------------------ Kanon
PERSON_ID = "https://pillkahn.de/#person"
ORG_ID = "https://operation-zukunft.de/#organization"
SITE_ID = "https://operation-zukunft.de/#website"

# Schlanker Personenknoten — der vollständige lebt auf pillkahn.de.
PERSON = {
    "@type": "Person",
    "@id": PERSON_ID,
    "name": "Ulf Pillkahn",
    "honorificPrefix": "Prof. Dr.",
    "url": "https://pillkahn.de/",
    "worksFor": {"@id": ORG_ID},
}

# Werte aus dem bisherigen @graph (PR #1) übernommen; neu sind nur die
# kanonische @id, founder per @id auf pillkahn.de und der Wegfall von sameAs
# (dort stand mit picturesoftomorrow.com eine eigene Domain).
ORG = {
    "@type": "ProfessionalService",
    "@id": ORG_ID,
    "name": "Operation Zukunft",
    "url": "https://operation-zukunft.de/",
    "logo": "https://operation-zukunft.de/videos/hero-poster.jpg",
    "image": "https://operation-zukunft.de/videos/hero-poster.jpg",
    "description": ("Beratung für Corporate Foresight, strategische Frühaufklärung und "
                    "KI-gestützte Strategieentwicklung; Aufbau und Betrieb von KI-Agenten "
                    "für Agentic und Continuous Foresight."),
    "founder": {"@id": PERSON_ID},
    "email": "info@operation-zukunft.de",
    "telephone": "+49 152 3619 1599",
    "address": {
        "@type": "PostalAddress",
        "streetAddress": "Maxhofstraße 28",
        "postalCode": "81475",
        "addressLocality": "München",
        "addressCountry": "DE",
    },
    "areaServed": ["DE", "AT", "CH"],
    "knowsAbout": [
        "Corporate Foresight", "Strategische Vorausschau", "Strategische Frühaufklärung",
        "KI-Frühwarnsysteme", "Agentic Foresight", "Continuous Foresight",
        "Szenarioentwicklung", "KI-gestützte Strategieentwicklung", "KI-Agenten",
        "Innovationsmanagement",
    ],
}

SITE = {
    "@type": "WebSite",
    "@id": SITE_ID,
    "url": "https://operation-zukunft.de/",
    "name": "Operation Zukunft",
    "inLanguage": "de-DE",
    "about": {"@id": ORG_ID},
    "publisher": {"@id": ORG_ID},
    "author": {"@id": PERSON_ID},
}

# Hauptangebot der Startseite (23.12.2026)
FAAS = {
    "@type": "Service",
    "@id": "https://operation-zukunft.de/#foresight-as-a-service",
    "name": "Foresight as a Service",
    "serviceType": "Corporate Foresight",
    "description": ("Laufende Marktbeobachtung, Szenarien und Strategietest in drei Umfängen: "
                    "Strategie Light, Strategie Safari und Strategie Navigator."),
    "url": "https://operation-zukunft.de/#angebote",
    "areaServed": "DE",
    "provider": {"@id": ORG_ID},
    "offers": [
        {"@type": "Offer", "name": "Strategie Light",
         "url": "https://operation-zukunft.de/strategie-pakete.html"},
        # Pakete auf Anfrage, nur der Workshop trägt einen Preis (Entscheidung 25.12.2026)
        {"@type": "Offer", "name": "Strategie Safari",
         "url": "https://operation-zukunft.de/strategie-pakete.html"},
        {"@type": "Offer", "name": "Strategie Navigator",
         "url": "https://operation-zukunft.de/strategie-pakete.html"},
    ],
}

LEISTUNGEN = [
    {
        "@type": "Service",
        "@id": "https://operation-zukunft.de/#workshop",
        "name": "Pearl Harbor – Orientierungsworkshop: KI für Innovation und Foresight",
        "serviceType": "Beratung",
        "description": ("Standortbestimmung zum KI-Einsatz in Innovation und Foresight: halb- "
                        "oder ganztägiger Workshop mit dem Führungs- oder Innovationsteam, vor Ort "
                        "oder remote. Ergebnis: priorisierte Einsatzfelder, ein Fahrplan zur "
                        "Befähigung der Teams und ein konkreter nächster Schritt."),
        "url": "https://operation-zukunft.de/#pearl-harbor",
        "areaServed": ["DE", "AT", "CH"],
        "provider": {"@id": ORG_ID},
        "offers": {
            "@type": "Offer",
            "priceCurrency": "EUR",
            "priceSpecification": {
                "@type": "PriceSpecification",
                "minPrice": 1500,
                "priceCurrency": "EUR",
            },
        },
    },
    {
        "@type": "Service",
        "@id": "https://operation-zukunft.de/#agenten",
        "name": "Sputnik – KI-Agenten für Innovation und Foresight",
        "serviceType": "Aufbau und Betrieb von KI-Agenten",
        "description": ("Konzeption, Aufbau, Inbetriebnahme und laufender Betrieb eines "
                        "Agenten-Systems für Recherche, Trendbeobachtung, Frühaufklärung und "
                        "Szenarien – Continuous Foresight statt einmaliger Studie."),
        "url": "https://operation-zukunft.de/#sputnik",
        "areaServed": ["DE", "AT", "CH"],
        "provider": {"@id": ORG_ID},
    },
]

# Bücher: nur Verweise (@id + name). Beschrieben werden sie auf pillkahn.de,
# jedes Buch hat dort eine eigene Seite mit Book-Knoten „#book“.
# Flipped Foresight hat noch keine eigene Seite, daher der Anker auf der Übersicht.
BUCH = {
    "trends-und-szenarien": {
        "@type": "Book", "@id": "https://pillkahn.de/publikationen/trends-und-szenarien/#book",
        "name": "Trends und Szenarien als Werkzeuge zur Strategieentwicklung"},
    "weisheit-der-roulettekugel": {
        "@type": "Book", "@id": "https://pillkahn.de/publikationen/weisheit-der-roulettekugel/#book",
        "name": "Die Weisheit der Roulettekugel"},
    "the-automated-future": {
        "@type": "Book", "@id": "https://pillkahn.de/publikationen/the-automated-future/#book",
        "name": "The Automated Future: Strategieentwicklung mit KI"},
    "flipped-foresight": {
        "@type": "Book", "@id": "https://pillkahn.de/publikationen/#flipped-foresight-buch",
        "name": "Flipped Foresight: Wie Maschinen Zukünfte entwerfen und Menschen entscheiden"},
}


def buecher(*schluessel):
    """Book-Verweise für citation/mentions/subjectOf (Kopien, damit json.dumps sauber bleibt)."""
    return [dict(BUCH[k]) for k in schluessel]


HERO = {"url": DOMAIN + "/videos/hero-poster.jpg", "w": 1920, "h": 1080,
        "alt": "Operation Zukunft – Foresight und KI-Agenten"}
CLUSTER_BILD = {"url": DOMAIN + "/videos/cluster-poster.jpg", "w": 1920, "h": 1080,
                "alt": "Das Agenten-Cluster von Operation Zukunft"}
FILM_BILD = {"url": DOMAIN + "/videos/szenariofilme/szenariofilm-poster.jpg", "w": 1920, "h": 1080,
             "alt": "Szenarien als Film"}
PAUL_BILD = {"url": DOMAIN + "/videos/paul-erster-druck-vorschau.jpg", "w": 1280, "h": 720,
             "alt": "Paul wird echt: die erste gedruckte Figur"}
PAUL_VIDEO = {
    "@type": "VideoObject",
    "@id": DOMAIN + "/blog/paul-erster-druck.html#video",
    "name": "Paul wird echt: der erste Druck",
    "description": "Der KI-Agent Paul kommt zum ersten Mal als Figur aus dem 3D-Drucker: vom Druckauftrag bis zum fertigen Modell.",
    "thumbnailUrl": DOMAIN + "/videos/paul-erster-druck-vorschau.jpg",
    "uploadDate": "2026-12-23",
    "duration": "PT1M",
    "contentUrl": DOMAIN + "/videos/paul-erster-druck.mp4",
    "inLanguage": "de",
    "creator": {"@id": PERSON_ID},
    "publisher": {"@id": ORG_ID},
    "mainEntityOfPage": {"@id": DOMAIN + "/blog/paul-erster-druck.html#webpage"},
}

# ------------------------------------------------------------------ Seiten
# title/desc None = bisherigen Wert aus der Datei behalten
SEITEN = [
    {"datei": "index.html", "pfad": "/", "title": "Foresight mit KI für Unternehmen | Operation Zukunft",
     "desc": ("Foresight as a Service: Ihre eigene Zukunftsabteilung, ohne eine aufzubauen. "
              "Marktbeobachtung, Szenarien und Strategietest für Entscheider im Mittelstand."),
     "og": "website", "bild": HERO, "art": "start"},
    {"datei": "cluster.html", "pfad": "/cluster.html", "title": None,
     "desc": ("Fünf Mac Minis, fünf KI-Agenten: Recherche, Szenarien und Veröffentlichung im "
              "Dauerbetrieb – der laufende Proof of Concept für Foresight-Agenten."),
     "og": "website", "bild": CLUSTER_BILD, "art": "seite"},
    {"datei": "buecher.html", "pfad": "/buecher.html",
     "title": "Bücher und Workbooks von Ulf Pillkahn | Operation Zukunft",
     "desc": ("The Automated Future, Flipped Foresight, Trends und Szenarien, Die Weisheit der "
              "Roulettekugel: Bücher und Workbooks zu Foresight mit KI."),
     "og": "website", "bild": HERO, "art": "seite", "erwaehnt": list(BUCH)},
    {"datei": "foresight-agent.html", "pfad": "/foresight-agent.html",
     "title": "Foresight-Agent für Ihre Branche | Operation Zukunft",
     "desc": ("Ihr eigener Foresight-Agent: tägliche Umfeldbeobachtung, jeden Monat vier neue "
              "Szenarien und Implikationen für Ihre Strategie, geprüft."),
     "og": "website", "bild": HERO, "art": "seite"},
    {"datei": "szenariofilme.html", "pfad": "/szenariofilme.html", "title": None,
     "desc": ("Szenarien als Film: vier Zukünfte, vier kurze Filme, ein direkter Vergleich. "
              "Für Strategieworkshops, Führungskreise und interne Kommunikation."),
     "og": "website", "bild": FILM_BILD, "art": "seite"},
    {"datei": "blog/dilemma-organisationen.html", "zitiert": ["weisheit-der-roulettekugel"],
     "title": "Das Innovationsdilemma in Organisationen | Operation Zukunft",
     "desc": ("Organisationen stellen die smartesten Leute ein, um ihnen dann zu erklären, was "
              "zu tun ist. Warum das Innovation verhindert und was KI-Agenten ändern.")},
    {"datei": "blog/einstein-openclaw.html",
     "title": "Warum Einstein OpenClaw genutzt hätte | Operation Zukunft",
     "desc": ("Ein Gedankenversuch: Warum Albert Einstein der ultimative OpenClaw-Nutzer gewesen "
              "wäre – und was das über den Umgang mit Komplexität verrät.")},
    {"datei": "blog/hype-openclaw.html",
     "title": "Der Hype um OpenClaw – gerechtfertigt? | Operation Zukunft",
     "desc": ("OpenClaw ist ein autonomer KI-Agent, gesteuert über WhatsApp oder Telegram, der "
              "echte Aufgaben auf dem Rechner ausführt. Funktionen und Einordnung.")},
    {"datei": "blog/lebenszyklus-innovationen.html", "zitiert": ["weisheit-der-roulettekugel", "the-automated-future"],
     "title": "Der Lebenszyklus von Innovationen | Operation Zukunft",
     "desc": None},
    {"datei": "blog/pictures-of-the-future.html",
     "title": "Pictures of the Future: Zukunftsbilder | Operation Zukunft",
     "desc": ("Die Pictures-of-the-Future-Methodik: Wie Unternehmen Zukunftsbilder entwickeln "
              "und für ihre Strategie nutzen. Erfahrungen aus der Praxis bei Siemens.")},
    {"datei": "blog/red-queen-effekt.html", "zitiert": ["weisheit-der-roulettekugel"],
     "title": "Der Red-Queen-Effekt in Unternehmen | Operation Zukunft",
     "desc": ("Warum Unternehmen trotz ständiger Innovation nicht vorankommen – und wie man dem "
              "Hamsterrad der inkrementellen Verbesserung entkommt.")},
    {"datei": "blog/strategieplanung-ki.html", "zitiert": ["the-automated-future"],
     "title": "KI in der Strategieplanung | Operation Zukunft",
     "desc": ("Wie KI-Agenten die Strategieplanung verändern: von der jährlichen "
              "PowerPoint-Schlacht zum permanenten Echtzeit-Prozess.")},
    {"datei": "blog/warum-prognosen-scheitern.html", "zitiert": ["trends-und-szenarien"],
     "title": "Warum Prognosen scheitern | Operation Zukunft",
     "desc": None},
    {"datei": "blog/index.html", "pfad": "/blog/", "title": None, "desc": None,
     "og": "website", "bild": HERO, "art": "seite"},
    {"datei": "blog/schwache-signale-ki-agenten.html", "veroeffentlicht": "2026-06-01",
     "title": None, "desc": None},
    {"datei": "blog/ki-agenten-einfuehren-fehler.html", "zitiert": ["the-automated-future"], "veroeffentlicht": "2026-07-01",
     "title": None, "desc": None},
    {"datei": "blog/flipped-foresight-methode.html", "veroeffentlicht": "2026-08-01",
     "title": None, "desc": None},
    {"datei": "blog/abbruchkriterien-innovationsprojekte.html", "veroeffentlicht": "2026-09-01",
     "title": None, "desc": None},
    {"datei": "blog/technologiereife-einschaetzen.html", "veroeffentlicht": "2026-10-01",
     "title": None, "desc": None},
    {"datei": "blog/szenarien-als-film.html", "veroeffentlicht": "2026-11-12",
     "title": None, "desc": None},
    {"datei": "blog/paul-erster-druck.html", "veroeffentlicht": "2026-12-23",
     "title": None, "desc": None, "bild": PAUL_BILD, "zusatz": [PAUL_VIDEO]},
]
for s in SEITEN:
    if s["datei"].startswith("blog/"):
        s.setdefault("pfad", "/" + s["datei"])
        s.setdefault("og", "article")
        s.setdefault("bild", HERO)
        s.setdefault("art", "blog")

# Nur Fuß und Cache-Buster (noindex-Seiten, Inhalt bleibt unberührt)
NUR_FUSS = ["datenschutz.html", "stats.html"]


# ------------------------------------------------------------------ Bausteine
def alt_wert(text, muster):
    m = re.search(muster, text, re.S)
    return html.unescape(m.group(1).strip()) if m else None


def kopfblock(s, title, desc, url):
    e = lambda t: html.escape(t, quote=True)
    b = s["bild"]
    z = [
        f'    <title>{e(title)}</title>',
        f'    <meta name="description" content="{e(desc)}">',
        f'    <link rel="canonical" href="{url}">',
        f'    <meta property="og:type" content="{s["og"]}">',
        '    <meta property="og:site_name" content="Operation Zukunft">',
        '    <meta property="og:locale" content="de_DE">',
        f'    <meta property="og:url" content="{url}">',
        f'    <meta property="og:title" content="{e(title)}">',
        f'    <meta property="og:description" content="{e(desc)}">',
        f'    <meta property="og:image" content="{b["url"]}">',
        f'    <meta property="og:image:width" content="{b["w"]}">',
        f'    <meta property="og:image:height" content="{b["h"]}">',
        f'    <meta property="og:image:alt" content="{e(b["alt"])}">',
    ]
    if s["og"] == "article":
        z.append(f'    <meta property="article:published_time" content="{s["veroeffentlicht"]}">')
        z.append('    <meta property="article:author" content="https://pillkahn.de/">')
    z += [
        '    <meta name="twitter:card" content="summary_large_image">',
        '    <meta name="twitter:creator" content="@Ulf_Pillkahn">',
        f'    <meta name="twitter:title" content="{e(title)}">',
        f'    <meta name="twitter:description" content="{e(desc)}">',
        f'    <meta name="twitter:image" content="{b["url"]}">',
        f'    <meta name="twitter:image:alt" content="{e(b["alt"])}">',
    ]
    return "\n".join(z)


def graph(s, title, desc, url):
    seite = {
        "@type": "WebPage",
        "@id": url + "#webpage",
        "url": url,
        "name": title,
        "description": desc,
        "inLanguage": "de-DE",
        "isPartOf": {"@id": SITE_ID},
        "about": {"@id": ORG_ID},
        "dateModified": HEUTE,
    }
    knoten = [PERSON, ORG, SITE]
    if s["art"] == "start":
        seite["mainEntity"] = {"@id": ORG_ID}
        # Bücher gehören zur Person, nicht zur Organisation: nur als Erwähnung der Seite
        seite["mentions"] = buecher(*BUCH)
        knoten += [seite, FAAS] + LEISTUNGEN
    elif s["art"] == "seite":
        if s.get("erwaehnt"):
            seite["mentions"] = buecher(*s["erwaehnt"])
        knoten.append(seite)
    elif s["art"] == "blog":
        # Inhalt unverändert: dateModified bleibt das Erscheinungsdatum
        seite["dateModified"] = s["veroeffentlicht"]
        artikel = {
            "@type": "BlogPosting",
            "@id": url + "#article",
            "headline": s["headline"],
            "description": desc,
            "url": url,
            "mainEntityOfPage": {"@id": url + "#webpage"},
            "isPartOf": {"@id": SITE_ID},
            "datePublished": s["veroeffentlicht"],
            "dateModified": s["veroeffentlicht"],
            "inLanguage": "de-DE",
            "image": s["bild"]["url"],
            "author": {"@id": PERSON_ID},
            "publisher": {"@id": ORG_ID},
        }
        if s.get("zitiert"):
            artikel["citation"] = buecher(*s["zitiert"])
        knoten += [seite, artikel] + s.get("zusatz", [])
    daten = {"@context": "https://schema.org", "@graph": knoten}
    text = json.dumps(daten, ensure_ascii=False, indent=2)
    text = "\n".join("    " + z for z in text.splitlines())
    return ('    <!-- Strukturdaten: generiert von pflege/seo.py nach dem Cluster-Standard -->\n'
            '    <script type="application/ld+json">\n' + text + '\n    </script>\n')


# Ganzer Satz als Link: übernimmt so den Stil der übrigen Fußlinks auch in den
# Blogbeiträgen, die jeweils eigenes CSS mitbringen.
FUSS_HINWEIS = '<a href="https://pillkahn.de/">Ein Projekt von Prof. Dr. Ulf Pillkahn</a>'


def fuss(t):
    """Im <footer>: Personenlink auf pillkahn.de, nackte Domainlinks raus."""
    def ersetzen(m):
        f = m.group(0)
        f = re.sub(r'<a href="https?://(?:www\.)?pillkahn\.com/?"[^>]*>pillkahn\.com</a>',
                   FUSS_HINWEIS, f)
        f = re.sub(r'<span class="cluster-hinweis">.*?</span>', FUSS_HINWEIS, f)
        f = re.sub(r'\n?[ \t]*<a href="https?://(?:www\.)?'
                   r'(picturesoftomorrow\.com|innovation-review\.de|pillkahn\.cloud)/?"[^>]*>'
                   r'\1</a>', '', f)
        return f
    return re.sub(r"<footer.*?</footer>", ersetzen, t, flags=re.S)


def css(t):
    # Neuere Stände (z. B. Startseite vom 23.12.2026) nicht zurücksetzen
    return re.sub(r'(style\.css)\?v=([0-9a-z-]+)', lambda m: m[1] + "?v=" + max(m[2], CSS_VERSION), t)


# ------------------------------------------------------------------ Lauf
def main():
    zu_lang = []
    for s in SEITEN:
        p = os.path.join(BASIS, s["datei"])
        t = open(p, encoding="utf-8").read()
        kopf = t[:t.index("</head>")]

        title = s["title"] or alt_wert(kopf, r"<title>(.*?)</title>")
        desc = s["desc"] or alt_wert(kopf, r'<meta name="description" content="([^"]*)"')
        if len(title) > 60:
            zu_lang.append(f'{s["datei"]}: Title {len(title)}')
        if len(desc) > 155:
            zu_lang.append(f'{s["datei"]}: Description {len(desc)}')
        if s["art"] == "blog":
            s["headline"] = re.sub(r"<[^>]+>", "", re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S).group(1)).strip()
            s["headline"] = html.unescape(re.sub(r"\s+", " ", s["headline"]))
            # Neue Beiträge bringen das Datum in SEITEN mit, alte tragen es im Graph
            if "veroeffentlicht" not in s:
                s["veroeffentlicht"] = re.search(r'"datePublished":\s*"([^"]+)"', kopf).group(1)
        s["_title"], s["_desc"] = title, desc
    if zu_lang:
        sys.exit("Zu lang:\n  " + "\n  ".join(zu_lang))

    for s in SEITEN:
        p = os.path.join(BASIS, s["datei"])
        t = open(p, encoding="utf-8").read()
        kopf, rest = t[:t.index("</head>")], t[t.index("</head>"):]
        url = DOMAIN + s["pfad"]

        # 1. alte Metadaten und Strukturdaten raus
        for muster in [r"<title>.*?</title>",
                       r'<meta name="(?:description|keywords|author)"[^>]*>',
                       r'<link rel="canonical"[^>]*>',
                       r'<meta property="(?:og|article):[^"]*"[^>]*>',
                       r'<meta name="twitter:[^"]*"[^>]*>',
                       r'<!-- Strukturdaten: generiert[^\n]*-->',
                       r'<script type="application/ld\+json">.*?</script>']:
            kopf = re.sub(r"\n?[ \t]*" + muster, "", kopf, flags=re.S)
        # 2. neuen Block hinter viewport, Graph vor </head>
        vp = re.search(r'<meta name="viewport"[^>]*>', kopf)
        kopf = kopf[:vp.end()] + "\n" + kopfblock(s, s["_title"], s["_desc"], url) + kopf[vp.end():]
        kopf = kopf.rstrip() + "\n" + graph(s, s["_title"], s["_desc"], url)
        t = kopf + rest
        # 3. Fuß, 4. CSS
        t = css(fuss(t))
        open(p, "w", encoding="utf-8").write(t)
        print(f'  {s["datei"]:38s} Title {len(s["_title"]):2d}  Desc {len(s["_desc"]):3d}')

    for d in NUR_FUSS:
        p = os.path.join(BASIS, d)
        t = open(p, encoding="utf-8").read()
        open(p, "w", encoding="utf-8").write(css(fuss(t)))
        print(f"  {d:38s} nur Fuß und Cache-Buster")


if __name__ == "__main__":
    main()
