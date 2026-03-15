# severity.py
import random

class SeverityAnalyzer:
    def __init__(self):
        self.weights = {
            'area': 0.4,
            'depth': 0.3,
            'water': 0.2,
            'location': 0.1
        }
    
    def analyze(self, detection, context='highway'):
        area = detection['area']
        
        if area < 5000:
            area_score = 20
            size = "Small"
        elif area < 15000:
            area_score = 50
            size = "Medium"
        elif area < 30000:
            area_score = 75
            size = "Large"
        else:
            area_score = 95
            size = "Critical"
        
        depth_score = detection['confidence'] * 80
        water_score = random.randint(0, 100) if area > 10000 else random.randint(0, 30)
        location_score = 80 if context == 'highway' else 60
        
        total = (
            area_score * self.weights['area'] +
            depth_score * self.weights['depth'] +
            water_score * self.weights['water'] +
            location_score * self.weights['location']
        )
        
        if total < 35:
            severity = "Low"
        elif total < 65:
            severity = "Medium"
        else:
            severity = "High"
        
        return {
            'severity': severity,
            'risk_score': round(total / 10, 1),
            'size_category': size,
            'water_detected': water_score > 50,
            'details': {
                'area_score': area_score,
                'depth_score': round(depth_score, 1),
                'water_score': water_score,
                'location_score': location_score
            }
        }