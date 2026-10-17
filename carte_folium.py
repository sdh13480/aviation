import folium
import requests
import math

LAT_HOME = 43.45
LON_HOME = 5.38
RAYON_KM = 20

def distance_km(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    return 2 * R * math.asin(math.sqrt(a))

params = {
    "lamin": LAT_HOME - 0.3,
    "lamax": LAT_HOME + 0.3,
    "lomin": LON_HOME - 0.4,
    "lomax": LON_HOME + 0.4
}

r = requests.get("https://opensky-network.org/api/states/all", params=params)
states = r.json().get("states", [])

m = folium.Map(
    location=[LAT_HOME, LON_HOME],
    zoom_start=11,
    tiles=None
)

folium.TileLayer(
    tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attr="Esri World Imagery",
    name="Satellite"
).add_to(m)


# Maison
folium.Marker(
    [LAT_HOME, LON_HOME],
    popup="Chez toi",
    icon=folium.Icon(color="red")
).add_to(m)

# Avions
for s in states:
    lat, lon = s[6], s[5]
    if lat is None or lon is None:
        continue

    d = distance_km(LAT_HOME, LON_HOME, lat, lon)
    if d <= RAYON_KM:
        folium.Marker(
            [lat, lon],
            popup=f"{s[1]}<br>{d:.1f} km<br>Alt: {s[7]} m<br>Vitesse: {s[9]} m/s",
            icon=folium.Icon(color="blue")
        ).add_to(m)

m.save("avions_cabries.html")
print("Carte générée : avions_cabries.html")
