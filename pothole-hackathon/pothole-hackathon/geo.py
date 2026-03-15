# geo.py
import random

class GeoLocator:
    def __init__(self):
        self.highways = {
            'NH-30': {
                'name': 'Raipur-Bilaspur',
                'length_km': 112,
                'segments': [
                    [0, 21.2514, 81.6296, 'Raipur'],
                    [10, 21.2965, 81.6842, 'Raipur'],
                    [20, 21.3416, 81.7388, 'Raipur'],
                    [30, 21.3867, 81.7934, 'Raipur'],
                    [40, 21.4318, 81.8480, 'Raipur'],
                    [50, 21.4769, 81.9026, 'Raipur'],
                    [60, 21.5220, 81.9572, 'Raipur'],
                    [70, 21.5671, 82.0118, 'Bilaspur'],
                    [80, 21.6122, 82.0664, 'Bilaspur'],
                    [90, 21.6573, 82.1210, 'Bilaspur'],
                    [100, 21.7024, 82.1756, 'Bilaspur'],
                    [112, 22.0797, 82.1391, 'Bilaspur']
                ]
            },
            'NH-53': {
                'name': 'Durg-Raipur',
                'length_km': 58,
                'segments': [
                    [0, 21.1901, 81.2849, 'Durg'],
                    [10, 21.1972, 81.3534, 'Durg'],
                    [20, 21.2043, 81.4219, 'Durg'],
                    [30, 21.2114, 81.4904, 'Raipur'],
                    [40, 21.2185, 81.5589, 'Raipur'],
                    [50, 21.2256, 81.6274, 'Raipur'],
                    [58, 21.2514, 81.6296, 'Raipur']
                ]
            },
            'NH-130': {
                'name': 'Bilaspur-Korea',
                'length_km': 142,
                'segments': [
                    [0, 22.0797, 82.1391, 'Bilaspur'],
                    [20, 22.1872, 82.1134, 'Bilaspur'],
                    [40, 22.2947, 82.0877, 'Bilaspur'],
                    [60, 22.4022, 82.0620, 'Korea'],
                    [80, 22.5097, 82.0363, 'Korea'],
                    [100, 22.6172, 82.0106, 'Korea'],
                    [120, 22.7247, 81.9849, 'Korea'],
                    [142, 23.1815, 82.0074, 'Korea']
                ]
            }
        }
    
    def get_location_at_km(self, highway, km):
        if highway not in self.highways:
            highway = 'NH-30'
        
        segments = self.highways[highway]['segments']
        
        for i in range(len(segments) - 1):
            km1, lat1, lon1, dist1 = segments[i]
            km2, lat2, lon2, dist2 = segments[i + 1]
            
            if km1 <= km <= km2:
                fraction = (km - km1) / (km2 - km1)
                lat = lat1 + (lat2 - lat1) * fraction
                lon = lon1 + (lon2 - lon1) * fraction
                district = dist2 if fraction > 0.5 else dist1
                
                return {
                    'lat': round(lat, 6),
                    'lon': round(lon, 6),
                    'highway': highway,
                    'district': district,
                    'km': km,
                    'landmark': f"KM {km} on {highway}"
                }
        
        return {
            'lat': segments[0][1],
            'lon': segments[0][2],
            'highway': highway,
            'district': segments[0][3],
            'km': km,
            'landmark': f"KM {km} on {highway}"
        }
    
    def get_random_location(self, highway=None):
        if not highway:
            highway = random.choice(list(self.highways.keys()))
        max_km = self.highways[highway]['length_km']
        km = random.randint(0, max_km)
        return self.get_location_at_km(highway, km)