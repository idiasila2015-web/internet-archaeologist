# Internet Archaeologist

Moteur autonome qui découvre des **opportunités économiques** en reliant des **besoins** exprimés publiquement sur Internet à des **solutions** existantes, et publie le résultat, preuves à l'appui, sur un tableau de bord en ligne.

- **100 % gratuit** : GitHub Actions + GitHub Pages + GitHub Models (offres gratuites), aucune carte bancaire.
- **100 % en ligne** : tout tourne dans le cloud GitHub toutes les 6 heures, aucun ordinateur personnel nécessaire.
- **Indépendant** : aucun serveur à louer, aucun service payant, aucune intervention manuelle.

Spécification d'origine : *INTERNET ARCHAEOLOGIST — Documentation V1.0 (2 décembre 2026)*.

## Fonctionnement

```
Sources autorisées → collecte → déduplication → langue → besoins / solutions
   → compréhension IA (optionnelle) → regroupement → rapprochement besoin ↔ solution
   → notation /100 → preuves → publication (GitHub Pages)
```

| Module (spéc.) | Fichier | Rôle |
|---|---|---|
| M01 Source Registry | `config/sources.json` | Sources, type, rôle, fréquence, conditions d'accès, fiabilité |
| M02 Collector | `archaeologist/collect.py` | API officielles, débit limité, User-Agent identifié, robots.txt pour les flux, collecte incrémentale |
| M03 Language Engine | `archaeologist/analyze.py` | Détection de langue (reproductible), texte original conservé |
| M04 Signal Extractor | `archaeologist/analyze.py`, `text.py` | Motifs de besoins en 6 langues (fr, en, es, pt, de, it), secteur, intensité, indice d'argent |
| M04+ Compréhension IA | `archaeologist/llm.py` | GitHub Models gratuit : reformule chaque besoin (anglais normalisé → rapprochement entre langues), écarte le bruit. Si indisponible, les règles prennent le relais |
| M05 Solution Mapper | `archaeologist/analyze.py` | Show HN, GitHub (open source + licence), Product Hunt |
| M06 Graph Engine | table `relations` | `similar_to` (besoin ↔ besoin), `addressed_by` (besoin ↔ solution), avec score et termes communs |
| M07 Pattern Discovery | `archaeologist/discover.py` | Regroupement TF-IDF, 5 motifs : besoin sans solution, solution open source à adapter, décalage géographique/linguistique, connexion intersectorielle, besoin mal servi |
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
| Exécution planifiée | GitHub Actions | `.github/workflows/engine.yml`, toutes les 6 h (UTC xx:17) + déclenchement manuel |
| Base de données | SQLite | Compressée sur la branche `data` (un seul commit écrasé à chaque passage : le dépôt ne grossit pas) |
| Tableau de bord | GitHub Pages | Site statique `site/` + fichiers JSON générés à chaque passage |
| Compréhension IA | GitHub Models | Quota gratuit (~150 requêtes/jour) ; 35 requêtes × 15 messages par passage |

Le dépôt est **public** (nécessaire pour les minutes Actions et Pages gratuites) : le code est visible par tous. Aucun secret n'y est stocké, seul le jeton automatique `GITHUB_TOKEN` est utilisé.

Garde-fous : rétention 180 jours (sauf documents servant de preuve), extraits courts (700 caractères), contenus collectés traités comme des données non fiables (jamais exécutés, affichés via `textContent`), petit commit de maintien d'activité tous les 45 jours pour que GitHub ne suspende pas la tâche planifiée.

## Tableau de bord

Écrans : Tableau de bord, Découvertes, Opportunités cachées, Besoins émergents, Radar techno, Moteur (sources + journal des tâches), Méthode.
Langues : français, anglais, espagnol, arabe (sens de lecture droite-à-gauche). Clair/sombre automatique, adapté au téléphone.

Chaque fiche d'opportunité affiche : score détaillé, confiance, explication de la connexion, preuves cliquables, solutions et concurrents, risques, et un test commercial minimal pour vérifier la volonté de payer.

## Utilisation locale (facultative)

```bash
pip install -r requirements.txt
python -m unittest discover -s tests          # tests hors ligne
python -m archaeologist.run --force           # collecte + analyse + publication dans site/data
python -m http.server -d site 8000            # tableau de bord sur http://localhost:8000
```

Options : `--no-collect` (réanalyser sans télécharger), `--db`, `--out`, `--sources`.
Variables : `GITHUB_TOKEN` (API GitHub + GitHub Models), `IA_DISABLED=1` (règles seules), `IA_MODEL`, `IA_REQUESTS_PER_RUN`.

## Limites connues (V1)

- Sources surtout anglophones et orientées technologie ; la détection multilingue est prête, d'autres sources doivent être ajoutées pour couvrir d'autres pays.
- Rapprochement lexical (TF-IDF) ; l'IA normalise les besoins pour compenser. Un modèle d'embeddings multilingue (multilingual-e5-small) est l'étape suivante.
- Les quotas gratuits peuvent changer : le moteur continue en mode dégradé (règles) si GitHub Models ne répond plus.
  **État au 02/12/2026 : GitHub Models ne répond plus (réponse « OK » vide, en local comme dans Actions) → le moteur tourne en mode règles.**
  Le journal du passage (étape `understand`) indique si le service revient.
- Seuls des entretiens ou des ventes test prouvent qu'un client paiera.

## Feuille de route

1. ✅ Fondations : dépôt, base, tableau de bord, déploiement automatique
2. ✅ Données : collecteur, langue, signaux, déduplication
3. ✅ Innovation centrale (V1) : graphe, motifs, notation, preuves
4. ⏳ Autonomie avancée : retours utilisateurs, mesure des faux rapprochements, embeddings
5. ⏳ Commercialisation : comptes, alertes, rapports détaillés (freemium)
