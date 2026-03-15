# app.py
from flask import Flask, render_template, jsonify, request, send_file
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import os
from datetime import datetime
import random
import threading
import time
import glob
import uuid
import pandas as pd

from detector import PotholeDetector
from geo import GeoLocator
from severity import SeverityAnalyzer
from complaint import ComplaintSystem
from database import Database
from map_engine import MapEngine
from verification import VerificationSystem

app = Flask(__name__)
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# Initialize components
detector = PotholeDetector()
geo = GeoLocator()
severity = SeverityAnalyzer()
complaint = ComplaintSystem()
db = Database()
map_engine = MapEngine()
verification = VerificationSystem(detector, db, complaint)

# Track real-time simulation
realtime_active = False
realtime_thread = None

# Ensure folders exist
os.makedirs('uploads', exist_ok=True)
os.makedirs('results', exist_ok=True)
os.makedirs('test_images', exist_ok=True)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_file(os.path.join('uploads', filename))

@app.route('/results/<filename>')
def result_file(filename):
    return send_file(os.path.join('results', filename))

# ==================== MAP ENDPOINT ====================
@app.route('/api/map')
def get_map():
    """Generate Folium map HTML"""
    layer = request.args.get('layer', 'satellite')
    show_heatmap = request.args.get('heatmap', 'false').lower() == 'true'
    
    potholes = db.get_all()
    df = pd.DataFrame(potholes) if potholes else pd.DataFrame()
    
    map_html = map_engine.get_map_html(df, layer, show_heatmap)
    return jsonify({'html': map_html})

# ==================== DEMO DETECTION ====================
@app.route('/api/detect', methods=['POST'])
def detect():
    """Handle image/video upload and detection"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    filename = file.filename.lower()
    is_video = filename.endswith(('.mp4', '.avi', '.mov', '.mkv', '.webm'))
    is_image = filename.endswith(('.jpg', '.jpeg', '.png', '.gif', '.bmp'))
    
    if not is_video and not is_image:
        return jsonify({'error': 'Unsupported file type. Please upload image or video.'}), 400
    
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    file_path = f"uploads/{timestamp}_{file.filename}"
    file.save(file_path)
    
    try:
        if is_video:
            output_path = detector.detect_video(file_path)
            return jsonify({
                'success': True,
                'type': 'video',
                'output_path': output_path,
                'message': 'Video processed successfully'
            })
        else:
            output_path, detections = detector.detect_image(file_path)
            
            results = []
            for i, d in enumerate(detections):
                severity_data = severity.analyze(d)
                results.append({
                    'id': f"DEMO-{timestamp}-{i}",
                    'bbox': d['bbox'],
                    'confidence': round(d['confidence'] * 100, 2),
                    'severity': severity_data['severity'],
                    'risk_score': severity_data['risk_score'],
                    'size': severity_data['size_category']
                })
            
            return jsonify({
                'success': True,
                'type': 'image',
                'detections': results,
                'total': len(results),
                'output_path': output_path,
                'original_path': file_path
            })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ==================== REAL-TIME POTHOLES ====================
@app.route('/api/potholes', methods=['GET'])
def get_potholes():
    """Get all potholes with filters"""
    highway = request.args.get('highway')
    severity = request.args.get('severity')
    status = request.args.get('status')
    
    filters = {}
    if highway:
        filters['highway'] = highway
    if severity:
        filters['severity'] = severity
    if status:
        filters['status'] = status
    
    data = db.get_all(filters)
    
    return jsonify({
        'success': True,
        'total': len(data),
        'potholes': data
    })

@app.route('/api/pothole/<pothole_id>', methods=['GET'])
def get_pothole(pothole_id):
    """Get single pothole by ID"""
    pothole = db.get_by_id(pothole_id)
    if pothole:
        return jsonify({'success': True, 'pothole': pothole})
    return jsonify({'error': 'Pothole not found'}), 404

@app.route('/api/pothole/<pothole_id>/lifecycle', methods=['GET'])
def get_pothole_lifecycle(pothole_id):
    """Get complete lifecycle for a pothole"""
    lifecycle = db.get_lifecycle(pothole_id)
    if lifecycle:
        return jsonify({'success': True, 'lifecycle': lifecycle})
    return jsonify({'error': 'Pothole not found'}), 404

@app.route('/api/pothole/<pothole_id>/status', methods=['POST'])
def update_pothole_status(pothole_id):
    """Update pothole status"""
    data = request.json
    status = data.get('status')
    
    if db.update_status(pothole_id, status):
        socketio.emit('pothole_updated', {
            'id': pothole_id,
            'status': status,
            'timestamp': datetime.now().isoformat()
        })
        return jsonify({'success': True})
    return jsonify({'error': 'Update failed'}), 400

@app.route('/api/pothole/<pothole_id>/complaint', methods=['POST'])
def file_pothole_complaint(pothole_id):
    """File complaint for a pothole"""
    pothole = db.get_by_id(pothole_id)
    if not pothole:
        return jsonify({'error': 'Pothole not found'}), 404
    
    complaint_data = complaint.file_complaint(pothole)
    if complaint_data:
        db.update_status(pothole_id, 'Complaint Filed')
        db.add_complaint(pothole_id, complaint_data)
        
        # Schedule verification after 7 days
        verification.schedule_verification(pothole_id, 7)
        
        socketio.emit('complaint_filed', {
            'id': pothole_id,
            'complaint_id': complaint_data.get('id'),
            'timestamp': datetime.now().isoformat()
        })
        
        return jsonify({'success': True, 'complaint': complaint_data})
    
    return jsonify({'error': 'Complaint failed'}), 500

# ==================== STATISTICS ====================
@app.route('/api/stats', methods=['GET'])
def get_statistics():
    """Get comprehensive statistics"""
    stats = db.get_stats()
    stats['complaints_filed'] = len(complaint.complaints)
    stats['resolution_rate'] = db.get_resolution_rate()
    return jsonify(stats)

@app.route('/api/heatmap', methods=['GET'])
def get_heatmap_data():
    """Get heatmap data for risk visualization"""
    return jsonify(db.get_heatmap_data())

# ==================== REAL-TIME SIMULATION ====================
@app.route('/api/realtime/start', methods=['POST'])
def start_realtime_simulation():
    """Start real-time simulation with REAL pothole detection"""
    global realtime_active, realtime_thread
    
    data = request.json or {}
    highway = data.get('highway', 'NH-30')
    
    if realtime_active:
        return jsonify({'status': 'already_running'})
    
    realtime_active = True
    
    def run_simulation():
        global realtime_active
        
        highway_data = geo.highways[highway]
        total_km = highway_data['length_km']
        
        socketio.emit('simulation_started', {
            'highway': highway,
            'total_km': total_km
        })
        
        test_images = glob.glob("test_images/*.jpg") + glob.glob("test_images/*.png") + glob.glob("test_images/*.jpeg")
        
        for km in range(0, total_km, 5):
            if not realtime_active:
                socketio.emit('simulation_stopped', {'message': 'Stopped by user'})
                break
            
            location = geo.get_location_at_km(highway, km)
            print(f"📍 Checking KM {km}: {location['lat']}, {location['lon']} - {location['district']}")
            
            if test_images:
                img_path = random.choice(test_images)
                output_path, detections = detector.detect_image(img_path)
                
                if len(detections) > 0:
                    print(f"✅ REAL Pothole detected at KM {km}! Found {len(detections)} potholes")
                    
                    for i, d in enumerate(detections):
                        severity_data = severity.analyze(d)
                        
                        pothole_id = f"PTH-{datetime.now().strftime('%Y%m%d%H%M%S')}-{km}-{i}"
                        
                        pothole = {
                            'id': pothole_id,
                            'pothole_id': pothole_id,
                            'timestamp': datetime.now().isoformat(),
                            'latitude': location['lat'],
                            'longitude': location['lon'],
                            'highway': highway,
                            'district': location['district'],
                            'km': km,
                            'landmark': location['landmark'],
                            'severity': severity_data['severity'],
                            'risk_score': severity_data['risk_score'],
                            'size_category': severity_data['size_category'],
                            'water_detected': severity_data.get('water_detected', False),
                            'confidence': round(d['confidence'] * 100, 2),
                            'status': 'Pending',
                            'detection_image': output_path
                        }
                        
                        if severity_data['severity'] == 'High':
                            complaint_data = complaint.file_complaint(pothole)
                            if complaint_data:
                                pothole['complaint_id'] = complaint_data.get('id')
                                pothole['complaint_status'] = 'filed'
                                pothole['status'] = 'Complaint Filed'
                                
                                # Schedule verification after 7 days
                                verification.schedule_verification(pothole_id, 7)
                        
                        db.add_pothole(pothole)
                        socketio.emit('new_pothole', pothole)
                else:
                    print(f"📍 KM {km}: No potholes detected")
            
            if km % 10 == 0:
                socketio.emit('simulation_progress', {
                    'current_km': km,
                    'total_km': total_km,
                    'percent': round((km / total_km) * 100, 1)
                })
            
            time.sleep(3)
        
        realtime_active = False
        socketio.emit('simulation_completed', {'message': 'Simulation completed'})
    
    realtime_thread = threading.Thread(target=run_simulation)
    realtime_thread.daemon = True
    realtime_thread.start()
    
    return jsonify({'status': 'started', 'highway': highway})

@app.route('/api/realtime/stop', methods=['POST'])
def stop_realtime_simulation():
    """Stop real-time simulation"""
    global realtime_active
    realtime_active = False
    return jsonify({'status': 'stopped'})

# ==================== VERIFICATION ROUTES ====================
@app.route('/api/verify/schedule/<pothole_id>', methods=['POST'])
def schedule_verification(pothole_id):
    """Schedule verification for a pothole"""
    data = request.json or {}
    days = data.get('days', 7)
    
    result = verification.schedule_verification(pothole_id, days)
    return jsonify({'success': True, 'verification': result})

@app.route('/api/verify/run/<pothole_id>', methods=['POST'])
def run_verification(pothole_id):
    """Run verification for a specific pothole"""
    if 'file' not in request.files:
        return jsonify({'error': 'No image provided'}), 400
    
    file = request.files['file']
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    file_path = f"uploads/verify_{timestamp}_{file.filename}"
    file.save(file_path)
    
    result = verification.verify_repair(pothole_id, file_path)
    
    if 'error' in result:
        return jsonify({'error': result['error']}), 404
    
    # Broadcast update
    socketio.emit('verification_completed', {
        'pothole_id': pothole_id,
        'status': result['status'],
        'timestamp': datetime.now().isoformat()
    })
    
    return jsonify({'success': True, 'result': result})

@app.route('/api/verify/auto', methods=['POST'])
def run_auto_verification():
    """Run automatic verification for all due potholes"""
    results = verification.run_auto_verification()
    return jsonify({
        'success': True,
        'total': len(results),
        'results': results
    })

@app.route('/api/verify/due', methods=['GET'])
def get_due_verifications():
    """Get all due verifications"""
    due = verification.check_due_verifications()
    return jsonify({
        'success': True,
        'total': len(due),
        'due': due
    })

# ==================== COMPLAINT ROUTES ====================
@app.route('/api/complaints/list', methods=['GET'])
def list_all_complaints():
    """Get all complaints"""
    return jsonify(complaint.complaints)

@app.route('/api/complaint/<complaint_id>/status', methods=['GET'])
def get_complaint_status(complaint_id):
    """Check complaint status with simulated portal"""
    print(f"📡 API called: /api/complaint/{complaint_id}/status")
    status = complaint.check_status(complaint_id)
    if status:
        return jsonify(status)
    return jsonify({'error': f'Complaint {complaint_id} not found'}), 404

@app.route('/api/complaint/<complaint_id>/escalate', methods=['POST'])
def escalate_complaint(complaint_id):
    """Escalate complaint"""
    result = complaint.escalate_complaint(complaint_id)
    if result:
        return jsonify(result)
    return jsonify({'error': 'Escalation failed'}), 400

@app.route('/api/complaint/stats', methods=['GET'])
def get_complaint_stats():
    """Get complaint statistics"""
    return jsonify(complaint.get_complaint_stats())

    # app.py mein yeh naye routes add karo

from risk_analyzer import RiskAnalyzer

# Initialize risk analyzer
risk_analyzer = RiskAnalyzer()

@app.route('/api/risk/heatmap', methods=['GET'])
def get_risk_heatmap():
    """Get enhanced risk heatmap data"""
    potholes = db.get_all()
    risk_data = risk_analyzer.generate_risk_heatmap_data(potholes)
    return jsonify({
        'success': True,
        'total': len(risk_data),
        'data': risk_data
    })

@app.route('/api/risk/summary', methods=['GET'])
def get_risk_summary():
    """Get risk summary by highway"""
    potholes = db.get_all()
    summary = risk_analyzer.get_highway_risk_summary(potholes)
    return jsonify({
        'success': True,
        'summary': summary
    })

@app.route('/api/risk/map', methods=['GET'])
def get_risk_map():
    """Generate risk-based map with custom colors"""
    layer = request.args.get('layer', 'satellite')
    
    potholes = db.get_all()
    
    if not potholes:
        return jsonify({'html': '<div style="text-align:center; padding:200px;">No data</div>'})
    
    # Get risk data
    risk_data = risk_analyzer.generate_risk_heatmap_data(potholes)
    
    # Create map with risk-based markers
    import folium
    from folium.plugins import HeatMap
    
    # Center on Chhattisgarh
    m = folium.Map(location=[21.25, 81.63], zoom_start=8)
    
    # Add tile layer
    if layer == 'satellite':
        folium.TileLayer(
            tiles='https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}',
            attr='Google',
            name='Google Satellite'
        ).add_to(m)
    elif layer == 'normal':
        folium.TileLayer('OpenStreetMap').add_to(m)
    else:
        folium.TileLayer('OpenStreetMap').add_to(m)
    
    # Add risk-based markers
    for item in risk_data:
        popup_html = f"""
        <div style="font-family: Arial; width: 200px;">
            <h4 style="margin:0 0 5px;">{item['pothole_id']}</h4>
            <p><b>Risk Level:</b> <span style="color:{item['risk_color']};">{item['risk_label']}</span></p>
            <p><b>Risk Score:</b> {item['risk_score']}/10</p>
            <p><b>Severity:</b> {item['severity']}</p>
            <p><b>Location:</b> {item['highway']} KM {item['km']}</p>
        </div>
        """
        
        folium.CircleMarker(
            [item['lat'], item['lng']],
            radius=8,
            color=item['risk_color'],
            fill=True,
            fillColor=item['risk_color'],
            fillOpacity=0.7,
            popup=folium.Popup(popup_html, max_width=250)
        ).add_to(m)
    
    # Add heatmap layer
    heat_data = [[item['lat'], item['lng'], item['weight']] for item in risk_data]
    HeatMap(heat_data, radius=15, blur=10).add_to(m)
    
    folium.LayerControl().add_to(m)
    
    return jsonify({'html': m._repr_html_()})

    # app.py mein yeh naya route add karo

# app.py - Add this new route anywhere (preferably near other /api/detect routes)

@app.route('/api/detect/video-stream', methods=['POST'])
def detect_video_stream():
    """Process video and return frames for streaming"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    video_path = f"uploads/{timestamp}_{file.filename}"
    file.save(video_path)
    
    try:
        # Process video frame by frame (Streamlit style)
        frame_paths, total_frames, fps = detector.process_video_stream(video_path)
        
        return jsonify({
            'success': True,
            'type': 'video_stream',
            'total_frames': total_frames,
            'fps': fps,
            'frame_paths': frame_paths
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== RESET ====================
@app.route('/api/reset', methods=['POST'])
def reset_all_data():
    """Reset all data"""
    db.clear()
    global complaint
    complaint = ComplaintSystem()
    global realtime_active
    realtime_active = False
    return jsonify({'success': True, 'message': 'All data reset'})

# WebSocket events
@socketio.on('connect')
def handle_connect():
    print('Client connected')
    emit('connected', {'data': 'Connected to server'})

if __name__ == '__main__':
    print("=" * 50)
    print("🚀  Road AI Server Starting...")
    print("📍 Real-time Monitoring: Chhattisgarh Highways")
    print("🎯 Demo Mode: Test images/videos in 'test_images' folder")
    print("📊 Dashboard: http://localhost:5000")
    print("🗺️ Map Engine: Folium with Satellite/Normal/Terrain views")
    print("🔄 Real-time simulation with ACTUAL YOLO detection")
    print("📝 Complaint System: Auto-filing for High severity potholes")
    print("📋 Lifecycle Tracking: Complete pothole history")
    print("🔄 Loop Closure: Auto-verification after 7 days")
    print("=" * 50)
    socketio.run(app, debug=True, port=5000)