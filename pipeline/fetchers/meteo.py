"""Fetcher pour l'API OpenMeteo."""
from typing import Generator
from datetime import datetime, timedelta
from tqdm import tqdm

from .base import BaseFetcher
from ..config import METEO_CONFIG, FORECAST_DAYS
from ..models import WeatherForecast


class MeteoFetcher(BaseFetcher):
    """Fetcher pour OpenMeteo (prévisions météo)."""
    
    def __init__(self):
        super().__init__(METEO_CONFIG)
    
    def fetch_city_forecast(self, city_name: str, latitude: float, longitude: float) -> list[dict]:
        """
        Récupère les prévisions météo pour une ville.
        
        Args:
            city_name: Nom de la ville
            latitude: Latitude
            longitude: Longitude
        
        Returns:
            Liste des prévisions (une par jour)
        """
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,windspeed_10m_max,weathercode",
            "timezone": "Europe/Paris",
            "forecast_days": FORECAST_DAYS,
        }
        
        try:
            data = self._make_request("/forecast", params)
            
            # Parser les données
            daily = data.get("daily", {})
            dates = daily.get("time", [])
            temp_max = daily.get("temperature_2m_max", [])
            temp_min = daily.get("temperature_2m_min", [])
            precip = daily.get("precipitation_sum", [])
            wind = daily.get("windspeed_10m_max", [])
            weather_codes = daily.get("weathercode", [])
            
            forecasts = []
            for i in range(len(dates)):
                forecast = {
                    "city_name": city_name,
                    "date": dates[i],
                    "temperature_max": temp_max[i] if i < len(temp_max) else None,
                    "temperature_min": temp_min[i] if i < len(temp_min) else None,
                    "precipitation": precip[i] if i < len(precip) else None,
                    "windspeed": wind[i] if i < len(wind) else None,
                    "weather_code": weather_codes[i] if i < len(weather_codes) else None,
                }
                forecasts.append(forecast)
            
            self.stats["items_fetched"] += len(forecasts)
            return forecasts
            
        except Exception as e:
            print(f"Erreur météo pour {city_name}: {e}")
            return []
    
    def fetch_batch(self, cities_coords: list[tuple[str, float, float]]) -> list[dict]:
        """
        Récupère les prévisions pour un lot de villes.
        
        Args:
            cities_coords: Liste de (nom_ville, lat, lon)
        
        Returns:
            Liste de toutes les prévisions
        """
        all_forecasts = []
        
        for city_name, lat, lon in cities_coords:
            forecasts = self.fetch_city_forecast(city_name, lat, lon)
            all_forecasts.extend(forecasts)
            self._rate_limit()
        
        return all_forecasts
    
    def fetch_all(
        self, 
        cities_coords: list[tuple[str, float, float]], 
        verbose: bool = True
    ) -> Generator[dict, None, None]:
        """
        Récupère toutes les prévisions avec barre de progression.
        
        Args:
            cities_coords: Liste de (nom_ville, lat, lon)
            verbose: Afficher la progression
        
        Yields:
            Prévisions une par une
        """
        from datetime import datetime
        
        self.stats["start_time"] = datetime.now()
        
        iterator = tqdm(cities_coords, desc="Météo", disable=not verbose)
        
        for city_name, lat, lon in iterator:
            forecasts = self.fetch_city_forecast(city_name, lat, lon)
            
            for forecast in forecasts:
                yield forecast
            
            self._rate_limit()
        
        self.stats["end_time"] = datetime.now()
        
        if verbose:
            duration = (self.stats["end_time"] - self.stats["start_time"]).seconds
            print(f"{self.stats['items_fetched']} prévisions en {duration}s")