# complaint.py
import json
import time
import random
from datetime import datetime, timedelta
import os

class ComplaintSystem:
    def __init__(self):
        self.complaints = []
        self.log_file = 'complaints.json'
        self.portals = ['CPGRAMS (Central)', 'CG State Grievance', 'NHAI Portal']
        self.load_log()
        
    def load_log(self):
        if os.path.exists(self.log_file):
            with open(self.log_file, 'r') as f:
                self.complaints = json.load(f)
    
    def file_complaint(self, pothole):
        """
        Simulate API-based complaint filing
        Only for High severity potholes
        """
        if pothole['severity'] != 'High':
            return None  # Only High severity auto-file
        
        # Select portal based on highway type
        if 'NH' in pothole['highway']:
            portal = random.choice(['CPGRAMS (Central)', 'NHAI Portal'])
        else:
            portal = 'CG State Grievance'
        
        # Generate unique complaint ID
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        complaint_id = f"CMP-{timestamp}-{random.randint(100,999)}"
        reference_no = f"REF-{random.randint(10000, 99999)}"
        
        # Simulate API call
        print(f"📤 Filing complaint to {portal}...")
        time.sleep(1)
        
        # 90% success rate
        if random.random() < 0.9:
            status = 'submitted'
            print(f"✅ Complaint filed! ID: {complaint_id}")
        else:
            status = 'failed'
            print(f"❌ Complaint failed. Retrying...")
            time.sleep(1)
            status = 'submitted'
            complaint_id = f"CMP-{timestamp}-{random.randint(100,999)}"
            reference_no = f"REF-{random.randint(10000, 99999)}"
            print(f"✅ Retry successful! ID: {complaint_id}")
        
        # Create complaint record
        complaint = {
            'id': complaint_id,
            'reference': reference_no,
            'pothole_id': pothole['id'],
            'pothole_location': f"{pothole['highway']} KM {pothole['km']}",
            'district': pothole['district'],
            'timestamp': datetime.now().isoformat(),
            'portal': portal,
            'status': status,
            'current_status': 'filed',
            'message': 'Complaint registered and forwarded to concerned department',
            'days_pending': 0,
            'severity': pothole['severity'],
            'risk_score': pothole['risk_score'],
            'escalation_level': 0,
            'history': [
                {
                    'date': datetime.now().isoformat(),
                    'action': 'filed',
                    'message': f'Complaint filed with {portal}'
                }
            ]
        }
        
        self.complaints.append(complaint)
        self._save_log()
        return complaint
    
    def check_status(self, complaint_id):
        """
        Check complaint status - time based evolution
        """
        print(f"🔍 Looking for complaint: {complaint_id}")
        
        for c in self.complaints:
            if c['id'] == complaint_id or c.get('reference') == complaint_id:
                filed_time = datetime.fromisoformat(c['timestamp'])
                days_passed = (datetime.now() - filed_time).days
                
                # Status evolution based on days
                if days_passed == 0:
                    status = 'filed'
                    message = 'Complaint registered and forwarded to concerned department'
                elif days_passed == 1:
                    status = 'processing'
                    message = 'Under review by PWD officials'
                elif days_passed == 2:
                    status = 'processing'
                    message = 'Site inspection scheduled'
                elif days_passed == 3:
                    # 70% chance resolved
                    if random.random() < 0.7:
                        status = 'resolved'
                        message = 'Pothole repaired. Verification pending.'
                    else:
                        status = 'escalated'
                        message = 'No action taken. Escalated to higher authorities.'
                        c['escalation_level'] = 1
                elif days_passed > 3:
                    status = 'escalated'
                    message = f'Escalated to Level {c.get("escalation_level", 1)}'
                    if c.get('escalation_level', 0) < 3:
                        c['escalation_level'] = c.get('escalation_level', 0) + 1
                else:
                    status = 'filed'
                    message = 'Awaiting processing'
                
                # Update complaint record
                c['current_status'] = status
                c['message'] = message
                c['days_pending'] = days_passed
                
                # Add to history if changed
                if len(c['history']) == 0 or c['history'][-1]['action'] != status:
                    c['history'].append({
                        'date': datetime.now().isoformat(),
                        'action': status,
                        'message': message
                    })
                
                self._save_log()
                
                return {
                    'complaint_id': complaint_id,
                    'status': status,
                    'message': message,
                    'portal': c['portal'],
                    'days_pending': days_passed,
                    'escalation_level': c.get('escalation_level', 0),
                    'filed_date': c['timestamp'][:10],
                    'history': c['history'][-3:]
                }
        
        print(f"❌ Complaint {complaint_id} not found")
        return None
    
    def escalate_complaint(self, complaint_id):
        """Manually escalate complaint"""
        for c in self.complaints:
            if c['id'] == complaint_id:
                c['escalation_level'] = c.get('escalation_level', 0) + 1
                level = c['escalation_level']
                
                authorities = ['Junior Engineer', 'Executive Engineer', 'Superintending Engineer', 'Chief Engineer']
                authority = authorities[min(level-1, 3)]
                
                c['current_status'] = 'escalated'
                c['message'] = f'Escalated to {authority}'
                c['history'].append({
                    'date': datetime.now().isoformat(),
                    'action': 'escalated',
                    'message': f'Escalated to {authority} (Level {level})'
                })
                self._save_log()
                
                return {
                    'complaint_id': complaint_id,
                    'level': level,
                    'authority': authority,
                    'message': f'Complaint escalated to {authority}'
                }
        return None
    
    def _generate_description(self, p):
        water_warning = " WATER DETECTED!" if p.get('water_detected') else ""
        return (f"AI-detected {p['severity']} pothole on {p['highway']} "
                f"KM {p.get('km', 0)}, {p['district']}. Risk: {p['risk_score']}/10.{water_warning}")
    
    def _save_log(self):
        with open(self.log_file, 'w') as f:
            json.dump(self.complaints, f, indent=2)
    
    def get_pending_complaints(self):
        return [c for c in self.complaints if c['current_status'] in ['filed', 'processing']]
    
    def get_escalated_complaints(self):
        return [c for c in self.complaints if c['current_status'] == 'escalated']
    
    def get_complaint_stats(self):
        stats = {
            'total': len(self.complaints),
            'filed': len([c for c in self.complaints if c['current_status'] == 'filed']),
            'processing': len([c for c in self.complaints if c['current_status'] == 'processing']),
            'resolved': len([c for c in self.complaints if c['current_status'] == 'resolved']),
            'escalated': len([c for c in self.complaints if c['current_status'] == 'escalated'])
        }
        return stats