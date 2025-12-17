"""Tests pour les fetchers."""
import pytest
from pipeline.fetchers.meteo import MeteoFetcher
from pipeline.fetchers.adresse import AdresseFetcher


class TestMeteoFetcher:
    """Tests pour MeteoFetcher."""
    
    def test_fetch_city_forecast_returns_list(self):
        """Test que fetch_city_forecast retourne une liste."""
        fetcher = MeteoFetcher()
        result = fetcher.fetch_city_forecast("Paris", 48.8566, 2.3522)
        
        assert isinstance(result, list)
        assert len(result) > 0
    
    def test_forecast_has_required_fields(self):
        """Test que les prévisions ont les champs requis."""
        fetcher = MeteoFetcher()
        forecasts = fetcher.fetch_city_forecast("Lyon", 45.75, 4.85)
        
        if forecasts:
            forecast = forecasts[0]
            assert "city_name" in forecast
            assert "date" in forecast
            assert "temperature_max" in forecast
            assert "temperature_min" in forecast
    
    def test_invalid_coordinates(self):
        """Test avec des coordonnées invalides."""
        fetcher = MeteoFetcher()
        result = fetcher.fetch_city_forecast("Test", 999, 999)
        
        # Devrait retourner une liste vide ou gérer l'erreur
        assert isinstance(result, list)


class TestAdresseFetcher:
    """Tests pour AdresseFetcher."""
    
    def test_geocode_valid_city(self):
        """Test le géocodage d'une ville valide."""
        fetcher = AdresseFetcher()
        result = fetcher.geocode_city("Paris")
        
        assert result.city_name == "Paris"
        assert result.score > 0.7
        assert result.latitude is not None
        assert result.longitude is not None
        assert result.is_valid is True
    
    def test_geocode_multiple_cities(self):
        """Test le géocodage de plusieurs villes."""
        fetcher = AdresseFetcher()
        cities = ["Paris", "Lyon", "Marseille"]
        results = fetcher.fetch_batch(cities)
        
        assert len(results) == 3
        assert all(r.is_valid for r in results)
    
    def test_geocode_invalid_city(self):
        """Test le géocodage d'une ville invalide."""
        fetcher = AdresseFetcher()
        result = fetcher.geocode_city("VilleQuiNExistePas123")
        
        assert result.score < 0.7 or result.latitude is None
        assert result.is_valid is False
    
    def test_geocode_empty_string(self):
        """Test le géocodage d'une chaîne vide."""
        fetcher = AdresseFetcher()
        result = fetcher.geocode_city("")
        
        assert result.score == 0
        assert result.is_valid is False