# map_engine.py
import folium
from folium.plugins import HeatMap, Fullscreen
import pandas as pd

class MapEngine:
    def __init__(self):
        self.tile_layers = {
            'normal': {
                'name': 'OpenStreetMap',
                'tiles': 'OpenStreetMap',
                'attr': 'OpenStreetMap'
            },
            'satellite': {
                'name': 'Google Satellite',
                'tiles': 'https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}',
                'attr': 'Google'
            },
            'terrain': {
                'name': 'Terrain',
                'tiles': 'https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',
                'attr': 'OpenTopoMap'
            }
        }
    
    def create_map(self, center=[21.2514, 81.6296], zoom=8, layer='satellite'):
        """Create base map with selected tile layer"""
        layer_config = self.tile_layers.get(layer, self.tile_layers['satellite'])
        
        m = folium.Map(
            location=center,
            zoom_start=zoom,
            tiles=layer_config['tiles'],
            attr=layer_config['attr'],
            control_scale=True
        )
        
        Fullscreen().add_to(m)
        return m
    
    def add_markers(self, map_obj, potholes_df):
        """Add pothole markers with severity-based colors"""
        for _, row in potholes_df.iterrows():
            if row['severity'] == 'High':
                color = 'red'
                icon = 'exclamation-triangle'
            elif row['severity'] == 'Medium':
                color = 'orange'
                icon = 'exclamation-circle'
            else:
                color = 'green'
                icon = 'info-circle'
            
            popup_html = f"""
            <div style="font-family: Arial; width: 220px;">
                <h4 style="color: #333; margin:0 0 8px;">{row['pothole_id']}</h4>
                <p style="margin:3px 0;"><b>Location:</b> {row['highway']} KM {row['km']}</p>
                <p style="margin:3px 0;"><b>District:</b> {row['district']}</p>
                <p style="margin:3px 0;"><b>Severity:</b> 
                    <span style="color:{color}; font-weight:bold;">{row['severity']}</span>
                </p>
                <p style="margin:3px 0;"><b>Risk Score:</b> {row['risk_score']}/10</p>
                <p style="margin:3px 0;"><b>Status:</b> {row['status']}</p>
                <p style="margin:3px 0;"><b>Time:</b> {row['timestamp'][:19]}</p>
            </div>
            """
            
            folium.Marker(
                [row['latitude'], row['longitude']],
                popup=folium.Popup(popup_html, max_width=250),
                icon=folium.Icon(color=color, icon=icon, prefix='fa')
            ).add_to(map_obj)
        
        return map_obj
    
    def add_heatmap(self, map_obj, potholes_df):
        """Add heatmap layer based on pothole density"""
        if len(potholes_df) == 0:
            return map_obj
        
        heat_data = []
        for _, row in potholes_df.iterrows():
            weight = row['risk_score'] / 10
            heat_data.append([row['latitude'], row['longitude'], weight])
        
        HeatMap(
            heat_data,
            radius=15,
            blur=10,
            max_zoom=1,
            gradient={0.4: 'blue', 0.6: 'lime', 0.8: 'yellow', 1.0: 'red'}
        ).add_to(map_obj)
        
        return map_obj
    
    def add_highway_overlay(self, map_obj):
        """Add highway lines on map"""
        highways = {
            'NH-30': [[21.2514, 81.6296], [22.0797, 82.1391]],
            'NH-53': [[21.1901, 81.2849], [21.2514, 81.6296]],
            'NH-130': [[22.0797, 82.1391], [23.1815, 82.0074]]
        }
        
        for name, points in highways.items():
            folium.PolyLine(
                points,
                color='blue',
                weight=2,
                opacity=0.6,
                popup=name,
                tooltip=name
            ).add_to(map_obj)
        
        return map_obj
    
    def get_map_html(self, potholes_df, layer='satellite', show_heatmap=False):
        """Generate complete map HTML"""
        m = self.create_map(layer=layer)
        m = self.add_highway_overlay(m)
        
        if len(potholes_df) > 0:
            if show_heatmap:
                m = self.add_heatmap(m, potholes_df)
            else:
                m = self.add_markers(m, potholes_df)
        
        folium.LayerControl().add_to(m)
        return m._repr_html_()