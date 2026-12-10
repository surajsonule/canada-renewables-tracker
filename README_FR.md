# Suivi du marché canadien des énergies renouvelables

**Résultats des approvisionnements de l'Ontario et prix de l'électricité en Alberta, des
données publiques à l'analyse.**
Une chaîne de traitement Python reproductible qui transforme les PDF de résultats de la
SIERE (IESO) et les prix horaires de l'AESO en jeux de données propres, en classeur Excel,
en graphiques, en modèle Power BI et en ce document de synthèse.

**Tableau de bord interactif (en anglais) : [surajsonule.github.io/canada-renewables-tracker](https://surajsonule.github.io/canada-renewables-tracker/)** : principaux constats et graphiques à filtrer par approvisionnement, technologie et année. Il s'ouvre dans tout navigateur, sans rien installer.

*English version: [README.md](README.md)*

Données à jour en décembre 2026 : résultats de la SIERE publiés d'avril à juillet 2026;
prix horaires de l'AESO de janvier 2023 à novembre 2026.

> Les graphiques sont en anglais. Les nombres suivent ici la notation française
> (1 955,1 MW; 88,84 $/MWh).

---

## Principaux constats

1. **La fenêtre 1 de la demande de propositions LT2 en Ontario a retenu 1 955 MW** : 915 MW de solaire
   (47 %), 640 MW de stockage par batteries et 400 MW d'éolien. Un promoteur retenu du volet
   énergie n'a pas signé son contrat. Le volet énergie a donc obtenu **2,37 TWh sous contrat
   pour une cible de 3,0 TWh**. La SIERE ajoutera l'écart à la fenêtre 2.
2. **Les contrats d'énergie LT2 coûtent en moyenne 88,84 $/MWh** (13 projets, moyenne
   pondérée par la production prévue). Ils vont de 71,74 $ à 99,90 $/MWh. Le solaire est en
   moyenne à 86,71 $/MWh, et le seul projet éolien sous contrat à 94,95 $/MWh.
3. **Le prix de la capacité de stockage par batteries a baissé à chaque approvisionnement** :
   881,09 $ (E-LT1, 2023), puis 672,32 $ (LT1), puis **563,48 $/MW-jour ouvrable (LT2c-1,
   2026)**. C'est 36 % de moins que E-LT1, comme l'indique aussi la SIERE.
4. **Le prix moyen du pool en Alberta est passé de 133,63 $/MWh (2023) à 33,84 $/MWh (2026,
   janvier à novembre)**, alors que la demande moyenne a augmenté chaque année (de 9 851 MW
   à 10 490 MW).
5. **En Alberta, les heures d'excédent ont remplacé les heures de pénurie.** Les heures à un
   prix de 0 $ sont passées de 47 (0,5 % de l'année) à 927 (11,6 %), et les heures à plus
   de 500 $ sont passées de 606 à 85.
6. **La soirée reste payante.** En 2026, les heures commençant entre 17 h et 20 h ont valu en
   moyenne **2,0 fois** le prix moyen (1,7 fois en 2023). Cet écart est la valeur qu'une
   batterie ou une charge flexible peut capter.

---

## 1. Ontario : approvisionnements à long terme de la SIERE

La SIERE (Société indépendante d'exploitation du réseau d'électricité, ou IESO) achète de
nouvelles sources d'approvisionnement par des demandes de propositions (DP, ou *RFP* en
anglais) concurrentielles et offre des contrats à long terme :
- **Volet énergie** (LT2e) : les prix des contrats sont en **$/MWh**.
- **Volet capacité** (LT2c, LT1, E-LT1) : les ressources disponibles aux heures de pointe
  sont payées en **$/MW-jour ouvrable**.

Ces deux unités ne doivent jamais être comparées ni moyennées ensemble. Ce projet les garde
séparées partout.

### Fenêtre 1 de LT2 : les projets retenus

![Capacité contractuelle LT2 fenêtre 1 par technologie](outputs/charts/png/01_lt2_mw_by_technology.png)

| Volet | Projets | Capacité contractuelle | Production prévue | Prix moyen pondéré |
|---|---:|---:|---:|---:|
| LT2e-1 Énergie, tous les projets retenus (avril 2026) | 14 | 1 315,1 MW | 3,02 TWh/an | 87,80 $/MWh (synthèse de la SIERE) |
| LT2e-1 Énergie, tableau final des prix (mai 2026) | 13 | 1 115,1 MW | 2,37 TWh/an | **88,84 $/MWh** |
| LT2c-1 Capacité (juillet 2026) | 3 (tous du stockage par batteries) | 640,0 MW | s.o. | **563,48 $/MW-jour ouvrable** |

**Pourquoi deux lignes pour l'énergie?**
- Les résultats d'avril 2026 de la SIERE comptaient 14 projets. Le tableau de mai 2026 avec
  les prix en compte 13 : le **projet éolien Gichigami** (200 MW) n'y figure pas.
- En juillet 2026, la SIERE a indiqué qu'un promoteur retenu « did not execute their awarded
  Contract » (n'a pas signé le contrat attribué). La cible d'énergie a donc été manquée
  d'environ 628 GWh.
- La SIERE ne nomme pas le projet. Gichigami est le seul projet absent, et les chiffres
  concordent (cible de 3,0 TWh − 2,37 TWh sous contrat = 0,63 TWh). Il s'agit donc très
  probablement de Gichigami.

Les 17 projets LT2 retenus ont tous une participation autochtone d'au moins 50 %. Dix des 14
projets d'énergie sont situés dans le Nord de l'Ontario (zones Nord-Ouest et Nord-Est de la
SIERE).

### Prix des contrats LT2e-1

![Prix contractuel par projet LT2e-1](outputs/charts/png/02_lt2e1_project_prices.png)

- La SIERE pondère la moyenne du volet énergie par la production annuelle prévue (MWh). Nous
  reproduisons exactement ses moyennes publiées (88,84 $ au total, 86,71 $ pour le solaire,
  94,95 $ pour l'éolien).
- Selon la SIERE, le prix moyen pondéré de la fenêtre 1 (87,80 $/MWh, chiffre d'avril) est
  **inférieur de 21 % à celui du *Large Renewable Procurement* (LRP) de 2016** et **de 73 %
  à celui du programme de tarifs de rachat garantis (TRG)** pour l'éolien et le solaire.

### Le stockage par batteries dans trois approvisionnements

![Prix de la capacité de stockage par batteries](outputs/charts/png/03_storage_capacity_prices.png)

- Les prix de capacité du stockage par batteries, pondérés par les MW contractuels, ont
  baissé de E-LT1 (2023) à LT1, puis à LT2c-1 (2026).
- Nos chiffres reproduisent l'affirmation de la SIERE : le prix des batteries de LT2c-1 est
  inférieur de 36 % à celui de E-LT1 et de 16 % à celui de LT1.
- Chaque demande de propositions a ses propres modalités contractuelles et règles. Il s'agit donc
  d'une tendance des offres retenues, et non d'un indice de coûts comparable.

---

## 2. Alberta : prix du pool de l'AESO, 2023-2026

L'Alberta a un marché de l'énergie seulement (*energy-only*) : les producteurs reçoivent le
**prix horaire du pool**. Ce prix est plafonné à 1 000 $/MWh, avec un plancher de 0 $/MWh.

![Prix moyen mensuel du pool en Alberta](outputs/charts/png/04_aeso_monthly_price.png)

| Année | Prix moyen du pool | Variation sur la même période un an plus tôt | Heures à 0 $ | Heures à plus de 500 $ | Demande moyenne |
|---|---:|---:|---:|---:|---:|
| 2023 | 133,63 $/MWh | s.o. | 47 | 606 | 9 851 MW |
| 2024 | 62,78 $/MWh | −53,0 % | 376 | 195 | 10 112 MW |
| 2025 | 43,68 $/MWh | −30,4 % | 713 | 138 | 10 316 MW |
| 2026 (janv.-nov.) | 33,84 $/MWh | −23,3 % (par rapport à janv.-nov. 2025 : 44,11 $) | 927 | 85 | 10 490 MW |

Nos moyennes de 2023 et de 2024 correspondent au cent près aux moyennes annuelles publiées
par l'AESO.

![Heures à 0 $ et à plus de 500 $ par année](outputs/charts/png/05_aeso_price_extremes.png)

![Prix moyen du pool selon l'heure de la journée](outputs/charts/png/06_aeso_hour_of_day.png)

- Chaque année, les prix atteignent un sommet pendant les heures commençant entre 17 h et
  19 h, et sont au plus bas à 3 h.
- Le profil quotidien a gardé sa pointe du soir pendant que le niveau général baissait. En
  termes relatifs, les heures du soir ont même pris de la valeur : 2,0 fois la moyenne en
  2026, contre 1,7 fois en 2023.

**Ce que cela signifie (analyse, et non prévision) :**
- Des prix en baisse malgré une demande en hausse suggèrent que l'offre croît plus vite que
  la charge. Ce projet ne mesure pas l'offre; la cause n'est donc pas vérifiée ici.
- Pour l'éolien et le solaire marchands (sans contrat), plus d'heures à 0 $ signifie plus
  d'heures de production qui ne rapportent rien.
- Pour le stockage et la demande flexible, la prime persistante du soir est une occasion.

---

## 3. Contexte du marché

| Sujet | Situation | Source |
|---|---|---|
| **Programme LT2 de la SIERE** | Plusieurs fenêtres visant au total 14 TWh d'énergie et 1 600 MW de capacité, avec des contrats de 20 ans. Selon la SIERE, la demande de l'Ontario pourrait augmenter jusqu'à 90 % d'ici 2050. | Synthèse de la fenêtre 1 de LT2, SIERE, avril 2026 |
| **Fenêtre 2 de LT2** | Demande de propositions et contrats définitifs prévus au **1er trimestre 2027**, propositions au 2e ou 3e trimestre 2027, attribution des contrats au 1er trimestre 2028, mise en service en 2032. La SIERE qualifie ce calendrier d'« approximate and subject to change » (approximatif et susceptible de changer). Première fenêtre ouverte aux installations rééquipées (*repowering*). Cible préliminaire d'énergie de 1 à 3 TWh, augmentée pour couvrir l'écart de la fenêtre 1. | SIERE, LT2 Window 2 Community Engagement, 8 juillet 2026 |
| **Restructuration du marché albertain (REM)** | Restructured Energy Market de l'AESO : « Mid-2027: Implementation […] begins » (mise en œuvre à partir du milieu de 2027). Ajoute des **prix marginaux localisés** (*locational marginal pricing*, LMP : le prix varie selon l'emplacement) et un marché du jour précédent (*day-ahead*) amélioré pour les réserves d'exploitation. Date de mise en service complète : **à vérifier**. | AESO, aperçu du REM et conception finale (août 2025) |
| **Heure de l'Alberta** | Depuis le 1er novembre 2026, l'Alberta reste à UTC−6 toute l'année (plus de recul de l'heure à l'automne). La chaîne de traitement en tient compte. | Gouvernement de l'Alberta; base IANA tzdata 2026f |
| **CII dans les technologies propres (fédéral)** | Crédit d'impôt à l'investissement remboursable pouvant atteindre **30 %** pour les biens admissibles (dont le solaire, l'éolien et le stockage d'énergie fixe) prêts à être mis en service d'ici la fin de 2033. Taux réduit de 10 points si les exigences relatives à la main-d'œuvre ne sont pas respectées. | Agence du revenu du Canada |
| **CII dans l'électricité propre (fédéral)** | Crédit remboursable pouvant atteindre **15 %** du coût en capital des biens d'électricité propre admissibles. Offert depuis que le **projet de loi C-15 a reçu la sanction royale le 26 mars 2026**. | Agence du revenu du Canada |

Les références complètes (adresses et dates de consultation) sont dans
[data/SOURCES.md](data/SOURCES.md) (en anglais).

---

## 4. Données et méthode

### Sources
- **Résultats de la SIERE** (6 PDF) : LT2e-1 d'avril et de mai 2026, LT2c-1 de juillet 2026,
  la synthèse de la fenêtre 1 de LT2, le tableau des résultats de LT1 et les résultats de
  E-LT1 (2023).
- **AESO**, rapport *Historical Pool Price* du système d'échange d'énergie (*Energy Trading System*, ETS) : 34 319 prix horaires
  et la charge interne de l'Alberta (demande), de janvier 2023 à novembre 2026.

Les fichiers bruts sont conservés dans Git (`data/raw/`) et ne sont jamais modifiés. Chaque
fichier est répertorié dans [data/SOURCES.md](data/SOURCES.md).

### Chaîne de traitement

```
00_download_data.py   télécharge les fichiers bruts (ignore ceux déjà présents)
01_extract_ieso.py    extrait les tableaux des PDF de la SIERE
02_clean_ieso.py      nettoie, normalise et combine les projets de la SIERE
03_clean_aeso.py      construit une série horaire complète, puis les tableaux mensuels et annuels
04_build_excel.py     classeur Excel avec formules actives
05_build_charts.py    graphiques PNG et HTML interactifs
06_prepare_powerbi.py schéma en étoile Power BI, thème et valeurs attendues
07_build_powerbi_report.py  rapport Power BI sous forme de projet (PBIP) : modèle, mesures DAX, 3 pages
08_build_duckdb.py    base de données DuckDB et requêtes d'analyse SQL
09_build_dashboard.py tableau de bord Web (docs/index.html), publié avec GitHub Pages
```

### Points délicats
- **Tableaux PDF sans lignes verticales.** Les PDF de la SIERE ne tracent que des lignes
  horizontales, et la détection standard de tableaux ne trouve donc rien. Le script déduit
  les bords des colonnes à partir des segments de ces lignes et reconstruit chaque tableau
  (`01_extract_ieso.py`).
- **Deux unités de prix et deux méthodes de pondération.**
  - Les moyennes du volet énergie sont pondérées par les MWh prévus.
  - Les moyennes du volet capacité sont pondérées par les MW contractuels. Pour E-LT1, on
    utilise la plus élevée des capacités d'été et d'hiver : seule la capacité d'hiver
    reproduit la moyenne de 1 093,22 $ des centrales au gaz publiée par la SIERE.
  - Le classeur Excel et la mesure Power BI refusent de faire une moyenne entre unités.
- **L'heure en Alberta.** L'AESO identifie les heures par leur « heure de fin » (hour
  ending) en heure locale :
  - Au printemps, l'heure HE02 n'existe pas.
  - À l'automne, l'heure répétée est notée « 02* ».
  - Depuis novembre 2026, il n'y a plus de changement d'heure à l'automne.
  - La chaîne de traitement convertit chaque étiquette en horodatage exact et garde l'UTC
    comme clé unique. Des tests vérifient chaque jour de changement d'heure.
- **Ne jamais inventer de données.** Les heures manquantes restent vides et ne sont jamais
  remplies. Les faits incertains sont marqués « à vérifier ». Un chiffre dérivé (par
  exemple, un prix recalculé) est présenté comme une estimation et n'est pas enregistré dans
  les données.

### Validation : chiffres publiés reproduits exactement

| Vérification | Notre résultat | Chiffre publié |
|---|---|---|
| Totaux LT2e-1, avril (14 projets) | 1 315,10 MW; 3 020 156,91 MWh | Identique (synthèse de la SIERE) |
| Prix moyen pondéré LT2e-1, mai (13 projets) | 88,84 $/MWh (solaire 86,71 $, éolien 94,95 $) | Identique (tableau de la SIERE) |
| Prix moyen pondéré LT2c-1 | 563,48 $/MW-jour ouvrable | Identique |
| Prix moyen pondéré du stockage LT1 | 672,32 $/MW-jour ouvrable | Identique |
| Prix moyens pondérés E-LT1, stockage et gaz | 881,09 $ et 1 093,22 $/MW-jour ouvrable | Identique |
| Prix du stockage LT2c-1 par rapport à E-LT1 et à LT1 | Inférieur de 36 % et de 16 % | SIERE : inférieur de 36 % et de 16 % |
| Prix moyen annuel du pool AESO, 2023 et 2024 | 133,63 $ et 62,78 $/MWh | Identique (AESO, 2024 Annual Market Statistics) |

Ces vérifications sont automatisées : **172 tests `pytest`** couvrent l'extraction, le
nettoyage, le traitement de l'heure, les formules Excel, les graphiques, les tables Power BI
et le rapport Power BI.

### Rapport Power BI

Le rapport est écrit sous forme de code par `07_build_powerbi_report.py`, en tant que projet
Power BI (PBIP) : le modèle de données en TMDL et les pages en PBIR, deux formats texte. Il a
été ouvert dans Power BI Desktop (novembre 2026) et chaque mesure a été comparée à
[EXPECTED_VALUES.md](powerbi/EXPECTED_VALUES.md) : toutes les valeurs concordent.

| Approvisionnements en Ontario (LT2e-1 sélectionné) | Prix du stockage par batteries | Prix du pool en Alberta (2026 sélectionnée) |
|---|---|---|
| ![Page des approvisionnements en Ontario](powerbi/screenshots/page1.png) | ![Page du stockage par batteries](powerbi/screenshots/page2.png) | ![Page du prix du pool en Alberta](powerbi/screenshots/page3.png) |

Pour l'ouvrir : [powerbi/Canada_Renewables_Tracker.pbip](powerbi/Canada_Renewables_Tracker.pbip)
→ **Accueil → Actualiser** (*Home → Refresh*; les données sont chargées depuis ce dépôt
GitHub). Détails dans [POWER_BI_GUIDE.md](powerbi/POWER_BI_GUIDE.md) (en anglais).

### Analyse SQL (DuckDB)

`08_build_duckdb.py` charge aussi les tables traitées dans une base de données DuckDB (`data/tracker.duckdb`, une base SQL contenue dans un seul fichier, reconstruite à chaque exécution). Cinq questions sur le marché reçoivent une réponse en SQL. Chaque requête est dans [sql/](sql/) et son résultat dans [sql/results/](sql/results/); des tests comparent chaque résultat aux chiffres validés ci-dessus.

**1. Quel est le prix contractuel moyen pondéré de chaque approvisionnement, par technologie?** Dans chaque approvisionnement, le solaire coûte moins cher que l'éolien (LT2e-1) et le stockage par batteries moins cher que le gaz (E-LT1 et LT1).

<details><summary>Requête (<code>sql/q1_weighted_price_by_technology.sql</code>)</summary>

```sql
-- Question: what is the weighted average contract price in each procurement, by technology?
-- IESO weights energy prices ($/MWh) by expected annual production (MWh) and capacity
-- prices ($/MW-business day) by contract capacity (MW). The two units are never mixed.
-- Projects without a price (Gichigami Wind, absent from the LT2e-1 price table) are left out.
SELECT
    procurement,
    technology,
    price_unit,
    COUNT(*) AS projects,
    CASE WHEN price_unit = '$/MWh' THEN 'expected MWh' ELSE 'contract MW' END AS weighted_by,
    ROUND(SUM(price * price_weight) / SUM(price_weight), 2) AS weighted_avg_price
FROM (
    SELECT
        *,
        CASE
            WHEN price_unit = '$/MWh' THEN expected_annual_production_mwh
            ELSE contract_capacity_mw
        END AS price_weight
    FROM ieso_projects
    WHERE price IS NOT NULL
)
GROUP BY procurement, round_order, technology, price_unit
ORDER BY round_order, technology;
```

</details>

| Approvisionnement | Technologie | Unité de prix | Projets | Pondéré par | Prix moyen pondéré |
|---|---|---|---|---|---|
| E-LT1 | Stockage par batteries | $/MW-jour ouvrable | 15 | MW contractuels | 881,09 |
| E-LT1 | Gaz | $/MW-jour ouvrable | 2 | MW contractuels | 1 093,22 |
| LT1 | Stockage par batteries | $/MW-jour ouvrable | 10 | MW contractuels | 672,32 |
| LT1 | Gaz | $/MW-jour ouvrable | 2 | MW contractuels | 1 679,52 |
| LT1 | Autre | $/MW-jour ouvrable | 1 | MW contractuels | 2 380,0 |
| LT2e-1 | Solaire | $/MWh | 12 | MWh prévus | 86,71 |
| LT2e-1 | Éolien | $/MWh | 1 | MWh prévus | 94,95 |
| LT2c-1 | Stockage par batteries | $/MW-jour ouvrable | 3 | MW contractuels | 563,48 |

**2. Comment le prix de la capacité de stockage par batteries a-t-il évolué d'un approvisionnement à l'autre?** Chaque approvisionnement a été moins cher que le précédent : −23,7 % de E-LT1 à LT1, puis −16,2 % jusqu'à LT2c-1, soit −36,0 % au total.

<details><summary>Requête (<code>sql/q2_storage_price_trend.sql</code>)</summary>

```sql
-- Question: how has the price of battery storage capacity changed from one procurement to the next?
-- Prices are in $/MW-business day, weighted by contract capacity (MW), as IESO does.
WITH by_round AS (
    SELECT
        procurement,
        round_order,
        COUNT(*) AS projects,
        SUM(contract_capacity_mw) AS contract_mw,
        SUM(price * contract_capacity_mw) / SUM(contract_capacity_mw) AS avg_price
    FROM ieso_projects
    WHERE technology = 'Battery Storage' AND price IS NOT NULL
    GROUP BY procurement, round_order
)
SELECT
    procurement,
    projects,
    ROUND(contract_mw, 1) AS contract_mw,
    ROUND(avg_price, 2) AS weighted_avg_price,
    ROUND(100 * (avg_price / LAG(avg_price) OVER (ORDER BY round_order) - 1), 1)
        AS change_vs_previous_round_pct,
    ROUND(100 * (avg_price / FIRST_VALUE(avg_price) OVER (ORDER BY round_order) - 1), 1)
        AS change_vs_e_lt1_pct
FROM by_round
ORDER BY round_order;
```

</details>

| Approvisionnement | Projets | MW contractuels | Prix moyen pondéré ($/MW-jour ouvrable) | Variation par rapport au précédent (%) | Variation par rapport à E-LT1 (%) |
|---|---|---|---|---|---|
| E-LT1 | 15 | 881,7 | 881,09 | s.o. | 0,0 |
| LT1 | 10 | 1 784,2 | 672,32 | −23,7 | −23,7 |
| LT2c-1 | 3 | 640,0 | 563,48 | −16,2 | −36,0 |

**3. Combien d'heures par année le prix du pool en Alberta est-il à 0 $, ou au-dessus de 500 $/MWh?** Les heures à 0 $ sont passées de 0,5 % à 11,6 % de l'année, et les heures à plus de 500 $ de 6,9 % à 1,1 %.

<details><summary>Requête (<code>sql/q3_extreme_price_hours.sql</code>)</summary>

```sql
-- Question: how many hours a year does Alberta's pool price sit at $0, or rise above $500/MWh?
-- The price floor is $0/MWh, so "at $0" means a price of $0 or less. 2026 covers January to November.
SELECT
    YEAR(date) AS year,
    STRFTIME(MIN(date), '%b') || '–' || STRFTIME(MAX(date), '%b') AS months,
    COUNT(*) AS hours,
    COUNT(*) FILTER (WHERE pool_price_cad_mwh <= 0) AS hours_at_0,
    ROUND(100 * COUNT(*) FILTER (WHERE pool_price_cad_mwh <= 0) / COUNT(*), 1) AS share_at_0_pct,
    COUNT(*) FILTER (WHERE pool_price_cad_mwh > 500) AS hours_above_500,
    ROUND(100 * COUNT(*) FILTER (WHERE pool_price_cad_mwh > 500) / COUNT(*), 1)
        AS share_above_500_pct
FROM aeso_hourly
GROUP BY YEAR(date)
ORDER BY year;
```

</details>

| Année | Mois | Heures | Heures à 0 $ | Part à 0 $ (%) | Heures à plus de 500 $ | Part à plus de 500 $ (%) |
|---|---|---|---|---|---|---|
| 2023 | janv.–déc. | 8 760 | 47 | 0,5 | 606 | 6,9 |
| 2024 | janv.–déc. | 8 784 | 376 | 4,3 | 195 | 2,2 |
| 2025 | janv.–déc. | 8 760 | 713 | 8,1 | 138 | 1,6 |
| 2026 | janv.–nov. | 8 015 | 927 | 11,6 | 85 | 1,1 |

**4. Combien les heures du soir valent-elles de plus que l'heure moyenne, et l'écart change-t-il?** Les heures du soir (commençant entre 17 h et 20 h) ont valu de 1,7 à 2,1 fois l'heure moyenne. L'heure la plus chère est passée de 17 h à 19 h, et 3 h a toujours été la moins chère.

<details><summary>Requête (<code>sql/q4_evening_premium.sql</code>)</summary>

```sql
-- Question: how much more are evening hours worth than the average hour, and is the gap changing?
-- Evening = hours beginning 17:00 to 20:00, Alberta time. The hour is read from the local
-- timestamp (for example "2023-01-01 17:00:00-07:00" -> 17).
WITH hourly AS (
    SELECT
        YEAR(date) AS year,
        CAST(SUBSTR(datetime, 12, 2) AS INTEGER) AS hour_beginning,
        pool_price_cad_mwh AS price
    FROM aeso_hourly
),
by_hour AS (
    SELECT year, hour_beginning, AVG(price) AS avg_price
    FROM hourly
    GROUP BY year, hour_beginning
)
SELECT
    h.year,
    ROUND(AVG(h.price), 2) AS avg_price,
    ROUND(AVG(h.price) FILTER (WHERE h.hour_beginning BETWEEN 17 AND 20), 2) AS evening_avg_price,
    ROUND(AVG(h.price) FILTER (WHERE h.hour_beginning BETWEEN 17 AND 20) / AVG(h.price), 1)
        AS evening_to_average_ratio,
    (SELECT ARG_MAX(b.hour_beginning, b.avg_price) FROM by_hour b WHERE b.year = h.year)
        AS most_expensive_hour,
    (SELECT ARG_MIN(b.hour_beginning, b.avg_price) FROM by_hour b WHERE b.year = h.year)
        AS cheapest_hour
FROM hourly h
GROUP BY h.year
ORDER BY h.year;
```

</details>

| Année | Prix moyen ($/MWh) | Prix moyen du soir ($/MWh) | Soir ÷ moyenne | Heure la plus chère (début) | Heure la moins chère (début) |
|---|---|---|---|---|---|
| 2023 | 133,63 | 228,89 | 1,7 | 17 | 3 |
| 2024 | 62,78 | 112,37 | 1,8 | 18 | 3 |
| 2025 | 43,68 | 92,32 | 2,1 | 19 | 3 |
| 2026 | 33,84 | 68,71 | 2,0 | 19 | 3 |

**5. Le prix du pool en Alberta a-t-il baissé pendant que la demande augmentait?** Oui. Le prix moyen a baissé chaque année (−53,0 %, −30,4 %, −23,3 %), alors que la demande moyenne a augmenté de 2,0 % à 2,8 % par année.

<details><summary>Requête (<code>sql/q5_price_vs_demand.sql</code>)</summary>

```sql
-- Question: did Alberta's pool price fall while demand grew?
-- Each year is compared with the same months of the year before, so 2026 (January to
-- November) is compared with January to November 2025, not with the whole of 2025.
WITH hourly AS (
    SELECT
        YEAR(date) AS year,
        MONTH(date) AS month,
        pool_price_cad_mwh AS price,
        ail_demand_mw AS demand
    FROM aeso_hourly
),
yearly AS (
    SELECT year, MAX(month) AS last_month, AVG(price) AS avg_price, AVG(demand) AS avg_demand
    FROM hourly
    GROUP BY year
),
year_before AS (
    -- the previous year, cut to the months the current year covers
    SELECT y.year, AVG(h.price) AS avg_price, AVG(h.demand) AS avg_demand
    FROM yearly y
    JOIN hourly h ON h.year = y.year - 1 AND h.month <= y.last_month
    GROUP BY y.year
)
SELECT
    y.year,
    ROUND(y.avg_price, 2) AS avg_price,
    ROUND(b.avg_price, 2) AS same_months_year_before_price,
    ROUND(100 * (y.avg_price / b.avg_price - 1), 1) AS price_change_pct,
    CAST(ROUND(y.avg_demand) AS INTEGER) AS avg_demand_mw,
    ROUND(100 * (y.avg_demand / b.avg_demand - 1), 1) AS demand_change_pct
FROM yearly y
LEFT JOIN year_before b USING (year)
ORDER BY y.year;
```

</details>

| Année | Prix moyen ($/MWh) | Mêmes mois, année précédente ($/MWh) | Variation du prix (%) | Demande moyenne (MW) | Variation de la demande (%) |
|---|---|---|---|---|---|
| 2023 | 133,63 | s.o. | s.o. | 9 851 | s.o. |
| 2024 | 62,78 | 133,63 | −53,0 | 10 112 | 2,7 |
| 2025 | 43,68 | 62,78 | −30,4 | 10 316 | 2,0 |
| 2026 | 33,84 | 44,11 | −23,3 | 10 490 | 2,8 |

---

## 5. Limites

- **Éolien Gichigami :** « très probablement » le projet qui n'a pas signé. C'est notre
  déduction; la SIERE ne le nomme pas.
- **Technologie de stockage :** les tableaux de stockage de la SIERE ne précisent pas la
  technologie. Tous les projets de stockage sont classés comme stockage par batteries; pour
  trois projets E-LT1 dont le nom ne l'indique pas, il s'agit d'une hypothèse (à vérifier).
- **2026 est une année partielle** (janvier à novembre). Les comparaisons d'une année sur
  l'autre pour 2026 utilisent les mêmes mois de 2025.
- **Contrats différents :** les prix de différentes demandes de propositions reflètent des modalités
  contractuelles différentes. Il faut donc les comparer avec prudence.
- **Aucune prévision :** ce projet décrit des résultats publiés et des prix passés. Il ne
  prévoit pas les prix et ne modélise pas les revenus des projets.

---

## 6. Feuille de route

Le suivi couvre deux marchés à partir de fichiers publiés, mis à jour manuellement. Les
prochaines étapes rendent les données plus fraîches, expliquent les tendances de prix au
lieu de seulement les décrire et élargissent la couverture à d'autres provinces.

**Des données plus fraîches**
- **Mise à jour mensuelle automatique :** un flux de travail GitHub Actions planifié
  télécharge les derniers prix de l'AESO, reconstruit tous les livrables et exécute les
  tests. Le suivi reste à jour, et une vérification qui échoue empêche la publication
  d'une mise à jour erronée.
- **Données de l'AESO en direct par son API :** lire les prix dans l'API publique de
  l'AESO plutôt que dans le rapport historique supprime l'étape de téléchargement et
  permet des mises à jour plus fréquentes que mensuelles.
- **Application à mise à jour sur demande :** une petite application obtient les derniers
  prix de l'AESO lorsque l'utilisateur le demande et met les graphiques à jour, sans
  exécuter la chaîne de traitement localement.

**Une analyse plus poussée**
- **Données sur l'offre :** la production de l'AESO par type de combustible et sa liste
  des projets de raccordement montrent la puissance éolienne, solaire et de stockage déjà
  mise en service et celle qui attend encore son raccordement. Elles vérifient dans quelle
  mesure la nouvelle offre explique la baisse des prix du pool en Alberta.

**Une couverture élargie**
- **Approvisionnements d'Hydro-Québec et de BC Hydro :** ajouter leurs appels d'offres
  permet les mêmes comparaisons de prix et de technologies entre l'Ontario, le Québec et
  la Colombie-Britannique.
- **Carte de l'emplacement des projets retenus :** situer chaque projet par municipalité
  et par zone montre où la nouvelle capacité se construit et comment elle se répartit
  entre les zones électriques de l'Ontario.

---

## 7. Livrables

| Livrable | Emplacement | Ouvrir avec |
|---|---|---|
| Données propres | [data/processed/](data/processed/) (`ieso_lt2_projects.csv`, `ieso_lt1_elt1_projects.csv`, `aeso_pool_price_*.csv`) | Excel, tout outil CSV |
| Rapports sur la qualité des données | [DATA_QUALITY_IESO.md](data/processed/DATA_QUALITY_IESO.md), [DATA_QUALITY_AESO.md](data/processed/DATA_QUALITY_AESO.md) (en anglais) | Visionneuse Markdown |
| Classeur Excel | [outputs/excel/Canada_Renewables_Tracker.xlsx](outputs/excel/Canada_Renewables_Tracker.xlsx) : synthèse, tableaux des projets, tableau croisé par technologie, AESO mensuel, sources | Excel |
| Graphiques | [outputs/charts/png/](outputs/charts/png/) (statiques), [outputs/charts/html/](outputs/charts/html/) (interactifs) | Visionneuse d'images, navigateur |
| Power BI | [Canada_Renewables_Tracker.pbip](powerbi/Canada_Renewables_Tracker.pbip) : le rapport de 3 pages; [powerbi/tables/](powerbi/tables/) : tables en schéma en étoile; [POWER_BI_GUIDE.md](powerbi/POWER_BI_GUIDE.md) (mesures DAX); [EXPECTED_VALUES.md](powerbi/EXPECTED_VALUES.md); [captures d'écran](powerbi/screenshots/) | Power BI Desktop |
| SQL | [sql/](sql/) : 5 requêtes d'analyse; [sql/results/](sql/results/) : leurs résultats; `data/tracker.duckdb` (construite localement) | DuckDB, tout outil SQL |
| Tableau de bord Web | [docs/index.html](docs/index.html), publié à [l'adresse du tableau de bord](https://surajsonule.github.io/canada-renewables-tracker/) : principaux constats et graphiques filtrables, données intégrées à la page (en anglais) | Tout navigateur |

---

## 8. Exécution

Prérequis : Python 3.11 ou plus récent, et Git. Les commandes s'appliquent à Windows PowerShell.

```powershell
git clone https://github.com/surajsonule/canada-renewables-tracker.git
cd canada-renewables-tracker
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

python run_all.py      # reconstruit toutes les données traitées et les livrables à partir de data/raw/
pytest                 # exécute les 172 tests de qualité des données
python run_all.py --test   # les deux en une seule étape
```

Les données brutes sont déjà dans le dépôt; aucun téléchargement n'est nécessaire.
`python run_all.py --download` télécharge d'abord tout fichier brut manquant (les fichiers
déjà présents sont ignorés). Notez que `ieso.ca` peut être inaccessible depuis l'extérieur
du Canada.

Une reconstruction à partir des mêmes données produit des fichiers identiques octet pour
octet : `git status` n'affiche donc que les vrais changements.

---

## 9. Structure du projet

```
data/raw/            fichiers originaux, jamais modifiés (ieso/, aeso/)
data/processed/      CSV propres et rapports sur la qualité des données
data/SOURCES.md      chaque source : adresse, éditeur, date de consultation
scripts/             scripts numérotés de la chaîne de traitement (00 à 09)
notebooks/           carnets Jupyter d'exploration
tests/               tests pytest de qualité des données
outputs/excel/       classeur Excel
outputs/charts/      graphiques PNG et HTML
powerbi/             rapport Power BI (.pbip), tables, thème, guide et captures d'écran
sql/                 requêtes d'analyse SQL (DuckDB) et leurs résultats
docs/                tableau de bord Web (une page, publiée avec GitHub Pages)
run_all.py           reconstruit tout, dans l'ordre
```

Réalisé avec pandas, pdfplumber, openpyxl, matplotlib, plotly et pytest. Le style du code
est vérifié avec Ruff.

---

## 10. Licence et conditions d'utilisation des données

- **Code** (scripts, tests, carnets) : licence MIT, voir [LICENSE](LICENSE).
- **Données** : les fichiers de `data/raw/` et les données qui en sont tirées appartiennent à
  leurs éditeurs et ne sont **pas** visés par la licence MIT. Ils sont reproduits sans
  modification, à des fins non commerciales et éducatives, selon les conditions
  d'utilisation de la SIERE et de l'AESO. Mentions de droit d'auteur exigées :
  [DATA_NOTICE.md](DATA_NOTICE.md) (en anglais).
