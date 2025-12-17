"""Module de transformation et nettoyage des données météo."""
import pandas as pd
import numpy as np
from typing import Callable


class DataTransformer:
    """Transforme et nettoie les données météo."""
    
    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self.transformations_applied = []
    
    def remove_duplicates(self, subset: list[str] = None) -> 'DataTransformer':
        """Supprime les doublons."""
        initial = len(self.df)
        
        if subset is None:
            subset = ['city_name', 'date']
        
        self.df = self.df.drop_duplicates(subset=subset, keep='first')
        removed = initial - len(self.df)
        
        self.transformations_applied.append(f"Doublons supprimés: {removed}")
        return self
    
    def handle_missing_values(
        self, 
        numeric_strategy: str = 'median',
        text_strategy: str = 'unknown'
    ) -> 'DataTransformer':
        """Gère les valeurs manquantes."""
        
        # Colonnes numériques
        num_cols = self.df.select_dtypes(include=[np.number]).columns
        for col in num_cols:
            null_count = self.df[col].isnull().sum()
            if null_count > 0:
                if numeric_strategy == 'median':
                    fill_value = self.df[col].median()
                elif numeric_strategy == 'mean':
                    fill_value = self.df[col].mean()
                elif numeric_strategy == 'zero':
                    fill_value = 0
                else:
                    continue
                
                self.df[col] = self.df[col].fillna(fill_value)
                self.transformations_applied.append(
                    f"{col}: {null_count} nulls → {fill_value:.2f}"
                )
        
        # Colonnes texte
        text_cols = self.df.select_dtypes(include=['object']).columns
        for col in text_cols:
            null_count = self.df[col].isnull().sum()
            if null_count > 0:
                self.df[col] = self.df[col].fillna(text_strategy)
                self.transformations_applied.append(
                    f"{col}: {null_count} nulls → '{text_strategy}'"
                )
        
        return self
    
    def normalize_text_columns(self, columns: list[str] = None) -> 'DataTransformer':
        """Normalise les colonnes texte (strip, lower)."""
        if columns is None:
            columns = ['city_name']
        
        for col in columns:
            if col in self.df.columns:
                self.df[col] = self.df[col].astype(str).str.strip().str.lower()
        
        self.transformations_applied.append(f"Normalisation texte: {columns}")
        return self
    
    def filter_outliers(
        self, 
        columns: list[str], 
        method: str = 'iqr',
        threshold: float = 1.5
    ) -> 'DataTransformer':
        """Filtre les outliers."""
        initial = len(self.df)
        
        for col in columns:
            if col not in self.df.columns:
                continue
            
            if method == 'iqr':
                Q1 = self.df[col].quantile(0.25)
                Q3 = self.df[col].quantile(0.75)
                IQR = Q3 - Q1
                lower = Q1 - threshold * IQR
                upper = Q3 + threshold * IQR
                self.df = self.df[(self.df[col] >= lower) & (self.df[col] <= upper)]
        
        removed = initial - len(self.df)
        if removed > 0:
            self.transformations_applied.append(
                f"Outliers filtrés ({method}): {removed}"
            )
        return self
    
    def add_derived_columns(self) -> 'DataTransformer':
        """Ajoute des colonnes dérivées."""
        
        # Moyenne de température
        if 'temperature_max' in self.df.columns and 'temperature_min' in self.df.columns:
            self.df['temperature_avg'] = (
                self.df['temperature_max'] + self.df['temperature_min']
            ) / 2
            self.transformations_applied.append("Ajout: temperature_avg")
        
        # Catégorie de précipitations
        if 'precipitation' in self.df.columns:
            self.df['precipitation_category'] = pd.cut(
                self.df['precipitation'],
                bins=[0, 1, 5, 20, float('inf')],
                labels=['sec', 'faible', 'modéré', 'fort']
            )
            self.transformations_applied.append("Ajout: precipitation_category")
        
        # Catégorie de vent
        if 'windspeed' in self.df.columns:
            self.df['wind_category'] = pd.cut(
                self.df['windspeed'],
                bins=[0, 20, 40, 70, float('inf')],
                labels=['calme', 'modéré', 'fort', 'violent']
            )
            self.transformations_applied.append("Ajout: wind_category")
        
        # Flag géocodé
        if 'geocoding_score' in self.df.columns:
            self.df['is_geocoded'] = self.df['geocoding_score'] >= 0.7
            self.transformations_applied.append("Ajout: is_geocoded")
        
        return self
    
    def apply_custom(
        self, 
        func: Callable[[pd.DataFrame], pd.DataFrame], 
        name: str
    ) -> 'DataTransformer':
        """Applique une transformation personnalisée."""
        self.df = func(self.df)
        self.transformations_applied.append(f"Custom: {name}")
        return self
    
    def get_result(self) -> pd.DataFrame:
        """Retourne le DataFrame transformé."""
        return self.df
    
    def get_summary(self) -> str:
        """Retourne un résumé des transformations."""
        return "\n".join([f"   • {t}" for t in self.transformations_applied])