import requests
import math
from datetime import datetime

# Position Cabriès
LAT_HOME = 43.45
LON_HOME = 5.38
RAYON_KM = 20

def distance_km(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    return 2 * R * math.asin(math.sqrt(a))

def get_planes():
    params = {
        "lamin": LAT_HOME - 0.3,
        "lamax": LAT_HOME + 0.3,
        "lomin": LON_HOME - 0.4,
        "lomax": LON_HOME + 0.4
    }

    r = requests.get("https://opensky-network.org/api/states/all", params=params)
    return r.json().get("states", [])

planes = get_planes()
print("---- Avions dans un rayon de", RAYON_KM, "km ----")

for p in planes:
    callsign = p[1]
    lon = p[5]
    lat = p[6]
    alt = p[7]
    speed = p[9]*3600/1000

    if lat is None or lon is None:
        continue

    d = distance_km(LAT_HOME, LON_HOME, lat, lon)
    if d <= RAYON_KM:
        print(f"{callsign} | {d:.1f} km | Alt: {alt} m | Vitesse: {speed} km/h")
