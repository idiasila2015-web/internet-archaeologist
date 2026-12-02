"""Outils linguistiques : nettoyage, empreinte, mots-clés, motifs de besoins multilingues, secteurs."""

import hashlib
import html
import re
import unicodedata
from collections import Counter

TAG_RE = re.compile(r"<[^>]+>")
BLOCK_RE = re.compile(r"<(br|p|/p|li|div|pre|/pre)[^>]*>", re.I)
WS_RE = re.compile(r"\s+")
TOKEN_RE = re.compile(r"[^\W\d_]{3,}", re.U)


def clean_html(s):
    if not s:
        return ""
    s = BLOCK_RE.sub(" ", s)
    s = TAG_RE.sub(" ", s)
    s = html.unescape(s)
    return WS_RE.sub(" ", s).strip()


def normalize(s):
    return unicodedata.normalize("NFKC", (s or "").lower())


def fingerprint(title, text):
    base = re.sub(r"[\W_]+", " ", normalize(f"{title or ''} {(text or '')[:400]}")).strip()
    return hashlib.sha1(base.encode("utf-8")).hexdigest()


STOPWORDS = set("""
the and for with that this from your you are was were have has had not but all any can could would should will just
about into than then them they their there what which when where who why how out our ours its it's his her she him
been being also very more most much many some such only other over under again once here each few both own same
too off one two three four five first last next new old get got getting make making made use using used want wants
need needs needed looking look find found know like really thing things way ways lot lots best good great better
anyone someone something anything everyone nothing able does did doing done let lets going even still well maybe
tool tools app apps application applications software program programs service services solution solutions system
systems platform website site sites web free simple easy etc via per vs yes yeah thanks thank please hello help
ask show hacker news comment comments question questions answer people time times day days year years
http https www com org net io html github reddit stackexchange stackoverflow
able above across actually after against ago agree almost along already although always among amount another
anyway apparently appear around away back bad based basically become becomes before begin behind believe below
beside besides between beyond big bit came cannot case cases certain certainly change changed clear clearly come
comes coming completely consider considering could couldn course currently definitely despite didn different
directly doesn don down due during early easily either else end enough ensure entire entirely especially even ever
every exactly example except expect expected fact fairly far feel felt few fine follow following force fully
further gave general generally give given gives giving goes gone hard hardly haven having hear held high highly
hope however idea ideas important instead isn issue issues keep kind kinds known large largely later least less
level likely little long longer lot low main mainly matter mean means meant mention might mind minor moment
months must near nearly necessary never nice non none nor normal note now number obviously often okay once
open order others otherwise part particular particularly past perhaps place point points possible possibly
pretty probably problem problems process provide provided put quite rather read real reason recently
regarding related relatively remember result right run running said say saying says second see seem seemed seems
seen sense set several short similar since small sometimes soon sort sound start started stuff sure take taken
taking tell tend term terms thing think thinking though thought through thus today together took top toward
towards tried tries true try trying turn type types understand unless until upon usually value various version
wanted wasn watch week weeks went whatever whether while whole will wish within without won work worked working
works world worth wouldn wrong yet young
cool true false lol imo imho tbh
les des une un pour avec dans sur par pas plus est sont que qui quoi dont mais ses son sa leur leurs nous vous ils
elle elles cette ces cet aux comme tout tous toute toutes être avoir fait faire bien très sans aussi même entre
outil outils logiciel logiciels appli application solution solutions besoin cherche existe quel quelle quels
los las del por para con una unos unas que como más pero sus este esta estos estas son hay muy sin sobre también
herramienta herramientas programa programas busco necesito alguna algún
der die das und mit für ein eine einen nicht ist sind auf von zu den dem des wie oder auch nach bei noch
gibt suche welche welches
uma umas uns com para por não mais como mas dos das nos nas pelo pela também ferramenta procuro preciso
che con per una uno sono come più anche questo questa cerco esiste quale
""".split())

SECTOR_TERMS = {
    "commerce": """ecommerce e-commerce shop shops shopify woocommerce store stores retail retailer inventory stock pos
        point-of-sale supplier suppliers wholesale catalog marketplace order orders shipping warehouse dropshipping
        checkout cart boutique magasin commerce commerçant commerçants tienda tiendas inventario loja lojas estoque
        laden lager einzelhandel negozio magazzino""",
    "software": """developer developers dev devs api apis code coding saas devops database databases deploy deployment
        programming framework library backend frontend ide kubernetes docker llm testing git repository repo
        compiler debugging cli terminal opensource open-source""",
    "b2b": """invoice invoices invoicing accounting accountant bookkeeping crm hr payroll compliance legal contract
        contracts client clients b2b agency agencies consulting consultant erp tax taxes vat quote quotes billing
        scheduling booking timesheet timesheets procurement freelancer freelancers smb sme facture factures
        facturation comptabilité comptable paie devis fournisseur factura facturas contabilidad nómina presupuesto
        rechnung rechnungen buchhaltung steuer fatura faturas contabilidade fattura fatture contabilità""",
}
SECTOR_RE = {
    k: re.compile(r"(?<![\w-])(" + "|".join(re.escape(t) for t in v.split()) + r")(?![\w-])", re.I)
    for k, v in SECTOR_TERMS.items()
}
SECTOR_ORDER = ["commerce", "b2b", "software"]
SECTOR_WEIGHT = {"commerce": 1.0, "b2b": 1.0, "software": 0.7, "autre": 0.4}


def _c(patterns):
    return [re.compile(p, re.I) for p in patterns]


SIGNAL_PATTERNS = {
    "need": _c([
        # en
        r"\bis there (a|an|any)\b", r"\blooking for (a|an|some|any)?\s*\w*\s*(tool|app|software|service|platform|solution|way|library)\b",
        r"\bany (good )?(alternatives?|recommendations?)\b", r"\balternatives? (to|for)\b", r"\brecommend(ation)?s? (for|a|an)\b",
        r"\bhow do (you|i|people|we) (manage|track|handle|organi[sz]e|automate|deal with)\b", r"\bwhat do you use (for|to)\b",
        r"\bneed (a|an) (tool|app|software|way|solution|service)\b", r"\bsoftware (for|to)\b",
        # fr
        r"\bexiste[- ]t[- ]il\b", r"\bje cherche (un|une|des)\b", r"\bquel(le)?s? (logiciel|outil|appli|application|solution)", r"\bconnaissez[- ]vous\b",
        r"\bune alternative à\b", r"\bcomment (gérez|gérer|suivez|automatiser)\b",
        # es
        r"\b(busco|necesito) (un|una|algún|alguna)\b", r"\bhay (alg[uú]n|alguna)\b", r"\bqu[eé] (programa|herramienta|software|aplicaci[oó]n)\b", r"\balternativa a\b",
        # pt
        r"\b(procuro|preciso de) (um|uma)\b", r"\bexiste (algum|alguma)\b", r"\bqual (programa|ferramenta|software|aplicativo)\b",
        # de
        r"\bgibt es (ein|eine|einen)\b", r"\bich suche (ein|eine|einen)\b", r"\bwelche[sn]? (software|tool|programm)\b", r"\balternative zu\b",
        # it
        r"\b(cerco|esiste) (un|una|uno)\b", r"\bquale (programma|software|strumento)\b",
    ]),
    "frustration": _c([
        r"\bfrustrat\w*", r"\bannoying\b", r"\bpain(ful| point)?\b", r"\btired of\b", r"\bi hate\b", r"\bwaste (of )?(time|hours)\b",
        r"\btoo (expensive|complex|complicated|slow|clunky)\b", r"\bclunky\b", r"\bnightmare\b", r"\bmanually\b", r"\bspreadsheets?\b",
        r"\boverpriced\b", r"\btrop (cher|compliqué|lent)\b", r"\bgalère\b", r"\ben (ai|avons) marre\b", r"\bperte de temps\b",
        r"\bdemasiado (caro|complicado)\b", r"\bpérdida de tiempo\b", r"\bzu teuer\b", r"\bmuito caro\b", r"\btroppo caro\b",
    ]),
    "request": _c([
        r"\bi wish\b", r"\bwould (gladly |happily )?pay\b", r"\bwilling to pay\b", r"\bsomeone should (build|make)\b", r"\bi'?d pay\b",
        r"\bj'aimerais\b", r"\bje paierais\b", r"\bojal[aá]\b", r"\bpagar[ií]a\b", r"\bich würde\b.{0,40}\bzahlen\b", r"\beu pagaria\b",
    ]),
    "constraint": _c([
        r"\boffline\b", r"\bself[- ]hosted\b", r"\bopen[- ]source\b", r"\b(gdpr|rgpd)\b", r"\bwithout (a )?subscription\b",
        r"\bon[- ]prem(ise)?s?\b", r"\bsmall business(es)?\b", r"\bpetite entreprise\b", r"\bbudget\b", r"\bno[- ]code\b",
    ]),
}

MONEY_RE = re.compile(
    r"\b(pay|paid|paying|price|pricing|cost|costs|expensive|budget|customers?|clients?|revenue|subscription|invoices?|sales|"
    r"payer|prix|coût|cher|chiffre d'affaires|precio|pagar|clientes|ventas|preis|kosten|kunden)\b|[€$£]", re.I)
HARD_RE = re.compile(
    r"\b(hardware|medical|healthcare|hipaa|fda|bank|banking|insurance|regulat\w*|aviation|nuclear|médical|santé|banque|assurance)\b", re.I)
EXCLUDE_RE = re.compile(r"who is hiring|who wants to be hired|seeking freelancer|freelancer\?|monthly thread", re.I)


def tokens(s):
    out = []
    for t in TOKEN_RE.findall(normalize(s)):
        if t in STOPWORDS:
            continue
        if len(t) > 4 and t.endswith("s") and not t.endswith("ss"):
            t = t[:-1]
        if t in STOPWORDS:
            continue
        out.append(t)
    return out


def keywords(title, text, n=25, title_weight=2):
    c = Counter()
    for t in tokens(title):
        c[t] += title_weight
    for t in tokens(text):
        c[t] += 1
    return [t for t, _ in sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[:n]]


def match_signals(text):
    return {kind: sum(1 for p in pats if p.search(text)) for kind, pats in SIGNAL_PATTERNS.items()}


def sector_of(text):
    counts = {k: len(r.findall(text)) for k, r in SECTOR_RE.items()}
    best = max(SECTOR_ORDER, key=lambda k: (counts[k], -SECTOR_ORDER.index(k)))
    return best if counts[best] > 0 else "autre"
