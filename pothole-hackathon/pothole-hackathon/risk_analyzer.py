# risk_analyzer.py
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import random

class RiskAnalyzer:
    def __init__(self):
        # Accident data for Chhattisgarh highways (simulated)
        self.accident_hotspots = {
            'NH-30': [
                {'lat': 21.35, 'lon': 81.75, 'count': 12, 'severity': 'fatal'},  # Raipur outskirts
                {'lat': 21.55, 'lon': 81.95, 'count': 8, 'severity': 'major'},   # Arang
                {'lat': 21.85, 'lon': 82.10, 'count': 15, 'severity': 'fatal'},  # Bilaspur approach
                {'lat': 22.05, 'lon': 82.13, 'count': 5, 'severity': 'minor'}     # Bilaspur city
            ],
            'NH-53': [
                {'lat': 21.19, 'lon': 81.30, 'count': 10, 'severity': 'major'},   # Durg
                {'lat': 21.21, 'lon': 81.45, 'count': 7, 'severity': 'minor'},    # Bhilai
                {'lat': 21.23, 'lon': 81.60, 'count': 9, 'severity': 'major'}     # Raipur approach
            ],
            'NH-130': [
                {'lat': 22.10, 'lon': 82.12, 'count': 6, 'severity': 'minor'},    # Bilaspur
                {'lat': 22.45, 'lon': 82.05, 'count': 11, 'severity': 'fatal'},   # Kota
                {'lat': 22.80, 'lon': 81.99, 'count': 8, 'severity': 'major'},    # Chirmiri
                {'lat': 23.15, 'lon': 82.01, 'count': 4, 'severity': 'minor'}     # Korea
            ]
        }
        
        self.traffic_weights = {
            'NH-30': 0.9,   # High traffic
            'NH-53': 0.8,   # Medium-high
            'NH-130': 0.6   # Medium
        }
        
        self.severity_weights = {
            'High': 1.0,
            'Medium': 0.6,
            'Low': 0.3
        }
        
        self.accident_severity_weights = {
            'fatal': 1.0,
            'major': 0.7,
            'minor': 0.3
        }
    
    def calculate_risk_score(self, pothole, nearby_potholes):
        """
        Calculate comprehensive risk score (0-10)
        Factors: severity, density, accident history, traffic
        """
        # 1. Severity factor (0-1)
        severity_factor = self.severity_weights.get(pothole.get('severity', 'Low'), 0.3)
        
        # 2. Density factor - potholes within 2km
        density = len(nearby_potholes)
        density_factor = min(density / 10, 1.0)  # Normalize to 0-1
        
        # 3. Accident history factor
        accident_factor = self._get_accident_factor(
            pothole.get('latitude', 21.25),
            pothole.get('longitude', 81.63),
            pothole.get('highway', 'NH-30')
        )
        
        # 4. Traffic volume factor
        traffic_factor = self.traffic_weights.get(pothole.get('highway', 'NH-30'), 0.5)
        
        # Weighted calculation
        risk_score = (
            severity_factor * 0.35 +
            density_factor * 0.20 +
            accident_factor * 0.30 +
            traffic_factor * 0.15
        ) * 10  # Scale to 0-10
        
        return round(risk_score, 1)
    
    def _get_accident_factor(self, lat, lon, highway):
        """Calculate accident risk based on proximity to hotspots"""
        hotspots = self.accident_hotspots.get(highway, [])
        
        if not hotspots:
            return 0.2
        
        max_factor = 0
        for hotspot in hotspots:
            # Calculate distance
            distance = np.sqrt((lat - hotspot['lat'])**2 + (lon - hotspot['lon'])**2)
            
            if distance < 0.02:  # Within ~2km
                # Very high risk
                factor = self.accident_severity_weights.get(hotspot['severity'], 0.5) * 1.0
            elif distance < 0.05:  # Within ~5km
                factor = self.accident_severity_weights.get(hotspot['severity'], 0.5) * 0.7
            elif distance < 0.1:  # Within ~10km
                factor = self.accident_severity_weights.get(hotspot['severity'], 0.5) * 0.4
            else:
                factor = 0.1
            
            # Weight by accident count
            factor = factor * min(hotspot['count'] / 10, 1.0)
            
            max_factor = max(max_factor, factor)
        
        return min(max_factor, 1.0)
    
    def get_risk_color(self, risk_score):
        """Get color based on risk score"""
        if risk_score >= 7:
            return '#ef4444'  # Red - High Risk
        elif risk_score >= 4:
            return '#f59e0b'  # Orange - Medium Risk
        else:
            return '#10b981'  # Green - Low Risk
    
    def get_risk_label(self, risk_score):
        """Get label based on risk score"""
        if risk_score >= 7:
            return 'CRITICAL'
        elif risk_score >= 4:
            return 'MODERATE'
        else:
            return 'LOW'
    
    def generate_risk_heatmap_data(self, potholes):
        """Generate enhanced heatmap data with risk scores"""
        heatmap_data = []
        
        for i, p in enumerate(potholes):
            # Find nearby potholes
            nearby = []
            for j, q in enumerate(potholes):
                if i != j:
                    distance = np.sqrt(
                        (p['latitude'] - q['latitude'])**2 + 
                        (p['longitude'] - q['longitude'])**2
                    )
                    if distance < 0.02:  # Within ~2km
                        nearby.append(q)
            
            # Calculate risk score
            risk_score = self.calculate_risk_score(p, nearby)
            
            heatmap_data.append({
                'lat': p['latitude'],
                'lng': p['longitude'],
                'weight': risk_score / 10,  # For heatmap (0-1)
                'risk_score': risk_score,
                'risk_color': self.get_risk_color(risk_score),
                'risk_label': self.get_risk_label(risk_score),
                'severity': p['severity'],
                'pothole_id': p['pothole_id'],
                'highway': p['highway'],
                'km': p.get('km', 0)
            })
        
        return heatmap_data
    
    def get_highway_risk_summary(self, potholes):
        """Get risk summary by highway"""
        summary = {}
        
        for p in potholes:
            highway = p['highway']
            if highway not in summary:
                summary[highway] = {
                    'total': 0,
                    'critical': 0,
                    'moderate': 0,
                    'low': 0,
                    'avg_risk': 0,
                    'risk_sum': 0
                }
            
            # Find nearby for risk calculation
            nearby = []
            for q in potholes:
                if p != q:
                    distance = np.sqrt(
                        (p['latitude'] - q['latitude'])**2 + 
                        (p['longitude'] - q['longitude'])**2
                    )
                    if distance < 0.02:
                        nearby.append(q)
            
            risk_score = self.calculate_risk_score(p, nearby)
            
            summary[highway]['total'] += 1
            summary[highway]['risk_sum'] += risk_score
            
            if risk_score >= 7:
                summary[highway]['critical'] += 1
            elif risk_score >= 4:
                summary[highway]['moderate'] += 1
            else:
                summary[highway]['low'] += 1
        
        for h in summary:
            if summary[h]['total'] > 0:
                summary[h]['avg_risk'] = round(summary[h]['risk_sum'] / summary[h]['total'], 1)
            del summary[h]['risk_sum']
        
        return summary