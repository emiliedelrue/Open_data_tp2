"""Module de scoring et rapport de qualité."""
import pandas as pd
from datetime import datetime
from pathlib import Path
from litellm import completion

from .config import QUALITY_THRESHOLDS, REPORTS_DIR
from .models import QualityMetrics


class QualityAnalyzer:
    """Analyse et score la qualité des données météo."""
    
    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.metrics = None
    
    def calculate_completeness(self) -> float:
        """Calcule le score de complétude (% de valeurs non-nulles)."""
        total_cells = self.df.size
        non_null_cells = self.df.notna().sum().sum()
        return non_null_cells / total_cells if total_cells > 0 else 0
    
    def count_duplicates(self) -> tuple[int, float]:
        """Compte les doublons."""
        duplicates = self.df.duplicated(subset=['city_name', 'date']).sum()
        pct = duplicates / len(self.df) * 100 if len(self.df) > 0 else 0
        return duplicates, pct
    
    def calculate_geocoding_stats(self) -> tuple[float, float]:
        """Calcule les stats de géocodage."""
        if 'geocoding_score' not in self.df.columns:
            return 0, 0
        
        valid_geo = self.df['geocoding_score'].notna() & (self.df['geocoding_score'] >= 0.7)
        success_rate = valid_geo.sum() / len(self.df) * 100 if len(self.df) > 0 else 0
        avg_score = self.df.loc[valid_geo, 'geocoding_score'].mean() if valid_geo.any() else 0
        
        return success_rate, avg_score
    
    def calculate_null_counts(self) -> dict:
        """Compte les valeurs nulles par colonne."""
        return self.df.isnull().sum().to_dict()
    
    def determine_grade(
        self, 
        completeness: float, 
        duplicates_pct: float, 
        geo_rate: float
    ) -> str:
        """Détermine la note de qualité globale."""
        score = 0
        
        # Complétude (40 points max)
        score += min(completeness * 40, 40)
        
        # Doublons (30 points max)
        if duplicates_pct <= 1:
            score += 30
        elif duplicates_pct <= 2:
            score += 25
        elif duplicates_pct <= 5:
            score += 15
        
        # Géocodage (30 points max)
        score += min(geo_rate / 100 * 30, 30)
        
        # Note finale
        if score >= 90:
            return 'A'
        elif score >= 75:
            return 'B'
        elif score >= 60:
            return 'C'
        elif score >= 40:
            return 'D'
        else:
            return 'F'
    
    def analyze(self) -> QualityMetrics:
        """Effectue l'analyse complète de qualité."""
        completeness = self.calculate_completeness()
        duplicates, duplicates_pct = self.count_duplicates()
        geo_rate, geo_avg = self.calculate_geocoding_stats()
        null_counts = self.calculate_null_counts()
        
        valid_records = len(self.df) - duplicates
        
        grade = self.determine_grade(completeness, duplicates_pct, geo_rate)
        
        self.metrics = QualityMetrics(
            total_records=len(self.df),
            valid_records=valid_records,
            completeness_score=round(completeness, 3),
            duplicates_count=duplicates,
            duplicates_pct=round(duplicates_pct, 2),
            geocoding_success_rate=round(geo_rate, 2),
            avg_geocoding_score=round(geo_avg, 3),
            null_counts=null_counts,
            quality_grade=grade,
        )
        
        return self.metrics
    
    def generate_ai_recommendations(self) -> str:
        """Génère des recommandations via l'IA (Ollama)."""
        if not self.metrics:
            self.analyze()
        
        context = f"""
Analyse de qualité d'un dataset météo :
- Total: {self.metrics.total_records} prévisions
- Complétude: {self.metrics.completeness_score * 100:.1f}%
- Doublons: {self.metrics.duplicates_pct:.1f}%
- Géocodage réussi: {self.metrics.geocoding_success_rate:.1f}%
- Note: {self.metrics.quality_grade}

Valeurs nulles par colonne:
{self.metrics.null_counts}
"""
        
        try:
            response = completion(
                model="ollama/mistral",
                messages=[
                    {
                        "role": "system",
                        "content": "Tu es un expert en qualité des données. Donne 5 recommandations concrètes et actionnables."
                    },
                    {
                        "role": "user", 
                        "content": f"{context}\n\nQuelles sont tes 5 recommandations prioritaires pour améliorer ce dataset météo ?"
                    }
                ],
                api_base="http://localhost:11434"
            )
            
            return response.choices[0].message.content
        except Exception as e:
            return f"Impossible de générer les recommandations IA: {e}"
    
    def generate_report(self, output_name: str = "quality_report") -> Path:
        """Génère un rapport de qualité complet en Markdown."""
        if not self.metrics:
            self.analyze()
        
        print("Génération des recommandations IA...")
        recommendations = self.generate_ai_recommendations()
        
        report = f"""# Rapport de Qualité - Données Météo

**Généré le** : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Métriques Globales

| Métrique | Valeur | Seuil |
|----------|--------|-------|
| **Note globale** | **{self.metrics.quality_grade}** | A-B-C = Acceptable |
| Total prévisions | {self.metrics.total_records} | - |
| Prévisions valides | {self.metrics.valid_records} | - |
| Complétude | {self.metrics.completeness_score * 100:.1f}% | ≥ 80% |
| Doublons | {self.metrics.duplicates_pct:.1f}% | ≤ 2% |
| Géocodage réussi | {self.metrics.geocoding_success_rate:.1f}% | ≥ 70% |
| Score géocodage moyen | {self.metrics.avg_geocoding_score:.3f} | ≥ 0.7 |

## Valeurs Manquantes par Colonne

| Colonne | Valeurs nulles | % |
|---------|----------------|---|
"""
        
        for col, count in sorted(self.metrics.null_counts.items(), key=lambda x: x[1], reverse=True):
            pct = count / self.metrics.total_records * 100 if self.metrics.total_records > 0 else 0
            report += f"| {col} | {count} | {pct:.1f}% |\n"
        
        report += f"""

## Recommandations IA

{recommendations}

## Conclusion

{"**Dataset acceptable** pour l'analyse." if self.metrics.is_acceptable else "⚠️ **Dataset nécessite des corrections** avant utilisation."}

---
*Rapport généré automatiquement par le pipeline météo Open Data*
"""
        
        # Sauvegarder
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = REPORTS_DIR / f"{output_name}_{timestamp}.md"
        filepath.write_text(report, encoding='utf-8')
        
        print(f"Rapport sauvegardé : {filepath}")
        return filepath