/* Internet Archaeologist — tableau de bord statique.
   Tout le contenu collecté est inséré avec textContent (jamais innerHTML) : ce sont des données non fiables. */
"use strict";

const I18N = {
  fr: {
    nav_dashboard: "Tableau de bord", nav_discoveries: "Découvertes", nav_hidden: "Opportunités cachées",
    nav_needs: "Besoins émergents", nav_radar: "Radar techno", nav_engine: "Moteur", nav_method: "Méthode",
    dash_title: "Ce que le moteur a trouvé",
    dash_lead: "Besoins publiés sur Internet, reliés aux solutions existantes et classés selon des critères explicables. Un score indique une piste à étudier, jamais une rentabilité garantie.",
    k_documents: "documents collectés", k_signals: "besoins détectés", k_solutions: "solutions répertoriées",
    k_opps: "opportunités publiées", k_corroborated: "confirmées par ≥ 2 sources",
    mode_semantic: "analyse sémantique e5 active", mode_rules: "mode secours : règles par mots-clés",
    top_opps: "Meilleures pistes du moment", by_kind: "Types de découverte", by_sector: "Secteurs (intelligence de marché)",
    by_lang: "Langues des documents", last_run: "Dernière exécution", see_all: "Tout voir →",
    disc_title: "Découvertes", disc_lead: "Toutes les opportunités publiées, avec leurs preuves.",
    hidden_title: "Opportunités cachées",
    hidden_lead: "Connexions moins évidentes : solutions à transposer, décalages entre langues ou marchés, problèmes partagés par plusieurs secteurs, et hypothèses à vérifier.",
    needs_title: "Besoins émergents", needs_lead: "Derniers besoins, frustrations et demandes détectés.",
    radar_title: "Radar technologique", radar_lead: "Solutions et projets open source récents. « Sans besoin relié » = solution qui cherche peut-être encore son marché.",
    engine_title: "Moteur autonome", engine_lead: "État des sources, journal des tâches et erreurs. Le moteur tourne seul dans le cloud, sans ordinateur allumé.",
    method_title: "Méthode et limites",
    search: "Rechercher…", all_kinds: "Tous les types", all_sectors: "Tous les secteurs", sort_score: "Tri : score", sort_recent: "Tri : plus récentes",
    signals: "signaux", sources_n: "sources indépendantes", score: "Score", confidence: "Confiance",
    conf_high: "élevée", conf_medium: "moyenne", conf_low: "faible",
    st_corroborated: "corroborée", st_hypothesis: "hypothèse",
    kind_need_without_solution: "Besoin sans solution trouvée", kind_solution_to_adapt: "Solution open source à adapter",
    kind_geographic_gap: "Décalage géographique / linguistique", kind_cross_sector: "Connexion intersectorielle",
    kind_improve_existing: "Besoin mal servi",
    sec_commerce: "Commerce", sec_b2b: "Services aux entreprises", sec_software: "Logiciels", sec_autre: "Autres",
    crit_need_intensity: "Intensité du besoin", crit_independent_signals: "Signaux indépendants",
    crit_no_satisfying_solution: "Absence de solution satisfaisante", crit_economic_potential: "Potentiel économique",
    crit_low_competition: "Faible concurrence", crit_feasibility: "Faisabilité technique",
    crit_international: "Potentiel international", crit_evidence_reliability: "Fiabilité des preuves",
    why: "Pourquoi cette connexion", breakdown: "Score détaillé (sur 100)", evidence: "Preuves consultables",
    ev_need: "Besoin observé", ev_solution: "Solution existante", solutions: "Solutions et concurrents identifiés",
    risks: "Risques et informations manquantes", test: "Test commercial minimal", back: "← Retour",
    persona: "Concerne", first_seen: "Première détection", verified: "Vérifiée le", theme: "Thème",
    risk_wtp_unverified: "La volonté de payer n'est pas encore vérifiée.",
    risk_single_source: "Une seule source : à recouper ailleurs.",
    risk_few_signals: "Peu de signaux : peut être un cas isolé.",
    risk_competition: "Plusieurs solutions proches existent déjà.",
    risk_english_mostly: "Sources surtout anglophones : le besoin peut différer ailleurs.",
    risk_stale: "Signaux de plus de 30 jours : vérifier qu'ils sont toujours actuels.",
    risk_regulated: "Domaine réglementé ou matériel : coûts et contraintes plus élevés.",
    test_landing_page: "Publier une page décrivant la solution avec une inscription « me prévenir », et la partager là où le besoin a été exprimé. Objectif : au moins 20 inscriptions qualifiées.",
    test_concierge: "Installer le projet open source pour 3 personnes qui ont ce besoin, à la main, et leur proposer un prix. Mesurer combien acceptent.",
    test_localized_landing: "Traduire et adapter l'offre pour le marché où le besoin existe, puis mesurer l'intérêt sur une page locale.",
    test_interviews: "Mener 5 entretiens dans chaque secteur concerné pour confirmer que le problème est bien le même.",
    test_competitor_reviews: "Lire les avis négatifs des solutions existantes pour trouver ce qui manque, puis proposer cette seule fonction.",
    why_shared: "Termes communs", why_best: "Solution la plus proche", why_none: "Aucune solution assez proche trouvée dans le corpus actuel.",
    why_signals: (n, k) => `${n} message(s) expriment ce besoin, venant de ${k} auteur(s)/source(s) distincts.`,
    col_need: "Besoin", col_sector: "Secteur", col_lang: "Langue", col_date: "Date", col_source: "Source",
    col_solution: "Solution", col_license: "Licence", col_status: "Relié", matched: "relié à un besoin", orphan: "sans besoin relié",
    col_state: "État", col_role: "Rôle", col_freq: "Fréquence", col_docs: "Docs", col_last: "Dernière collecte", col_step: "Étape", col_items: "Éléments", col_error: "Erreur",
    role_needs: "besoins", role_solutions: "solutions", hours: "h", sources_title: "Registre des sources", jobs_title: "Journal des tâches",
    empty: "Aucune donnée pour l'instant : le moteur tourne toutes les 6 heures.", loading: "Chargement…",
    load_error: "Les données ne sont pas encore disponibles.", only_open: "Open source uniquement", via_ai: "besoin reformulé par IA",
    foot: "Données issues de sources publiques autorisées (API officielles, flux publics). Chaque découverte renvoie à ses sources. Scores = priorité d'investigation, pas une promesse de revenus.",
    method_html: [
      ["Ce que fait le moteur", "Toutes les 6 heures, il collecte des messages publics (Hacker News, Stack Exchange, GitHub, Product Hunt) via leurs API ou flux officiels, détecte la langue, repère les besoins exprimés, regroupe ceux qui se ressemblent et cherche les solutions qui y répondent. Le sens des textes est analysé par le modèle libre multilingual-e5-small, exécuté gratuitement dans GitHub Actions (comparaison possible entre langues) ; s'il est indisponible, des règles par mots-clés prennent le relais."],
      ["Comment le score est calculé", "8 critères fixes et publics : intensité du besoin (20), signaux indépendants (15), absence de solution satisfaisante (15), potentiel économique (15), faible concurrence (10), faisabilité (10), potentiel international (10), fiabilité des preuves (5). Même données = même score."],
      ["Règle de publication", "Une découverte n'est publiée que si elle renvoie à des sources consultables. Avec un seul signal, elle reste marquée « hypothèse »."],
      ["Limites", "Les sources actuelles sont surtout anglophones et orientées technologie. Ne pas trouver de solution dans notre corpus ne prouve pas qu'il n'en existe aucune. Seuls des entretiens ou des ventes test prouvent qu'un client paiera."],
      ["Respect des sources", "API officielles uniquement, débit limité, robots.txt respecté, aucun contournement de connexion ou de protection. Seuls de courts extraits sont conservés, avec un lien vers l'original."],
    ],
  },
};

I18N.en = Object.assign({}, I18N.fr, {
  nav_dashboard: "Dashboard", nav_discoveries: "Discoveries", nav_hidden: "Hidden opportunities", nav_needs: "Emerging needs",
  nav_radar: "Tech radar", nav_engine: "Engine", nav_method: "Method",
  dash_title: "What the engine found",
  dash_lead: "Needs published on the Internet, linked to existing solutions and ranked with explainable criteria. A score marks a lead worth investigating, never guaranteed profit.",
  k_documents: "documents collected", k_signals: "needs detected", k_solutions: "solutions indexed", k_opps: "published opportunities",
  k_corroborated: "confirmed by ≥ 2 sources", top_opps: "Top leads right now",
  mode_semantic: "e5 semantic analysis active", mode_rules: "fallback mode: keyword rules", by_kind: "Discovery types",
  by_sector: "Sectors (market intelligence)", by_lang: "Document languages", last_run: "Last run", see_all: "See all →",
  disc_title: "Discoveries", disc_lead: "All published opportunities, with their evidence.", hidden_title: "Hidden opportunities",
  hidden_lead: "Less obvious connections: solutions to transpose, gaps between languages or markets, problems shared across sectors, and hypotheses to check.",
  needs_title: "Emerging needs", needs_lead: "Latest needs, frustrations and requests detected.",
  radar_title: "Technology radar", radar_lead: "Recent solutions and open source projects. “No linked need” = a solution that may still be looking for its market.",
  engine_title: "Autonomous engine", engine_lead: "Source status, job log and errors. The engine runs on its own in the cloud, no computer needed.",
  method_title: "Method and limits", search: "Search…", all_kinds: "All types", all_sectors: "All sectors", sort_score: "Sort: score",
  sort_recent: "Sort: newest", signals: "signals", sources_n: "independent sources", score: "Score", confidence: "Confidence",
  conf_high: "high", conf_medium: "medium", conf_low: "low", st_corroborated: "corroborated", st_hypothesis: "hypothesis",
  kind_need_without_solution: "Need with no solution found", kind_solution_to_adapt: "Open source solution to adapt",
  kind_geographic_gap: "Geographic / language gap", kind_cross_sector: "Cross-sector connection", kind_improve_existing: "Underserved need",
  sec_commerce: "Commerce", sec_b2b: "Business services", sec_software: "Software", sec_autre: "Other",
  crit_need_intensity: "Need intensity", crit_independent_signals: "Independent signals", crit_no_satisfying_solution: "No satisfying solution",
  crit_economic_potential: "Economic potential", crit_low_competition: "Low competition", crit_feasibility: "Technical feasibility",
  crit_international: "International potential", crit_evidence_reliability: "Evidence reliability",
  why: "Why this connection", breakdown: "Score breakdown (out of 100)", evidence: "Verifiable evidence", ev_need: "Observed need",
  ev_solution: "Existing solution", solutions: "Solutions and competitors found", risks: "Risks and missing information",
  test: "Minimal market test", back: "← Back", persona: "Who", first_seen: "First detected", verified: "Checked on", theme: "Theme",
  risk_wtp_unverified: "Willingness to pay is not verified yet.", risk_single_source: "Single source: cross-check elsewhere.",
  risk_few_signals: "Few signals: may be an isolated case.", risk_competition: "Several close solutions already exist.",
  risk_english_mostly: "Mostly English-language sources: the need may differ elsewhere.",
  risk_stale: "Signals older than 30 days: check they are still current.", risk_regulated: "Regulated or hardware domain: higher costs and constraints.",
  test_landing_page: "Publish a page describing the solution with a “notify me” sign-up and share it where the need was expressed. Goal: at least 20 qualified sign-ups.",
  test_concierge: "Set up the open source project by hand for 3 people who have this need and offer them a price. Measure how many accept.",
  test_localized_landing: "Translate and adapt the offer for the market where the need exists, then measure interest on a local page.",
  test_interviews: "Run 5 interviews in each sector involved to confirm the problem really is the same.",
  test_competitor_reviews: "Read negative reviews of existing solutions to find what is missing, then offer only that feature.",
  why_shared: "Shared terms", why_best: "Closest solution", why_none: "No close enough solution found in the current corpus.",
  why_signals: (n, k) => `${n} post(s) express this need, from ${k} distinct author(s)/source(s).`,
  col_need: "Need", col_sector: "Sector", col_lang: "Language", col_date: "Date", col_source: "Source", col_solution: "Solution",
  col_license: "License", col_status: "Linked", col_state: "Status", matched: "linked to a need", orphan: "no linked need", col_role: "Role",
  col_freq: "Frequency", col_docs: "Docs", col_last: "Last collected", col_step: "Step", col_items: "Items", col_error: "Error",
  role_needs: "needs", role_solutions: "solutions", sources_title: "Source registry", jobs_title: "Job log",
  empty: "No data yet: the engine runs every 6 hours.", loading: "Loading…", load_error: "Data is not available yet.",
  only_open: "Open source only", via_ai: "need rephrased by AI",
  foot: "Data from authorised public sources (official APIs, public feeds). Every discovery links to its sources. Scores = investigation priority, not a revenue promise.",
  method_html: [
    ["What the engine does", "Every 6 hours it collects public posts (Hacker News, Stack Exchange, GitHub, Product Hunt) through their official APIs or feeds, detects the language, spots expressed needs, groups similar ones and looks for solutions that address them. Meaning is analysed by the open multilingual-e5-small model, run for free inside GitHub Actions (works across languages); if it is unavailable, keyword rules take over."],
    ["How the score works", "8 fixed, public criteria: need intensity (20), independent signals (15), no satisfying solution (15), economic potential (15), low competition (10), feasibility (10), international potential (10), evidence reliability (5). Same data = same score."],
    ["Publication rule", "A discovery is published only if it links to verifiable sources. With a single signal it stays marked “hypothesis”."],
    ["Limits", "Current sources are mostly English and tech-oriented. Not finding a solution in our corpus does not prove none exists. Only interviews or test sales prove a customer will pay."],
    ["Respecting sources", "Official APIs only, rate-limited, robots.txt respected, no bypassing of logins or protections. Only short excerpts are kept, with a link to the original."],
  ],
});

I18N.es = Object.assign({}, I18N.en, {
  nav_dashboard: "Panel", nav_discoveries: "Descubrimientos", nav_hidden: "Oportunidades ocultas", nav_needs: "Necesidades emergentes",
  nav_radar: "Radar tecnológico", nav_engine: "Motor", nav_method: "Método",
  dash_title: "Lo que encontró el motor",
  dash_lead: "Necesidades publicadas en Internet, vinculadas a soluciones existentes y clasificadas con criterios explicables. Una puntuación indica una pista a estudiar, nunca una rentabilidad garantizada.",
  k_documents: "documentos recopilados", k_signals: "necesidades detectadas", k_solutions: "soluciones registradas",
  k_opps: "oportunidades publicadas", k_corroborated: "confirmadas por ≥ 2 fuentes", top_opps: "Mejores pistas del momento",
  mode_semantic: "análisis semántico e5 activo", mode_rules: "modo de respaldo: reglas de palabras clave",
  by_kind: "Tipos de descubrimiento", by_sector: "Sectores (inteligencia de mercado)", by_lang: "Idiomas de los documentos",
  last_run: "Última ejecución", see_all: "Ver todo →", disc_title: "Descubrimientos", disc_lead: "Todas las oportunidades publicadas, con sus pruebas.",
  hidden_title: "Oportunidades ocultas", needs_title: "Necesidades emergentes", radar_title: "Radar tecnológico",
  engine_title: "Motor autónomo", method_title: "Método y límites", search: "Buscar…", all_kinds: "Todos los tipos",
  all_sectors: "Todos los sectores", sort_score: "Orden: puntuación", sort_recent: "Orden: recientes", signals: "señales",
  sources_n: "fuentes independientes", score: "Puntuación", confidence: "Confianza", conf_high: "alta", conf_medium: "media", conf_low: "baja",
  st_corroborated: "corroborada", st_hypothesis: "hipótesis",
  kind_need_without_solution: "Necesidad sin solución encontrada", kind_solution_to_adapt: "Solución open source para adaptar",
  kind_geographic_gap: "Desfase geográfico / lingüístico", kind_cross_sector: "Conexión intersectorial", kind_improve_existing: "Necesidad mal atendida",
  sec_commerce: "Comercio", sec_b2b: "Servicios a empresas", sec_software: "Software", sec_autre: "Otros",
  why: "Por qué esta conexión", breakdown: "Puntuación detallada (sobre 100)", evidence: "Pruebas verificables",
  ev_need: "Necesidad observada", ev_solution: "Solución existente", solutions: "Soluciones y competidores", risks: "Riesgos e información faltante",
  test: "Prueba comercial mínima", back: "← Volver", persona: "Afecta a", first_seen: "Primera detección", verified: "Verificada el", theme: "Tema",
  empty: "Aún no hay datos: el motor se ejecuta cada 6 horas.", loading: "Cargando…", load_error: "Los datos aún no están disponibles.",
  only_open: "Solo open source", col_need: "Necesidad", col_sector: "Sector", col_lang: "Idioma", col_date: "Fecha", col_source: "Fuente",
  col_state: "Estado", col_solution: "Solución", col_license: "Licencia", col_status: "Vinculada", matched: "vinculada a una necesidad", orphan: "sin necesidad vinculada",
  sources_title: "Registro de fuentes", jobs_title: "Registro de tareas",
});

I18N.ar = Object.assign({}, I18N.en, {
  nav_dashboard: "لوحة القيادة", nav_discoveries: "الاكتشافات", nav_hidden: "فرص خفية", nav_needs: "احتياجات ناشئة",
  nav_radar: "رادار التقنيات", nav_engine: "المحرك", nav_method: "المنهجية",
  dash_title: "ما وجده المحرك",
  dash_lead: "احتياجات منشورة على الإنترنت، مربوطة بالحلول الموجودة ومرتبة وفق معايير قابلة للتفسير. الدرجة تشير إلى فكرة تستحق الدراسة، وليست ضمانًا للربح.",
  k_documents: "وثيقة مجمّعة", k_signals: "احتياج مكتشف", k_solutions: "حل مسجّل", k_opps: "فرصة منشورة", k_corroborated: "مؤكدة من مصدرين أو أكثر",
  top_opps: "أفضل الفرص حاليًا", mode_semantic: "التحليل الدلالي e5 مفعّل", mode_rules: "وضع احتياطي: قواعد الكلمات المفتاحية", by_kind: "أنواع الاكتشاف", by_sector: "القطاعات", by_lang: "لغات الوثائق", last_run: "آخر تشغيل", see_all: "عرض الكل ←",
  disc_title: "الاكتشافات", disc_lead: "جميع الفرص المنشورة مع أدلتها.", hidden_title: "فرص خفية", needs_title: "احتياجات ناشئة",
  radar_title: "رادار التقنيات", engine_title: "المحرك الذاتي", method_title: "المنهجية والحدود", search: "بحث…",
  all_kinds: "كل الأنواع", all_sectors: "كل القطاعات", sort_score: "الترتيب: الدرجة", sort_recent: "الترتيب: الأحدث",
  signals: "إشارات", sources_n: "مصادر مستقلة", score: "الدرجة", confidence: "الثقة", conf_high: "عالية", conf_medium: "متوسطة", conf_low: "منخفضة",
  st_corroborated: "مؤكدة", st_hypothesis: "فرضية",
  kind_need_without_solution: "احتياج بلا حل معروف", kind_solution_to_adapt: "حل مفتوح المصدر قابل للتكييف",
  kind_geographic_gap: "فجوة جغرافية / لغوية", kind_cross_sector: "صلة بين قطاعات", kind_improve_existing: "احتياج غير مخدوم جيدًا",
  sec_commerce: "التجارة", sec_b2b: "خدمات الشركات", sec_software: "البرمجيات", sec_autre: "أخرى",
  why: "سبب هذا الربط", breakdown: "تفصيل الدرجة (من 100)", evidence: "أدلة قابلة للتحقق", ev_need: "احتياج ملاحظ", ev_solution: "حل موجود",
  solutions: "الحلول والمنافسون", risks: "المخاطر والمعلومات الناقصة", test: "اختبار تجاري بسيط", back: "→ رجوع",
  persona: "المعنيون", first_seen: "أول اكتشاف", verified: "تاريخ التحقق", theme: "الموضوع",
  empty: "لا توجد بيانات بعد: يعمل المحرك كل 6 ساعات.", loading: "جارٍ التحميل…", load_error: "البيانات غير متاحة بعد.",
  only_open: "مفتوح المصدر فقط", col_need: "الاحتياج", col_sector: "القطاع", col_lang: "اللغة", col_date: "التاريخ", col_source: "المصدر",
  col_state: "الحالة", col_solution: "الحل", col_license: "الرخصة", col_status: "مرتبط", matched: "مرتبط باحتياج", orphan: "بلا احتياج مرتبط",
  sources_title: "سجل المصادر", jobs_title: "سجل المهام",
});

const KINDS = ["need_without_solution", "solution_to_adapt", "geographic_gap", "cross_sector", "improve_existing"];
const SECTORS = ["commerce", "b2b", "software", "autre"];
const HIDDEN_KINDS = new Set(["solution_to_adapt", "geographic_gap", "cross_sector"]);
const NAV = ["dashboard", "discoveries", "hidden", "needs", "radar", "engine", "method"];

let LANG = "fr";
try { LANG = localStorage.getItem("ia-lang") || (navigator.language || "fr").slice(0, 2); } catch (e) { /* stockage indisponible */ }
if (!I18N[LANG]) LANG = "fr";
const t = (k) => (I18N[LANG][k] !== undefined ? I18N[LANG][k] : I18N.fr[k] !== undefined ? I18N.fr[k] : k);

const DATA = {};
async function load(name) {
  if (DATA[name] !== undefined) return DATA[name];
  try {
    const r = await fetch(`data/${name}.json`, { cache: "no-cache" });
    DATA[name] = r.ok ? await r.json() : null;
  } catch (e) { DATA[name] = null; }
  return DATA[name];
}

/* Construction sûre du DOM */
function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") el.className = v;
    else if (k === "style") el.style.cssText = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "href") el.setAttribute("href", safeUrl(v));
    else el.setAttribute(k, v);
  }
  for (const kid of kids.flat(Infinity)) {
    if (kid === null || kid === undefined || kid === false) continue;
    el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
  return el;
}
function safeUrl(u) {
  if (typeof u !== "string") return "#";
  if (u.startsWith("#")) return u;
  try { const p = new URL(u); return (p.protocol === "https:" || p.protocol === "http:") ? p.href : "#"; } catch (e) { return "#"; }
}
const ext = (url, text) => h("a", { href: url, target: "_blank", rel: "noopener noreferrer nofollow" }, text);
const fmtDate = (s) => {
  if (!s) return "—";
  try { return new Date(s).toLocaleDateString(LANG === "ar" ? "ar" : LANG, { year: "numeric", month: "short", day: "numeric" }); } catch (e) { return s.slice(0, 10); }
};
const fmtDateTime = (s) => {
  if (!s) return "—";
  try { return new Date(s).toLocaleString(LANG === "ar" ? "ar" : LANG, { dateStyle: "medium", timeStyle: "short" }); } catch (e) { return s; }
};
const num = (n) => (n === null || n === undefined ? "—" : Number(n).toLocaleString(LANG === "ar" ? "ar" : LANG));

function bars(obj, labelFn) {
  const entries = Object.entries(obj || {}).sort((a, b) => b[1] - a[1]);
  if (!entries.length) return h("p", { class: "muted" }, t("empty"));
  const max = Math.max(...entries.map((e) => e[1]));
  return h("div", { class: "bars" }, entries.map(([k, v]) =>
    h("div", { class: "barrow" },
      h("span", null, labelFn ? labelFn(k) : k),
      h("div", { class: "track" }, h("div", { class: "fill", style: `width:${(100 * v / max).toFixed(1)}%` })),
      h("span", { class: "n" }, num(v)))));
}

function scoreRing(score) {
  return h("div", { class: "score", style: `--p:${Math.max(0, Math.min(100, score))}`, "aria-label": `${t("score")} ${score}/100` },
    h("span", null, Math.round(score)));
}

function oppCard(o) {
  return h("a", { class: "card", href: `#/opp/${o.id}` },
    scoreRing(o.score),
    h("div", null,
      h("h3", null, o.title),
      h("div", { class: "meta" },
        h("span", null, `${o.signals} ${t("signals")}`),
        h("span", null, `${o.independent} ${t("sources_n")}`),
        h("span", null, `${t("confidence")} : ${t("conf_" + o.confidence)}`),
        h("span", null, fmtDate(o.first_seen))),
      h("div", { class: "tags" },
        h("span", { class: "tag kind" }, t("kind_" + o.kind)),
        h("span", { class: "tag " + (o.status === "corroborated" ? "good" : "warn") }, t("st_" + o.status)),
        o.sectors.map((s) => h("span", { class: "tag" }, t("sec_" + s))))));
}

function header(titleKey, leadKey) {
  return [h("h1", null, t(titleKey)), leadKey ? h("p", { class: "lead" }, t(leadKey)) : null];
}

/* ------------------------------------------------------------------ vues */

async function viewDashboard() {
  const [stats, opps] = await Promise.all([load("stats"), load("opportunities")]);
  if (!stats) return [header("dash_title", "dash_lead"), h("div", { class: "empty" }, t("load_error"))];
  const kpi = (v, k) => h("div", { class: "kpi" }, h("b", null, num(v)), h("span", null, t(k)));
  return [
    header("dash_title", "dash_lead"),
    h("div", { class: "kpis" },
      kpi(stats.documents, "k_documents"), kpi(stats.signals, "k_signals"), kpi(stats.solutions, "k_solutions"),
      kpi((opps || []).length, "k_opps"), kpi(stats.corroborated, "k_corroborated")),
    h("p", { class: "muted" }, `${t("last_run")} : ${fmtDateTime(stats.last_run && stats.last_run.at)} · `,
      h("span", { class: stats.analysis_mode && stats.analysis_mode.semantic ? "ok" : "err" },
        stats.analysis_mode && stats.analysis_mode.semantic ? t("mode_semantic") : t("mode_rules"))),
    h("h2", null, t("top_opps")),
    (opps && opps.length) ? h("div", { class: "cards" }, opps.slice(0, 6).map(oppCard)) : h("div", { class: "empty" }, t("empty")),
    h("p", null, h("a", { href: "#/discoveries" }, t("see_all"))),
    h("div", { class: "grid2" },
      h("div", { class: "panel" }, h("h2", { style: "margin-top:0" }, t("by_kind")), bars(stats.by_kind, (k) => t("kind_" + k))),
      h("div", { class: "panel" }, h("h2", { style: "margin-top:0" }, t("by_sector")), bars(stats.needs_by_sector, (k) => t("sec_" + k))),
      h("div", { class: "panel" }, h("h2", { style: "margin-top:0" }, t("by_lang")), bars(stats.languages))),
  ];
}

async function viewList(filterFn, titleKey, leadKey) {
  const opps = (await load("opportunities")) || [];
  const base = opps.filter(filterFn);
  const list = h("div", { class: "cards" });
  const q = h("input", { type: "search", placeholder: t("search"), "aria-label": t("search") });
  const kind = h("select", { "aria-label": t("all_kinds") }, h("option", { value: "" }, t("all_kinds")),
    KINDS.map((k) => h("option", { value: k }, t("kind_" + k))));
  const sector = h("select", { "aria-label": t("all_sectors") }, h("option", { value: "" }, t("all_sectors")),
    SECTORS.map((s) => h("option", { value: s }, t("sec_" + s))));
  const sort = h("select", { "aria-label": t("sort_score") },
    h("option", { value: "score" }, t("sort_score")), h("option", { value: "recent" }, t("sort_recent")));
  const render = () => {
    const needle = q.value.trim().toLowerCase();
    let rows = base.filter((o) =>
      (!kind.value || o.kind === kind.value) &&
      (!sector.value || o.sectors.includes(sector.value)) &&
      (!needle || (o.title + " " + o.theme.join(" ")).toLowerCase().includes(needle)));
    if (sort.value === "recent") rows = rows.slice().sort((a, b) => (b.first_seen || "").localeCompare(a.first_seen || ""));
    list.replaceChildren(...(rows.length ? rows.map(oppCard) : [h("div", { class: "empty" }, t("empty"))]));
  };
  [q, kind, sector, sort].forEach((el) => el.addEventListener("input", render));
  render();
  return [header(titleKey, leadKey), h("div", { class: "filters" }, q, kind, sector, sort), list];
}

async function viewOpp(id) {
  const opps = (await load("opportunities")) || [];
  const o = opps.find((x) => x.id === id);
  if (!o) return [h("a", { class: "back", href: "#/discoveries" }, t("back")), h("div", { class: "empty" }, t("load_error"))];
  const ex = o.explanation || {};
  const maxes = { need_intensity: 20, independent_signals: 15, no_satisfying_solution: 15, economic_potential: 15,
    low_competition: 10, feasibility: 10, international: 10, evidence_reliability: 5 };
  const needs = o.evidence.filter((e) => e.role === "need");
  const sols = o.evidence.filter((e) => e.role === "solution");
  const ev = (e) => h("div", { class: "ev" },
    ext(e.url, e.title || e.url),
    h("div", { class: "meta" }, h("span", null, e.source_id), h("span", null, fmtDate(e.date))),
    e.excerpt ? h("p", null, e.excerpt) : null);
  return [
    h("a", { class: "back", href: "#/discoveries" }, t("back")),
    h("div", { class: "detail" },
      h("div", { style: "display:flex;gap:16px;align-items:center;flex-wrap:wrap" }, scoreRing(o.score),
        h("div", { style: "flex:1;min-width:220px" }, h("h1", null, o.title),
          h("div", { class: "tags" },
            h("span", { class: "tag kind" }, t("kind_" + o.kind)),
            h("span", { class: "tag " + (o.status === "corroborated" ? "good" : "warn") }, t("st_" + o.status)),
            h("span", { class: "tag" }, `${t("confidence")} : ${t("conf_" + o.confidence)}`),
            o.sectors.map((s) => h("span", { class: "tag" }, t("sec_" + s))),
            ex.method === "llm" ? h("span", { class: "tag" }, t("via_ai")) : null))),
      h("p", { class: "meta" },
        ex.persona ? h("span", null, `${t("persona")} : ${ex.persona}`) : null,
        h("span", null, `${t("theme")} : ${o.theme.join(", ")}`),
        h("span", null, `${t("first_seen")} : ${fmtDate(o.first_seen)}`),
        h("span", null, `${t("verified")} : ${fmtDate(o.verified_at)}`)),
      h("div", { class: "grid2" },
        h("div", { class: "panel" },
          h("h2", { style: "margin-top:0" }, t("why")),
          h("p", null, t("why_signals")(ex.signals, ex.independent)),
          ex.best_solution
            ? h("p", null, `${t("why_best")} : `, h("b", null, ex.best_solution), ` (${Math.round(ex.best_sim * 100)} %)`)
            : h("p", null, t("why_none")),
          h("p", { class: "muted" }, `${t("why_shared")} : ${(ex.shared_terms || []).join(", ")}`)),
        h("div", { class: "panel breakdown" },
          h("h2", { style: "margin-top:0" }, t("breakdown")),
          h("div", { class: "bars" }, Object.entries(o.breakdown).map(([k, v]) =>
            h("div", { class: "barrow" }, h("span", null, t("crit_" + k)),
              h("div", { class: "track" }, h("div", { class: "fill", style: `width:${(100 * v / maxes[k]).toFixed(0)}%` })),
              h("span", { class: "n" }, `${v}/${maxes[k]}`)))))),
      h("h2", null, t("test")), h("div", { class: "note" }, t("test_" + o.test)),
      h("h2", null, t("risks")), h("ul", { class: "plain" }, o.risks.map((r) => h("li", null, t("risk_" + r)))),
      h("h2", null, `${t("evidence")} — ${t("ev_need")} (${needs.length})`), h("div", { class: "panel" }, needs.map(ev)),
      sols.length ? [h("h2", null, `${t("solutions")} (${sols.length})`), h("div", { class: "panel" }, sols.map(ev))] : null),
  ];
}

async function viewNeeds() {
  const needs = (await load("needs")) || [];
  return [header("needs_title", "needs_lead"),
    needs.length ? h("div", { class: "panel tablewrap" }, h("table", null,
      h("thead", null, h("tr", null, ["col_need", "col_sector", "col_lang", "col_date", "col_source"].map((k) => h("th", null, t(k))))),
      h("tbody", null, needs.map((n) => h("tr", null,
        h("td", null, ext(n.url, n.problem || n.title), n.problem ? h("div", { class: "muted" }, n.title) : null),
        h("td", null, t("sec_" + n.sector)), h("td", null, n.language), h("td", null, fmtDate(n.published_at)),
        h("td", { class: "muted" }, n.source_id))))))
      : h("div", { class: "empty" }, t("empty"))];
}

async function viewRadar() {
  const radar = (await load("radar")) || [];
  const only = h("input", { type: "checkbox", id: "oo" });
  const q = h("input", { type: "search", placeholder: t("search"), "aria-label": t("search") });
  const body = h("tbody");
  const render = () => {
    const needle = q.value.trim().toLowerCase();
    const rows = radar.filter((r) => (!only.checked || r.open_source) &&
      (!needle || (r.name + " " + (r.description || "")).toLowerCase().includes(needle)));
    body.replaceChildren(...rows.map((r) => h("tr", null,
      h("td", null, ext(r.url, r.name), h("div", { class: "muted" }, r.description || "")),
      h("td", null, t("sec_" + r.category)), h("td", null, r.license || (r.open_source ? "OSS" : "—")),
      h("td", { class: r.matched ? "ok" : "muted" }, r.matched ? t("matched") : t("orphan")),
      h("td", null, fmtDate(r.published_at)))));
  };
  only.addEventListener("change", render); q.addEventListener("input", render); render();
  return [header("radar_title", "radar_lead"),
    h("div", { class: "filters" }, q, h("label", { for: "oo", style: "display:flex;gap:6px;align-items:center" }, only, t("only_open"))),
    h("div", { class: "panel tablewrap" }, h("table", null,
      h("thead", null, h("tr", null, ["col_solution", "col_sector", "col_license", "col_status", "col_date"].map((k) => h("th", null, t(k))))),
      body))];
}

async function viewEngine() {
  const eng = await load("engine");
  if (!eng) return [header("engine_title", "engine_lead"), h("div", { class: "empty" }, t("load_error"))];
  return [header("engine_title", "engine_lead"),
    h("h2", null, t("sources_title")),
    h("div", { class: "panel tablewrap" }, h("table", null,
      h("thead", null, h("tr", null, ["col_source", "col_role", "col_freq", "col_docs", "col_last", "col_state"].map((k) => h("th", null, t(k))))),
      h("tbody", null, eng.sources.map((s) => h("tr", null,
        h("td", null, ext(s.url, s.name), h("div", { class: "muted" }, s.terms || "")),
        h("td", null, t("role_" + s.role)), h("td", null, `${s.frequency_hours} ${t("hours")}`),
        h("td", null, num(s.documents)), h("td", null, fmtDateTime(s.last_run)),
        h("td", { class: s.last_status === "ok" ? "ok" : "err" }, s.last_status || "—", s.last_error ? h("div", { class: "muted" }, s.last_error) : null)))))),
    h("h2", null, t("jobs_title")),
    h("div", { class: "panel tablewrap" }, h("table", null,
      h("thead", null, h("tr", null, ["col_date", "col_step", "col_state", "col_items", "col_error"].map((k) => h("th", null, t(k))))),
      h("tbody", null, eng.jobs.map((j) => h("tr", null,
        h("td", null, fmtDateTime(j.started_at)), h("td", null, j.step),
        h("td", { class: j.status === "ok" ? "ok" : "err" }, j.status), h("td", null, num(j.items)),
        h("td", { class: "muted" }, j.error || ""))))))];
}

function viewMethod() {
  return [h("h1", null, t("method_title")),
    t("method_html").map(([title, text]) => [h("h2", null, title), h("p", null, text)])];
}

/* ------------------------------------------------------------------ routeur */

async function route() {
  const app = document.getElementById("app");
  const parts = (location.hash || "#/dashboard").slice(2).split("/");
  const page = parts[0] || "dashboard";
  document.querySelectorAll("#nav a").forEach((a) => a.classList.toggle("on", a.dataset.page === page));
  app.replaceChildren(h("p", { class: "muted" }, t("loading")));
  let view;
  switch (page) {
    case "discoveries": view = await viewList(() => true, "disc_title", "disc_lead"); break;
    case "hidden": view = await viewList((o) => HIDDEN_KINDS.has(o.kind) || o.status === "hypothesis", "hidden_title", "hidden_lead"); break;
    case "needs": view = await viewNeeds(); break;
    case "radar": view = await viewRadar(); break;
    case "engine": view = await viewEngine(); break;
    case "method": view = viewMethod(); break;
    case "opp": view = await viewOpp(parts[1]); break;
    default: view = await viewDashboard();
  }
  app.replaceChildren(...[view].flat(Infinity).filter(Boolean));
  window.scrollTo(0, 0);
}

function chrome() {
  document.documentElement.lang = LANG;
  document.documentElement.dir = LANG === "ar" ? "rtl" : "ltr";
  document.getElementById("nav").replaceChildren(...NAV.map((p) => h("a", { href: `#/${p}`, "data-page": p }, t("nav_" + p))));
  document.getElementById("foot").textContent = t("foot");
  const sel = document.getElementById("lang");
  sel.value = LANG;
}

document.getElementById("lang").addEventListener("change", (e) => {
  LANG = e.target.value;
  try { localStorage.setItem("ia-lang", LANG); } catch (err) { /* ignoré */ }
  chrome(); route();
});
window.addEventListener("hashchange", route);
chrome();
route();
