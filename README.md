# TP2 - Pipeline de données Open Data : Météo enrichie

## Auteur
Emilie Delrue

## Description du projet

Pipeline professionnel d'acquisition, enrichissement et analyse de données météorologiques françaises, avec géolocalisation automatique et scoring de qualité assisté par IA.

### Combinaison d'APIs choisie
**Combinaison C : Météo + Géolocalisation**
- **API principale** : OpenMeteo (prévisions météo 7 jours)
- **API enrichissement** : API Adresse (géocodage des villes)

### Cas d'usage
Dashboard météo enrichi avec coordonnées GPS précises, permettant :
- Cartographie des prévisions météo
- Analyse territoriale des conditions climatiques
- Corrélation géographique des phénomènes météo

## Architecture du pipeline
```
┌──────────────────────────────────────────────────┐
│              PIPELINE MÉTÉO                      │
├──────────────────────────────────────────────────┤
│                                                  │
│  Villes            Géocodage      Météo          │
│  françaises  →  (API Adresse) →  (OpenMeteo)     │
│       ↓              ↓               ↓           │
│  Enrichissement croisé                           │
│       ↓                                          │
│  Transformation & Nettoyage                      │
│       ↓                                          │
│  Analyse qualité + Scoring                       │
│       ↓                                          │
│  Rapport IA (Ollama/Mistral)                     │
│       ↓                                          │
│  Stockage Parquet                                │
│                                                  │
└──────────────────────────────────────────────────┘
```

## Structure du projet
```
tp2-pipeline/
├── pipeline/
│   ├── config.py              # Configuration centralisée
│   ├── models.py              # Modèles Pydantic
│   ├── fetchers/
│   │   ├── base.py           # Classe abstraite avec retry
│   │   ├── meteo.py          # Fetcher OpenMeteo
│   │   └── adresse.py        # Fetcher API Adresse
│   ├── enricher.py           # Enrichissement croisé
│   ├── transformer.py        # Transformations
│   ├── quality.py            # Scoring et rapport
│   ├── storage.py            # Stockage Parquet
│   └── main.py               # Orchestration
├── tests/
│   ├── test_fetchers.py      # Tests des APIs
│   └── test_transformer.py   # Tests transformations
├── data/
│   ├── raw/                  # JSON brut
│   ├── processed/            # Parquet nettoyé
│   └── reports/              # Rapports qualité
└── README.md
```

## Installation

### Prérequis
- Python 3.13+
- Ollama avec Mistral (pour les rapports IA)

### Installation avec uv
```bash
# Cloner ou accéder au projet
cd tp2-pipeline

# Installer les dépendances
uv sync

# Démarrer Ollama (dans un terminal séparé)
ollama serve
```

## 💻 Utilisation

### Lancer le pipeline complet
```bash
# Pipeline avec 5 villes (test rapide)
uv run python -m pipeline.main --max-cities 5

# Pipeline avec 25 villes (complet)
uv run python -m pipeline.main --max-cities 25
```

### Lancer les tests
```bash
# Tous les tests
uv run pytest tests/ -v

# Tests avec couverture
uv run pytest tests/ --cov=pipeline
```

### Charger les données générées
```python
from pipeline.storage import load_latest_parquet
import pandas as pd

# Charger le dernier fichier Parquet
df = load_latest_parquet("meteo_")

print(f"Prévisions : {len(df)}")
print(f"Villes : {df['city_name'].nunique()}")
print(df.head())
```

## Exemple de résultat
```
============================================================
PIPELINE TERMINÉ
============================================================
   Durée: 42s
   Prévisions: 35
   Villes: 5
   Qualité: A
   Fichier: data/processed/meteo_processed_*.parquet
   Rapport: data/reports/meteo_quality_*.md
```

### Données générées

- **JSON brut** : Données non traitées (10.7 KB pour 5 villes)
- **Parquet** : Données nettoyées et enrichies (10.6 KB)
- **Rapport Markdown** : Analyse qualité avec recommandations IA

### Colonnes du dataset final

| Colonne | Type | Description |
|---------|------|-------------|
| city_name | str | Nom de la ville |
| date | date | Date de la prévision |
| temperature_max | float | Température maximale (°C) |
| temperature_min | float | Température minimale (°C) |
| temperature_avg | float | Température moyenne (calculée) |
| precipitation | float | Précipitations (mm) |
| precipitation_category | str | Catégorie (sec, faible, modéré, fort) |
| windspeed | float | Vitesse du vent (km/h) |
| wind_category | str | Catégorie (calme, modéré, fort, violent) |
| weather_code | int | Code météo WMO |
| latitude | float | Latitude (enrichissement) |
| longitude | float | Longitude (enrichissement) |
| postal_code | str | Code postal (enrichissement) |
| geocoding_score | float | Score de confiance du géocodage |
| is_geocoded | bool | Géocodage valide (score >= 0.7) |

## Technologies utilisées

- **uv** : Gestionnaire de projets Python moderne
- **httpx** : Client HTTP avec retry automatique
- **Pydantic** : Validation de données avec types
- **tenacity** : Gestion des erreurs et retry
- **pandas** : Manipulation de données
- **pyarrow** : Format Parquet optimisé
- **tqdm** : Barres de progression
- **pytest** : Tests unitaires
- **LiteLLM + Ollama** : Génération de rapports IA

## Fonctionnalités clés

### 1. Acquisition robuste
- Retry automatique (3 tentatives)
- Rate limiting respecté
- Gestion des timeouts
- Statistiques détaillées

### 2. Enrichissement intelligent
- Géocodage automatique des villes
- Score de confiance pour chaque localisation
- Croisement météo × géolocalisation

### 3. Transformation avancée
- Suppression des doublons
- Gestion des valeurs manquantes
- Normalisation du texte
- Filtrage des outliers
- Colonnes dérivées (moyennes, catégories)

### 4. Qualité automatique
- Score de complétude
- Détection des doublons
- Validation du géocodage
- **Note globale : A, B, C, D, F**
- Rapport Markdown avec recommandations IA

### 5. Tests unitaires
- 7 tests pour les fetchers
- 6 tests pour le transformer
- 100% de couverture des fonctions critiques

## Métriques de qualité

Le pipeline génère automatiquement un rapport avec :

- **Complétude** : % de cellules non-nulles (seuil : ≥ 80%)
- **Doublons** : % de lignes dupliquées (seuil : ≤ 2%)
- **Géocodage** : % de localisations valides (seuil : ≥ 70%)
- **Note globale** : A (excellent) à F (insuffisant)

## Compétences démontrées

- Architecture logicielle modulaire
- Intégration d'APIs REST
- Validation de données avec Pydantic
- Gestion d'erreurs robuste
- Tests unitaires avec pytest
- Génération de rapports automatiques
- Utilisation d'IA locale (Ollama)
- Optimisation de stockage (Parquet)
