# check_complaints.py
from complaint import ComplaintSystem

c = ComplaintSystem()
print("=" * 50)
print("COMPLAINTS DATABASE CHECK")
print("=" * 50)
print(f"Total complaints: {len(c.complaints)}")
print("-" * 50)

if len(c.complaints) == 0:
    print("❌ No complaints found in database!")
    print("   Run real-time simulation first to generate complaints.")
else:
    for i, comp in enumerate(c.complaints):
        # Safe way to get status
        status = comp.get('current_status', 'filed')
        if status == 'unknown':
            # Fix the status
            comp['current_status'] = 'filed'
            status = 'filed'
        
        print(f"{i+1}. ID: {comp['id']}")
        print(f"   Pothole: {comp['pothole_id']}")
        print(f"   Status: {status}")
        print(f"   Portal: {comp.get('portal', 'unknown')}")
        print(f"   Created: {comp.get('timestamp', 'unknown')[:16]}")
        print()

    # Save fixed complaints back to file
    c._save_log()
    print("✅ Fixed complaint statuses and saved to file")

print("=" * 50)