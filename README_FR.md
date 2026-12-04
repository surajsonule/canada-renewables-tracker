# Suivi du marché canadien des énergies renouvelables

**Résultats des approvisionnements de l'Ontario et prix de l'électricité en Alberta, des
données publiques à l'analyse.**
Une chaîne de traitement Python reproductible qui transforme les PDF de résultats de la
SIERE (IESO) et les prix horaires de l'AESO en jeux de données propres, en classeur Excel,
en graphiques, en modèle Power BI et en ce document de synthèse.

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

Ces vérifications sont automatisées : **151 tests `pytest`** couvrent l'extraction, le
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

## 6. Livrables

| Livrable | Emplacement | Ouvrir avec |
|---|---|---|
| Données propres | [data/processed/](data/processed/) (`ieso_lt2_projects.csv`, `ieso_lt1_elt1_projects.csv`, `aeso_pool_price_*.csv`) | Excel, tout outil CSV |
| Rapports sur la qualité des données | [DATA_QUALITY_IESO.md](data/processed/DATA_QUALITY_IESO.md), [DATA_QUALITY_AESO.md](data/processed/DATA_QUALITY_AESO.md) (en anglais) | Visionneuse Markdown |
| Classeur Excel | [outputs/excel/Canada_Renewables_Tracker.xlsx](outputs/excel/Canada_Renewables_Tracker.xlsx) : synthèse, tableaux des projets, tableau croisé par technologie, AESO mensuel, sources | Excel |
| Graphiques | [outputs/charts/png/](outputs/charts/png/) (statiques), [outputs/charts/html/](outputs/charts/html/) (interactifs) | Visionneuse d'images, navigateur |
| Power BI | [Canada_Renewables_Tracker.pbip](powerbi/Canada_Renewables_Tracker.pbip) : le rapport de 3 pages; [powerbi/tables/](powerbi/tables/) : tables en schéma en étoile; [POWER_BI_GUIDE.md](powerbi/POWER_BI_GUIDE.md) (mesures DAX); [EXPECTED_VALUES.md](powerbi/EXPECTED_VALUES.md); [captures d'écran](powerbi/screenshots/) | Power BI Desktop |

---

## 7. Exécution

Prérequis : Python 3.11 ou plus récent, et Git. Les commandes s'appliquent à Windows PowerShell.

```powershell
git clone https://github.com/surajsonule/canada-renewables-tracker.git
cd canada-renewables-tracker
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

python run_all.py      # reconstruit toutes les données traitées et les livrables à partir de data/raw/
pytest                 # exécute les 151 tests de qualité des données
python run_all.py --test   # les deux en une seule étape
```

Les données brutes sont déjà dans le dépôt; aucun téléchargement n'est nécessaire.
`python run_all.py --download` télécharge d'abord tout fichier brut manquant (les fichiers
déjà présents sont ignorés). Notez que `ieso.ca` peut être inaccessible depuis l'extérieur
du Canada.

Une reconstruction à partir des mêmes données produit des fichiers identiques octet pour
octet : `git status` n'affiche donc que les vrais changements.

---

## 8. Structure du projet

```
data/raw/            fichiers originaux, jamais modifiés (ieso/, aeso/)
data/processed/      CSV propres et rapports sur la qualité des données
data/SOURCES.md      chaque source : adresse, éditeur, date de consultation
scripts/             scripts numérotés de la chaîne de traitement (00 à 07)
notebooks/           carnets Jupyter d'exploration
tests/               tests pytest de qualité des données
outputs/excel/       classeur Excel
outputs/charts/      graphiques PNG et HTML
powerbi/             rapport Power BI (.pbip), tables, thème, guide et captures d'écran
run_all.py           reconstruit tout, dans l'ordre
```

Réalisé avec pandas, pdfplumber, openpyxl, matplotlib, plotly et pytest. Le style du code
est vérifié avec Ruff.

---

## 9. Licence et conditions d'utilisation des données

- **Code** (scripts, tests, carnets) : licence MIT, voir [LICENSE](LICENSE).
- **Données** : les fichiers de `data/raw/` et les données qui en sont tirées appartiennent à
  leurs éditeurs et ne sont **pas** visés par la licence MIT. Ils sont reproduits sans
  modification, à des fins non commerciales et éducatives, selon les conditions
  d'utilisation de la SIERE et de l'AESO. Mentions de droit d'auteur exigées :
  [DATA_NOTICE.md](DATA_NOTICE.md) (en anglais).
