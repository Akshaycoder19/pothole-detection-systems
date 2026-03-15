# verification.py
import cv2
import numpy as np
from datetime import datetime, timedelta
import json
import os
import random

class VerificationSystem:
    def __init__(self, detector, db, complaint_system):
        self.detector = detector
        self.db = db
        self.complaint = complaint_system
        self.schedule_file = 'verification_schedule.json'
        self.load_schedule()
    
    def load_schedule(self):
        """Load verification schedule"""
        if os.path.exists(self.schedule_file):
            with open(self.schedule_file, 'r') as f:
                self.schedule = json.load(f)
        else:
            self.schedule = []
    
    def save_schedule(self):
        """Save verification schedule"""
        with open(self.schedule_file, 'w') as f:
            json.dump(self.schedule, f, indent=2)
    
    def schedule_verification(self, pothole_id, days=7):
        """Schedule verification after complaint"""
        verification = {
            'id': f"VER-{datetime.now().strftime('%Y%m%d%H%M%S')}-{random.randint(100,999)}",
            'pothole_id': pothole_id,
            'scheduled_date': (datetime.now() + timedelta(days=days)).isoformat(),
            'status': 'pending',
            'attempts': 0,
            'created_at': datetime.now().isoformat()
        }
        self.schedule.append(verification)
        self.save_schedule()
        print(f"📅 Verification scheduled for {pothole_id} on {verification['scheduled_date']}")
        return verification
    
    def check_due_verifications(self):
        """Check which verifications are due"""
        now = datetime.now()
        due = []
        for v in self.schedule:
            if v['status'] == 'pending':
                scheduled = datetime.fromisoformat(v['scheduled_date'])
                if now >= scheduled:
                    due.append(v)
        return due
    
    def verify_repair(self, pothole_id, current_image_path):
        """
        Verify if pothole is repaired
        Returns: {'status': 'REPAIRED'/'NOT_REPAIRED', 'details': ...}
        """
        # Get original pothole data
        pothole = self.db.get_by_id(pothole_id)
        if not pothole:
            return {'error': 'Pothole not found'}
        
        # Run detection on current image
        output_path, detections = self.detector.detect_image(current_image_path)
        
        # Check if pothole still exists
        pothole_found = len(detections) > 0
        
        result = {
            'pothole_id': pothole_id,
            'verification_time': datetime.now().isoformat(),
            'potholes_found': len(detections),
            'original_image': pothole.get('detection_image', ''),
            'verification_image': output_path
        }
        
        if not pothole_found:
            # No pothole detected - assume repaired
            result['status'] = 'REPAIRED'
            result['message'] = 'No pothole detected at location. Marking as repaired.'
            
            # Update pothole status
            self.db.update_status(pothole_id, 'Resolved')
            self.db.add_verification(pothole_id, 'REPAIRED', 'Verification confirmed - pothole repaired')
            
        else:
            # Pothole still present
            result['status'] = 'NOT_REPAIRED'
            result['message'] = f'Pothole still present ({len(detections)} detected)'
            
            # Update verification record
            self.db.add_verification(pothole_id, 'NOT_REPAIRED', f'Still present - {len(detections)} potholes')
            
            # Check if escalation needed
            self.check_escalation(pothole_id)
        
        # Update schedule
        self.update_schedule(pothole_id, result['status'])
        
        return result
    
    def check_escalation(self, pothole_id):
        """Check if complaint needs escalation"""
        pothole = self.db.get_by_id(pothole_id)
        if not pothole:
            return
        
        # Count failed verifications
        verifications = [v for v in pothole.get('lifecycle', []) 
                        if v.get('stage') == 'verification' and v.get('status') == 'NOT_REPAIRED']
        
        failed_count = len(verifications)
        
        if failed_count >= 3:
            # Escalate
            level = failed_count - 2  # 3rd fail = level 1, 4th = level 2, etc.
            
            authorities = {
                1: 'Junior Engineer',
                2: 'Executive Engineer',
                3: 'Superintending Engineer',
                4: 'Chief Engineer'
            }
            authority = authorities.get(level, 'Chief Engineer')
            
            # Add escalation to database
            self.db.add_escalation(pothole_id, level, authority)
            
            # Send notification
            print(f"⚠️ ESCALATION: Pothole {pothole_id} escalated to {authority} (Level {level})")
            
            return {
                'pothole_id': pothole_id,
                'level': level,
                'authority': authority,
                'message': f'Escalated to {authority}'
            }
        
        return None
    
    def update_schedule(self, pothole_id, status):
        """Update verification schedule"""
        for v in self.schedule:
            if v['pothole_id'] == pothole_id and v['status'] == 'pending':
                v['status'] = 'completed'
                v['completed_at'] = datetime.now().isoformat()
                v['result'] = status
                
                if status == 'NOT_REPAIRED':
                    # Schedule next verification in 7 days
                    v['attempts'] += 1
                    if v['attempts'] < 5:  # Max 5 attempts
                        new_verification = {
                            'id': f"VER-{datetime.now().strftime('%Y%m%d%H%M%S')}-{random.randint(100,999)}",
                            'pothole_id': pothole_id,
                            'scheduled_date': (datetime.now() + timedelta(days=7)).isoformat(),
                            'status': 'pending',
                            'attempts': v['attempts'],
                            'created_at': datetime.now().isoformat()
                        }
                        self.schedule.append(new_verification)
                        print(f"📅 Re-scheduled verification for {pothole_id} in 7 days")
                
                self.save_schedule()
                break
    
    def run_auto_verification(self, test_images_folder='test_images'):
        """Run automatic verification for all due potholes"""
        due = self.check_due_verifications()
        
        if not due:
            print("✅ No verifications due")
            return []
        
        results = []
        for v in due:
            print(f"\n🔍 Running verification for {v['pothole_id']}")
            
            # Get a random test image (simulating new image from same location)
            import glob
            import random
            images = glob.glob(f"{test_images_folder}/*.jpg") + glob.glob(f"{test_images_folder}/*.png")
            
            if images:
                img_path = random.choice(images)
                result = self.verify_repair(v['pothole_id'], img_path)
                results.append(result)
                
                if result['status'] == 'REPAIRED':
                    print(f"✅ Pothole {v['pothole_id']} REPAIRED!")
                else:
                    print(f"⚠️ Pothole {v['pothole_id']} NOT REPAIRED")
            else:
                print(f"❌ No test images found for verification")
        
        return results