"""Module d'enrichissement : croisement météo + géolocalisation."""
import pandas as pd
from typing import Optional
from tqdm import tqdm

from .fetchers.adresse import AdresseFetcher
from .fetchers.meteo import MeteoFetcher
from .models import GeocodingResult


class DataEnricher:
    """Enrichit les données météo avec la géolocalisation."""
    
    def __init__(self):
        self.geocoder = AdresseFetcher()
        self.meteo_fetcher = MeteoFetcher()
        self.enrichment_stats = {
            "cities_geocoded": 0,
            "geocoding_success": 0,
            "geocoding_failed": 0,
            "forecasts_fetched": 0,
        }
    
    def geocode_cities(self, cities: list[str]) -> dict[str, GeocodingResult]:
        """
        Géocode toutes les villes et construit un cache.
        
        Args:
            cities: Liste de noms de villes
        
        Returns:
            Dictionnaire ville -> résultat de géocodage
        """
        cache = {}
        
        print(f"Géocodage de {len(cities)} villes...")
        
        for result in self.geocoder.fetch_all(cities):
            cache[result.city_name] = result
            self.enrichment_stats["cities_geocoded"] += 1
            
            if result.is_valid:
                self.enrichment_stats["geocoding_success"] += 1
            else:
                self.enrichment_stats["geocoding_failed"] += 1
        
        success_rate = (self.enrichment_stats["geocoding_success"] / 
                       self.enrichment_stats["cities_geocoded"] * 100 
                       if self.enrichment_stats["cities_geocoded"] > 0 else 0)
        
        print(f"Taux de succès géocodage: {success_rate:.1f}%")
        
        return cache
    
    def fetch_weather_for_cities(
        self, 
        geocoding_cache: dict[str, GeocodingResult]
    ) -> list[dict]:
        """
        Récupère les prévisions météo pour les villes géocodées.
        
        Args:
            geocoding_cache: Cache de géocodage
        
        Returns:
            Liste des prévisions enrichies
        """
        # Filtrer les villes avec géocodage valide
        valid_cities = [
            (name, geo.latitude, geo.longitude)
            for name, geo in geocoding_cache.items()
            if geo.is_valid
        ]
        
        if not valid_cities:
            print("Aucune ville valide à analyser")
            return []
        
        print(f"\nRécupération météo pour {len(valid_cities)} villes...")
        
        all_forecasts = []
        
        for forecast in self.meteo_fetcher.fetch_all(valid_cities):
            # Enrichir avec les données de géocodage
            city_name = forecast["city_name"]
            geo = geocoding_cache.get(city_name)
            
            if geo and geo.is_valid:
                forecast["latitude"] = geo.latitude
                forecast["longitude"] = geo.longitude
                forecast["postal_code"] = geo.postal_code
                forecast["geocoding_score"] = geo.score
            
            all_forecasts.append(forecast)
            self.enrichment_stats["forecasts_fetched"] += 1
        
        return all_forecasts
    
    def enrich_full_pipeline(self, cities: list[str]) -> list[dict]:
        """
        Pipeline complet : géocodage + météo.
        
        Args:
            cities: Liste de noms de villes
        
        Returns:
            Liste des prévisions enrichies
        """
        print("=" * 60)
        print("ENRICHISSEMENT COMPLET")
        print("=" * 60)
        
        # Étape 1 : Géocodage
        geocoding_cache = self.geocode_cities(cities)
        
        # Étape 2 : Météo
        enriched_forecasts = self.fetch_weather_for_cities(geocoding_cache)
        
        return enriched_forecasts
    
    def get_stats(self) -> dict:
        """Retourne les statistiques d'enrichissement."""
        stats = self.enrichment_stats.copy()
        stats["geocoder_stats"] = self.geocoder.get_stats()
        stats["meteo_stats"] = self.meteo_fetcher.get_stats()
        
        return stats