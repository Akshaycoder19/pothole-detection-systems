# database.py
import json
import os
from datetime import datetime
import uuid

class Database:
    def __init__(self, db_file='potholes.json'):
        self.db_file = db_file
        self.complaints_file = 'complaints.json'
        self.data = self.load()
        self.complaints = self.load_complaints()
    
    def load(self):
        """Load potholes from JSON file"""
        if os.path.exists(self.db_file):
            with open(self.db_file, 'r') as f:
                return json.load(f)
        return []
    
    def load_complaints(self):
        """Load complaints from JSON file"""
        if os.path.exists(self.complaints_file):
            with open(self.complaints_file, 'r') as f:
                return json.load(f)
        return []
    
    def save(self):
        """Save potholes to JSON file"""
        with open(self.db_file, 'w') as f:
            json.dump(self.data, f, indent=2)
    
    def save_complaints(self):
        """Save complaints to JSON file"""
        with open(self.complaints_file, 'w') as f:
            json.dump(self.complaints, f, indent=2)
    
    def add_pothole(self, pothole):
        """Add new pothole detection"""
        if 'id' not in pothole:
            pothole['id'] = str(uuid.uuid4())[:8]
        
        if 'pothole_id' not in pothole:
            pothole['pothole_id'] = f"PTH-{datetime.now().strftime('%Y%m%d')}-{len(self.data)}"
        
        if 'timestamp' not in pothole:
            pothole['timestamp'] = datetime.now().isoformat()
        
        if 'status' not in pothole:
            pothole['status'] = 'Pending'
        
        # Initialize lifecycle array
        if 'lifecycle' not in pothole:
            pothole['lifecycle'] = [{
                'date': pothole['timestamp'],
                'stage': 'detected',
                'notes': f"Pothole detected on {pothole['highway']} at KM {pothole.get('km', 0)}"
            }]
        
        self.data.append(pothole)
        self.save()
        return pothole['id']
    
    def add_complaint(self, pothole_id, complaint_data):
        """Add complaint for a pothole"""
        complaint = {
            'pothole_id': pothole_id,
            'complaint_id': complaint_data.get('id'),
            'reference': complaint_data.get('reference'),
            'timestamp': datetime.now().isoformat(),
            'status': 'filed'
        }
        self.complaints.append(complaint)
        self.save_complaints()
        
        # Update pothole status and add to lifecycle
        for p in self.data:
            if p.get('id') == pothole_id or p.get('pothole_id') == pothole_id:
                p['status'] = 'Complaint Filed'
                p['complaint_id'] = complaint_data.get('id')
                p['complaint_ref'] = complaint_data.get('reference')
                p['complaint_timestamp'] = datetime.now().isoformat()
                p['complaint_status'] = 'filed'
                
                # Add to lifecycle
                if 'lifecycle' not in p:
                    p['lifecycle'] = []
                p['lifecycle'].append({
                    'date': datetime.now().isoformat(),
                    'stage': 'complaint_filed',
                    'complaint_id': complaint_data.get('id'),
                    'notes': f"Complaint filed with {complaint_data.get('portal', 'portal')}"
                })
                break
        self.save()
    
    def add_verification(self, pothole_id, status, notes=""):
        """Add verification record to pothole history"""
        for p in self.data:
            if p.get('id') == pothole_id or p.get('pothole_id') == pothole_id:
                if 'lifecycle' not in p:
                    p['lifecycle'] = []
                
                p['lifecycle'].append({
                    'date': datetime.now().isoformat(),
                    'stage': 'verification',
                    'status': status,
                    'notes': notes
                })
                
                if status == 'REPAIRED':
                    p['status'] = 'Resolved'
                    p['lifecycle'].append({
                        'date': datetime.now().isoformat(),
                        'stage': 'resolved',
                        'notes': 'Pothole verified as repaired'
                    })
                elif status == 'NOT_REPAIRED':
                    p['status'] = 'Verification Failed'
                
                self.save()
                return True
        return False
    
    def add_escalation(self, pothole_id, level, authority):
        """Add escalation record"""
        for p in self.data:
            if p.get('id') == pothole_id or p.get('pothole_id') == pothole_id:
                if 'lifecycle' not in p:
                    p['lifecycle'] = []
                
                p['lifecycle'].append({
                    'date': datetime.now().isoformat(),
                    'stage': 'escalation',
                    'level': level,
                    'authority': authority
                })
                p['escalation_level'] = level
                p['status'] = 'Escalated'
                self.save()
                return True
        return False
    
    def get_lifecycle(self, pothole_id):
        """Get complete lifecycle for a pothole"""
        for p in self.data:
            if p.get('id') == pothole_id or p.get('pothole_id') == pothole_id:
                return {
                    'pothole_id': p.get('pothole_id'),
                    'detected': p.get('timestamp'),
                    'complaint_filed': p.get('complaint_timestamp'),
                    'complaint_id': p.get('complaint_id'),
                    'lifecycle': p.get('lifecycle', []),
                    'status': p.get('status'),
                    'escalation_level': p.get('escalation_level', 0),
                    'highway': p.get('highway'),
                    'km': p.get('km'),
                    'district': p.get('district'),
                    'severity': p.get('severity'),
                    'risk_score': p.get('risk_score')
                }
        return None
    
    def get_all(self, filters=None):
        """Get all potholes with optional filters"""
        if not filters:
            return self.data
        
        filtered = []
        for p in self.data:
            match = True
            for key, value in filters.items():
                if key == 'severity' and p.get('severity') != value:
                    match = False
                    break
                elif key == 'highway' and p.get('highway') != value:
                    match = False
                    break
                elif key == 'status' and p.get('status') != value:
                    match = False
                    break
            if match:
                filtered.append(p)
        return filtered
    
    def get_by_id(self, pothole_id):
        """Get pothole by ID"""
        for p in self.data:
            if p.get('id') == pothole_id or p.get('pothole_id') == pothole_id:
                return p
        return None
    
    def update_status(self, pothole_id, status):
        """Update pothole status"""
        for p in self.data:
            if p.get('id') == pothole_id or p.get('pothole_id') == pothole_id:
                p['status'] = status
                p['updated_at'] = datetime.now().isoformat()
                
                # Add to lifecycle
                if 'lifecycle' not in p:
                    p['lifecycle'] = []
                p['lifecycle'].append({
                    'date': datetime.now().isoformat(),
                    'stage': 'status_update',
                    'status': status
                })
                
                self.save()
                return True
        return False
    
    def get_stats(self):
        """Get comprehensive statistics"""
        stats = {
            'total': len(self.data),
            'high': 0,
            'medium': 0,
            'low': 0,
            'pending': 0,
            'complaint_filed': 0,
            'resolved': 0,
            'escalated': 0,
            'verification_failed': 0,
            'by_highway': {},
            'by_district': {},
            'avg_risk': 0,
            'total_risk': 0
        }
        
        total_risk = 0
        for p in self.data:
            # Severity counts
            sev = p.get('severity', 'Low')
            if sev == 'High':
                stats['high'] += 1
            elif sev == 'Medium':
                stats['medium'] += 1
            else:
                stats['low'] += 1
            
            # Status counts
            status = p.get('status', 'Pending')
            if status == 'Pending':
                stats['pending'] += 1
            elif status == 'Complaint Filed':
                stats['complaint_filed'] += 1
            elif status == 'Resolved':
                stats['resolved'] += 1
            elif status == 'Escalated':
                stats['escalated'] += 1
            elif status == 'Verification Failed':
                stats['verification_failed'] += 1
            
            # Highway counts
            hw = p.get('highway', 'Unknown')
            stats['by_highway'][hw] = stats['by_highway'].get(hw, 0) + 1
            
            # District counts
            dist = p.get('district', 'Unknown')
            stats['by_district'][dist] = stats['by_district'].get(dist, 0) + 1
            
            # Risk sum
            total_risk += p.get('risk_score', 5)
        
        stats['avg_risk'] = round(total_risk / max(len(self.data), 1), 1)
        
        return stats
    
    def get_resolution_rate(self):
        """Calculate resolution rate"""
        if not self.data:
            return 0
        resolved = len([p for p in self.data if p.get('status') == 'Resolved'])
        return round((resolved / len(self.data)) * 100, 1)
    
    def get_heatmap_data(self):
        """Get data for heatmap visualization"""
        heatmap = []
        for p in self.data:
            heatmap.append({
                'lat': p.get('latitude', 21.25),
                'lng': p.get('longitude', 81.63),
                'weight': p.get('risk_score', 5) / 10,
                'severity': p.get('severity', 'Low'),
                'id': p.get('pothole_id'),
                'status': p.get('status', 'Pending')
            })
        return heatmap
    
    def clear(self):
        """Clear all data"""
        self.data = []
        self.complaints = []
        self.save()
        self.save_complaints()
        print("🗑️ Database cleared")