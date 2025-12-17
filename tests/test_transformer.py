"""Tests pour le transformer."""
import pytest
import pandas as pd
import numpy as np
from pipeline.transformer import DataTransformer


class TestDataTransformer:
    """Tests pour DataTransformer."""
    
    @pytest.fixture
    def sample_df(self):
        """DataFrame de test avec des données météo."""
        return pd.DataFrame({
            'city_name': ['Paris', 'Lyon', 'Paris', 'Marseille'],
            'date': ['2024-01-01', '2024-01-01', '2024-01-01', '2024-01-02'],
            'temperature_max': [15.0, None, 15.0, 25.0],
            'temperature_min': [5.0, 2.0, 5.0, 15.0],
            'precipitation': [0.5, None, 0.5, 10.0],
        })
    
    def test_remove_duplicates(self, sample_df):
        """Test la suppression des doublons."""
        transformer = DataTransformer(sample_df)
        result = transformer.remove_duplicates(['city_name', 'date']).get_result()
        
        # Paris + 2024-01-01 apparaît 2 fois, devrait être réduit à 1
        assert len(result) == 3
        assert not result.duplicated(subset=['city_name', 'date']).any()
    
    def test_handle_missing_values_median(self, sample_df):
        """Test le remplacement des valeurs manquantes par la médiane."""
        transformer = DataTransformer(sample_df)
        result = transformer.handle_missing_values(numeric_strategy='median').get_result()
        
        # Vérifier qu'il n'y a plus de valeurs nulles dans les colonnes numériques
        assert result['temperature_max'].isnull().sum() == 0
        assert result['precipitation'].isnull().sum() == 0
        
        # La médiane de [15.0, 15.0, 25.0] est 15.0
        # Donc la valeur None devrait être remplacée par 15.0
        assert result.loc[1, 'temperature_max'] == 15.0
    
    def test_normalize_text(self, sample_df):
        """Test la normalisation du texte."""
        # Ajouter des variations de casse et espaces
        sample_df['city_name'] = ['  PARIS  ', 'Lyon', 'paris', 'Marseille']
        
        transformer = DataTransformer(sample_df)
        result = transformer.normalize_text_columns(['city_name']).get_result()
        
        # Tous les noms doivent être en minuscules
        assert all(result['city_name'].str.islower())
        # Pas d'espaces au début
        assert not any(result['city_name'].str.startswith(' '))
        # Pas d'espaces à la fin
        assert not any(result['city_name'].str.endswith(' '))
    
    def test_add_derived_columns(self, sample_df):
        """Test l'ajout de colonnes dérivées."""
        transformer = DataTransformer(sample_df)
        result = transformer.add_derived_columns().get_result()
        
        # Vérifier que temperature_avg existe
        assert 'temperature_avg' in result.columns
        
        # Vérifier le calcul de la moyenne
        first_row = result.iloc[0]
        expected_avg = (first_row['temperature_max'] + first_row['temperature_min']) / 2
        assert first_row['temperature_avg'] == expected_avg
        
        # Vérifier que precipitation_category existe
        assert 'precipitation_category' in result.columns
    
    def test_chaining_transformations(self, sample_df):
        """Test le chaînage des transformations."""
        transformer = DataTransformer(sample_df)
        result = (
            transformer
            .remove_duplicates()
            .handle_missing_values()
            .normalize_text_columns()
            .add_derived_columns()
            .get_result()
        )
        
        # Vérifier que toutes les transformations ont été appliquées
        assert len(transformer.transformations_applied) >= 4
        
        # Doublons supprimés
        assert len(result) <= len(sample_df)
        
        # Colonne dérivée ajoutée
        assert 'temperature_avg' in result.columns
        
        # Texte normalisé
        assert all(result['city_name'].str.islower())
    
    def test_filter_outliers(self, sample_df):
        """Test le filtrage des outliers."""
        # Ajouter un outlier extrême
        sample_df.loc[len(sample_df)] = ['Nice', '2024-01-03', 500.0, 5.0, 0.0]
        
        transformer = DataTransformer(sample_df)
        result = transformer.filter_outliers(['temperature_max'], method='iqr').get_result()
        
        # L'outlier (500°C) devrait être supprimé
        assert result['temperature_max'].max() < 100
        assert len(result) < len(sample_df)