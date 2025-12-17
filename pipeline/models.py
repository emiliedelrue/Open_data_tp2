"""Modèles de données avec validation Pydantic."""
from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime, date


class GeocodingResult(BaseModel):
    """Résultat de géocodage d'une ville."""
    city_name: str
    label: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    score: float = 0.0
    postal_code: Optional[str] = None
    city_code: Optional[str] = None
    department: Optional[str] = None
    
    @property
    def is_valid(self) -> bool:
        """Vérifie si le géocodage est valide."""
        return self.score >= 0.7 and self.latitude is not None


class WeatherForecast(BaseModel):
    """Prévisions météo pour une ville."""
    city_name: str
    date: date
    temperature_max: Optional[float] = None  # °C
    temperature_min: Optional[float] = None  # °C
    precipitation: Optional[float] = None    # mm
    windspeed: Optional[float] = None        # km/h
    weather_code: Optional[int] = None       # Code WMO
    
    # Champs enrichis (géocodage)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    postal_code: Optional[str] = None
    geocoding_score: Optional[float] = None
    
    # Métadonnées
    fetched_at: datetime = Field(default_factory=datetime.now)
    quality_score: Optional[float] = None
    
    @validator('temperature_max', 'temperature_min')
    def validate_temperature(cls, v):
        """Valide les températures (-50°C à +60°C)."""
        if v is not None and (v < -50 or v > 60):
            return None
        return v
    
    @validator('precipitation')
    def validate_precipitation(cls, v):
        """Valide les précipitations (>= 0)."""
        if v is not None and v < 0:
            return None
        return v
    
    @validator('windspeed')
    def validate_windspeed(cls, v):
        """Valide la vitesse du vent (>= 0)."""
        if v is not None and v < 0:
            return None
        return v


class CityWeather(BaseModel):
    """Données complètes d'une ville avec météo."""
    city_name: str
    latitude: float
    longitude: float
    postal_code: Optional[str] = None
    geocoding_score: float
    forecasts: list[WeatherForecast] = []
    
    @property
    def avg_temperature(self) -> Optional[float]:
        """Température moyenne sur la période."""
        temps = [f.temperature_max for f in self.forecasts if f.temperature_max is not None]
        return sum(temps) / len(temps) if temps else None
    
    @property
    def total_precipitation(self) -> float:
        """Précipitations totales sur la période."""
        precips = [f.precipitation for f in self.forecasts if f.precipitation is not None]
        return sum(precips)


class QualityMetrics(BaseModel):
    """Métriques de qualité du dataset."""
    total_records: int
    valid_records: int
    completeness_score: float
    duplicates_count: int
    duplicates_pct: float
    geocoding_success_rate: float
    avg_geocoding_score: float
    null_counts: dict
    quality_grade: str  # A, B, C, D, F
    
    @property
    def is_acceptable(self) -> bool:
        """Dataset acceptable pour analyse."""
        return self.quality_grade in ['A', 'B', 'C']