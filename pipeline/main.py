#!/usr/bin/env python3
"""Script principal du pipeline météo."""
import argparse
from datetime import datetime
import pandas as pd

from .enricher import DataEnricher
from .transformer import DataTransformer
from .quality import QualityAnalyzer
from .storage import save_raw_json, save_parquet
from .config import FRENCH_CITIES, MAX_CITIES


def run_pipeline(
    cities: list[str] = None,
    max_cities: int = MAX_CITIES,
    verbose: bool = True
) -> dict:
    """
    Exécute le pipeline complet.
    
    Args:
        cities: Liste de villes (utilise FRENCH_CITIES par défaut)
        max_cities: Nombre max de villes
        verbose: Afficher la progression
    
    Returns:
        Statistiques du pipeline
    """
    stats = {"start_time": datetime.now()}
    
    print("=" * 60)
    print("PIPELINE MÉTÉO OPEN DATA")
    print("=" * 60)
    
    # === ÉTAPE 1 : Préparation ===
    if cities is None:
        cities = FRENCH_CITIES[:max_cities]
    
    print(f"\nVilles sélectionnées : {len(cities)}")
    print(f"   {', '.join(cities[:5])}{'...' if len(cities) > 5 else ''}")
    
    # === ÉTAPE 2 : Enrichissement (Géocodage + Météo) ===
    print("\nÉTAPE 1 : Enrichissement (Géocodage + Météo)")
    enricher = DataEnricher()
    forecasts = enricher.enrich_full_pipeline(cities)
    
    if not forecasts:
        print("Aucune donnée récupérée. Arrêt.")
        return {"error": "No data fetched"}
    
    # Sauvegarder les données brutes
    save_raw_json(forecasts, "meteo_raw")
    stats["enricher"] = enricher.get_stats()
    
    # === ÉTAPE 3 : Transformation ===
    print("\nÉTAPE 2 : Transformation et nettoyage")
    df = pd.DataFrame(forecasts)
    
    transformer = DataTransformer(df)
    df_clean = (
        transformer
        .remove_duplicates()
        .handle_missing_values(numeric_strategy='median', text_strategy='unknown')
        .normalize_text_columns(['city_name'])
        .add_derived_columns()
        .get_result()
    )
    
    print(f"   Résumé des transformations:")
    print(transformer.get_summary())
    stats["transformer"] = {"transformations": transformer.transformations_applied}
    
    # === ÉTAPE 4 : Analyse de qualité ===
    print("\nÉTAPE 3 : Analyse de qualité")
    analyzer = QualityAnalyzer(df_clean)
    metrics = analyzer.analyze()
    
    print(f"   Note: {metrics.quality_grade}")
    print(f"   Complétude: {metrics.completeness_score * 100:.1f}%")
    print(f"   Doublons: {metrics.duplicates_pct:.1f}%")
    print(f"   Géocodage: {metrics.geocoding_success_rate:.1f}%")
    
    # Générer le rapport
    report_path = analyzer.generate_report("meteo_quality")
    stats["quality"] = metrics.dict()
    
    # === ÉTAPE 5 : Stockage final ===
    print("\nÉTAPE 4 : Stockage final")
    output_path = save_parquet(df_clean, "meteo_processed")
    stats["output_path"] = str(output_path)
    
    # === RÉSUMÉ ===
    stats["end_time"] = datetime.now()
    stats["duration_seconds"] = (stats["end_time"] - stats["start_time"]).seconds
    
    print("\n" + "=" * 60)
    print("PIPELINE TERMINÉ")
    print("=" * 60)
    print(f"   Durée: {stats['duration_seconds']}s")
    print(f"   Prévisions: {len(df_clean)}")
    print(f"   Villes: {df_clean['city_name'].nunique()}")
    print(f"   Qualité: {metrics.quality_grade}")
    print(f"   Fichier: {output_path}")
    print(f"   Rapport: {report_path}")
    
    return stats


def main():
    """Point d'entrée CLI."""
    parser = argparse.ArgumentParser(description="Pipeline Météo Open Data")
    parser.add_argument(
        "--max-cities", "-m", 
        type=int, 
        default=MAX_CITIES, 
        help=f"Nombre max de villes (défaut: {MAX_CITIES})"
    )
    parser.add_argument(
        "--verbose", "-v", 
        action="store_true", 
        default=True,
        help="Afficher la progression"
    )
    
    args = parser.parse_args()
    
    run_pipeline(
        max_cities=args.max_cities,
        verbose=args.verbose
    )


if __name__ == "__main__":
    main()