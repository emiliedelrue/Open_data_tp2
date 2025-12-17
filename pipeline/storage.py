"""Module de stockage des données."""
import json
import pandas as pd
from datetime import datetime
from pathlib import Path

from .config import RAW_DIR, PROCESSED_DIR


def save_raw_json(data: list[dict], name: str) -> Path:
    """
    Sauvegarde les données brutes en JSON.
    
    Args:
        data: Liste de dictionnaires
        name: Nom du fichier (sans extension)
    
    Returns:
        Chemin du fichier créé
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = RAW_DIR / f"{name}_{timestamp}.json"
    
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)
    
    size_kb = filepath.stat().st_size / 1024
    print(f"  JSON brut: {filepath.name} ({size_kb:.1f} KB)")
    
    return filepath


def save_parquet(df: pd.DataFrame, name: str) -> Path:
    """
    Sauvegarde le DataFrame en format Parquet.
    
    Args:
        df: DataFrame pandas
        name: Nom du fichier (sans extension)
    
    Returns:
        Chemin du fichier créé
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = PROCESSED_DIR / f"{name}_{timestamp}.parquet"
    
    df.to_parquet(filepath, index=False, compression="snappy")
    
    size_kb = filepath.stat().st_size / 1024
    print(f"  Parquet: {filepath.name} ({size_kb:.1f} KB)")
    
    return filepath


def load_parquet(filepath: str | Path) -> pd.DataFrame:
    """
    Charge un fichier Parquet.
    
    Args:
        filepath: Chemin du fichier
    
    Returns:
        DataFrame pandas
    """
    return pd.read_parquet(filepath)


def load_latest_parquet(pattern: str = "meteo_") -> pd.DataFrame:
    """
    Charge le fichier Parquet le plus récent.
    
    Args:
        pattern: Motif de recherche
    
    Returns:
        DataFrame pandas
    """
    files = list(PROCESSED_DIR.glob(f"{pattern}*.parquet"))
    
    if not files:
        raise FileNotFoundError(f"Aucun fichier Parquet trouvé avec le motif '{pattern}'")
    
    latest = max(files, key=lambda p: p.stat().st_mtime)
    print(f"Chargement: {latest.name}")
    
    return pd.read_parquet(latest)