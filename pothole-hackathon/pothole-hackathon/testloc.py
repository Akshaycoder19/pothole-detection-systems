# test.py
from geo import GeoLocator

geo = GeoLocator()
print("=" * 50)
print("NH-30 Highway Coordinates")
print("=" * 50)

for km in [0, 20, 40, 60, 80, 100, 112]:
    loc = geo.get_location_at_km('NH-30', km)
    print(f"KM {km:3d}: {loc['lat']}, {loc['lon']} - {loc['district']}")

print("\n" + "=" * 50)
print("NH-53 Highway Coordinates")
print("=" * 50)

for km in [0, 10, 20, 30, 40, 50, 58]:
    loc = geo.get_location_at_km('NH-53', km)
    print(f"KM {km:3d}: {loc['lat']}, {loc['lon']} - {loc['district']}")