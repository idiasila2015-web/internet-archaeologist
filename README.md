# Internet Archaeologist

Moteur autonome qui découvre des **opportunités économiques** en reliant des **besoins** exprimés publiquement sur Internet à des **solutions** existantes, et publie le résultat, preuves à l'appui, sur un tableau de bord en ligne.

- **100 % gratuit** : GitHub Actions + GitHub Pages + GitHub Models (offres gratuites), aucune carte bancaire.
- **100 % en ligne** : tout tourne dans le cloud GitHub toutes les 6 heures, aucun ordinateur personnel nécessaire.
- **Indépendant** : aucun serveur à louer, aucun service payant, aucune intervention manuelle.

Spécification d'origine : *INTERNET ARCHAEOLOGIST — Documentation V1.0 (2 décembre 2026)*.

## Fonctionnement

```
Sources autorisées → collecte → déduplication → vecteurs de sens e5 → langue → besoins / solutions
   → regroupement → rapprochement besoin ↔ solution → notation /100 → preuves → publication (GitHub Pages)
```

### Analyse sémantique (e5) et mode de secours

Le modèle libre **multilingual-e5-small** (licence MIT, ~470 Mo, 384 dimensions) est téléchargé depuis Hugging Face et exécuté **sur le processeur du runner GitHub Actions** : aucun compte, aucune clé, aucun quota d'appels, aucun coût. Le modèle est mis en cache entre deux passages (`actions/cache`) ; seuls les nouveaux documents sont vectorisés (~25 s pour 1 500 textes).

| Étape | Mode sémantique (e5) | Mode secours (règles) |
|---|---|---|
| Détection d'un besoin | motif de règle **confirmé** par e5 (score ≥ 0,01) ou e5 seul très sûr (≥ 0,035) | motifs multilingues uniquement |
| Regroupement | similarité ≥ 0,89 avec le message fondateur du groupe + au moins un terme commun | TF-IDF ≥ 0,25 |
| Besoin ↔ solution | similarité ≥ 0,85 **et** similarité lexicale ≥ 0,20 | TF-IDF ≥ 0,18 et 2 termes communs |

Seuils calibrés le 02/12/2026 sur ~1 250 messages réels (`archaeologist/semantic.py`). Le « score besoin » compare chaque message à 8 exemples de demandes et 8 exemples de discussions (en, fr, es).

**Repli automatique** : si l'installation de torch/sentence-transformers échoue, si le modèle ne se télécharge pas ou si moins de 80 % des besoins ont un vecteur, le moteur passe en mode règles sans s'arrêter. Quand e5 revient, les besoins analysés par règles seules sont réévalués automatiquement. Le mode actif est affiché sur le tableau de bord.

| Module (spéc.) | Fichier | Rôle |
|---|---|---|
| M01 Source Registry | `config/sources.json` | Sources, type, rôle, fréquence, conditions d'accès, fiabilité |
| M02 Collector | `archaeologist/collect.py` | API officielles, débit limité, User-Agent identifié, robots.txt pour les flux, collecte incrémentale |
| M03 Language Engine | `archaeologist/analyze.py`, `semantic.py` | Détection de langue (reproductible), texte original conservé, vecteurs de sens multilingues e5 |
| M04 Signal Extractor | `archaeologist/analyze.py`, `text.py` | Motifs de besoins en 6 langues (fr, en, es, pt, de, it), secteur, intensité, indice d'argent |
| M04+ Compréhension IA | `archaeologist/llm.py` | GitHub Models gratuit (inactif : service muet depuis le 02/12/2026, essai automatique à chaque passage) |
| M05 Solution Mapper | `archaeologist/analyze.py` | Show HN, GitHub (open source + licence), Product Hunt |
| M06 Graph Engine | table `relations` | `similar_to` (besoin ↔ besoin), `addressed_by` (besoin ↔ solution), avec score et termes communs |
| M07 Pattern Discovery | `archaeologist/discover.py` | Regroupement sémantique e5 (ou TF-IDF en secours), 5 motifs : besoin sans solution, solution open source à adapter, décalage géographique/linguistique, connexion intersectorielle, besoin mal servi |
| M08 Opportunity Judge | `discover.judge()` | Score /100 sur les 8 critères pondérés de la spéc. (section 7), confiance séparée |
| M09 Evidence Engine | table `evidence` | Chaque opportunité renvoie à ses messages sources et solutions ; sans preuve, rien n'est publié |
| M10 Learning Engine | tables `feedback`, `experiments` | Prévu (phase 4) : schéma prêt, rien d'automatique tant que non testé |

### Sources actuelles

| Source | Rôle | Accès |
|---|---|---|
| Hacker News — Ask HN | besoins | API officielle Algolia |
| Hacker News — commentaires « is there a tool / I wish… » | besoins | API officielle Algolia |
| Stack Exchange — Software Recommendations | besoins | API officielle (CC BY-SA) |
| Stack Exchange — Web Applications | besoins | API officielle (CC BY-SA) |
| Hacker News — Show HN | solutions | API officielle Algolia |
| GitHub — projets open source récents (e-commerce, stock, factures, CRM, ERP, caisse…) | solutions | API REST officielle |
| Product Hunt | solutions | Flux public (robots.txt vérifié) |

Ajouter une source = ajouter une entrée dans `config/sources.json` (types disponibles : `hn_algolia`, `stackexchange`, `github_search`, `rss`).
La première collecte d'une source remonte `backfill_days` jours (`backfill_pages` pages) ; les suivantes sont incrémentales.

### Notation (sur 100)

| Critère | Poids |
|---|---|
| Intensité du besoin | 20 |
| Signaux indépendants | 15 |
| Absence de solution satisfaisante *(plafonnée à 9 si aucune solution n'est trouvée : ne rien trouver est une preuve faible)* | 15 |
| Potentiel économique | 15 |
| Faible concurrence | 10 |
| Faisabilité technique | 10 |
| Potentiel international | 10 |
| Fiabilité des preuves | 5 |

Même données + même `SCORING_VERSION` = même score (testé). Le score est une **priorité d'investigation**, pas une promesse de revenus.

**Règle de publication** : un motif demande au moins 2 signaux ; un signal isolé n'est publié (statut « hypothèse ») que s'il exprime une demande explicite liée à de l'argent dans un secteur pilote.

## Hébergement gratuit

| Élément | Service | Détail |
|---|---|---|
| Exécution planifiée | GitHub Actions | `.github/workflows/engine.yml`, toutes les 6 h (UTC xx:41) + déclenchement manuel ; en pratique GitHub ne lance qu'environ 2 passages par jour, avec retard |
| Base de données | SQLite | Compressée sur la branche `data` (un seul commit écrasé à chaque passage : le dépôt ne grossit pas) |
| Tableau de bord | GitHub Pages | Site statique `site/` + fichiers JSON générés à chaque passage |
| Relais de secours | PC Windows (tâche `InternetArchaeologist_Relais`) | Toutes les 2 h, `outils/relance_si_arrete.ps1` relance le moteur si aucun passage depuis 14 h (PC allumé seulement) ; journal `outils/relance.log`, essai sans relance : `-Essai` |
| Analyse sémantique | Runner GitHub Actions (CPU) | e5 exécuté localement sur le runner, modèle en cache ; minutes illimitées (dépôt public) |
| Compréhension IA | GitHub Models | Inactif actuellement (voir limites) ; ne bloque rien |

Le dépôt est **public** (nécessaire pour les minutes Actions et Pages gratuites) : le code est visible par tous. Aucun secret n'y est stocké, seul le jeton automatique `GITHUB_TOKEN` est utilisé.

Garde-fous : rétention 180 jours (sauf documents servant de preuve), extraits courts (700 caractères), contenus collectés traités comme des données non fiables (jamais exécutés, affichés via `textContent`), petit commit de maintien d'activité tous les 45 jours pour que GitHub ne suspende pas la tâche planifiée.

## Tableau de bord

Écrans : Tableau de bord, Découvertes, Opportunités cachées, Besoins émergents, Radar techno, Moteur (sources + journal des tâches), Méthode.
Langues : français, anglais, espagnol, arabe (sens de lecture droite-à-gauche). Clair/sombre automatique, adapté au téléphone.

Chaque fiche d'opportunité affiche : score détaillé, confiance, explication de la connexion, preuves cliquables, solutions et concurrents, risques, et un test commercial minimal pour vérifier la volonté de payer.

## Utilisation locale (facultative)

```bash
pip install -r requirements.txt
pip install torch --index-url https://download.pytorch.org/whl/cpu   # facultatif : analyse e5
pip install -r requirements-semantic.txt                              # facultatif : analyse e5
python -m unittest discover -s tests          # tests hors ligne (encodeur factice pour e5)
python -m archaeologist.run --force           # collecte + analyse + publication dans site/data
python -m http.server -d site 8000            # tableau de bord sur http://localhost:8000
```

Options : `--no-collect` (réanalyser sans télécharger), `--no-semantic` (règles seules), `--db`, `--out`, `--sources`.
Variables : `GITHUB_TOKEN` (API GitHub + GitHub Models), `SEMANTIC_DISABLED=1`, `SEMANTIC_MODEL`, `IA_DISABLED=1`, `IA_MODEL`, `IA_REQUESTS_PER_RUN`.

## Limites connues (V1)

- Sources surtout anglophones et orientées technologie ; la détection multilingue est prête, d'autres sources doivent être ajoutées pour couvrir d'autres pays.
- e5-small reste un petit modèle : quelques faux besoins (questions d'opinion) passent encore le filtre ; les seuils sont à réajuster quand le corpus grandit.
- Les quotas gratuits peuvent changer : le moteur continue en mode dégradé (règles) si GitHub Models ne répond plus.
  **État au 02/12/2026 : GitHub Models ne répond plus (réponse « OK » vide, en local comme dans Actions) → le moteur tourne en mode règles.**
  Le journal du passage (étape `understand`) indique si le service revient.
- Seuls des entretiens ou des ventes test prouvent qu'un client paiera.

## Feuille de route

1. ✅ Fondations : dépôt, base, tableau de bord, déploiement automatique
2. ✅ Données : collecteur, langue, signaux, déduplication
3. ✅ Innovation centrale (V1) : graphe, motifs, notation, preuves
4. 🔄 Autonomie avancée : ✅ embeddings e5 (v1.1) ; ⏳ retours utilisateurs, mesure des faux rapprochements
5. ⏳ Commercialisation : comptes, alertes, rapports détaillés (freemium)
