"""Symboles et trajectoires du dernier relevé."""
import math
import re
from datetime import datetime
from zoneinfo import ZoneInfo
import folium

PARIS = ZoneInfo("Europe/Paris")
BANDS = [
    (1500, "#047857", "< 1 500 m"),
    (4000, "#0369a1", "1 500 à 3 999 m"),
    (8000, "#6d28d9", "4 000 à 7 999 m"),
    (math.inf, "#a21caf", "8 000 m et plus"),
    (None, "#475569", "Inconnue"),
]


def direction(track, path):
    if track is not None:
        return track, "Route au sol"
    if len(path) >= 2 and path[-1] != path[-2]:
        (a, x), (b, y) = path[-2:]
        return math.degrees(math.atan2((y-x)*math.cos(math.radians(a)), b-a)) % 360, "Route estimée"
    return None, "Route inconnue"


def draw_plane(m, r, path):
    alt = r["altitude"]
    color = next(c for limit,c,_ in BANDS if limit is None or (alt is not None and alt < limit))
    angle, route = direction(r["degrees"], path)
    if len(path) > 1:
        folium.PolyLine(path, color=color, weight=3, opacity=.8, dash_array="6 5",
                        tooltip="Positions successives du passage").add_to(m)
    if angle is None:
        shape = '<circle cx="18" cy="18" r="8"/>'
    else:
        route += f" · {round(angle)%360}°"
        shape = f"""<path transform="rotate({angle} 18 18)"
            d="M18 1 Q21 2 21 8 L21 13 34 21 34 24 21 20 20 28 25 32 25 34 18 32 11 34 11 32 16 28 15 20 2 24 2 21 15 13 15 8 Q15 2 18 1Z"/>"""
    svg = f"""<svg width="36" height="36" viewBox="0 0 36 36" fill="{color}" stroke="white"
        stroke-width="1.5" stroke-linejoin="round" style="filter:drop-shadow(0 1px 2px #33415588)">{shape}</svg>"""
    icon = folium.DivIcon(html=svg, class_name="flight", icon_size=(36,36), icon_anchor=(18,18))
    name = re.sub("[^A-Za-z0-9 -]", "", r["callsign"])
    code = re.sub("[^A-Za-z0-9]", "", r["icao"]).upper()
    height = "inconnue" if alt is None else f"{alt:.0f} m"
    speed = "inconnue" if r["speed"] is None else f"{r['speed']*3.6:.0f} km/h"
    stamp = datetime.fromtimestamp(r["stamp"], PARIS)
    popup = f"""<div style="width:210px;line-height:1.75">
    <strong style="color:{color};font-size:17px">{name}</strong> · ICAO {code}<br>
    Distance · {r['distance']:.2f} km<br>Altitude barométrique · {height}<br>
    Vitesse au sol · {speed}<br>{route}<br>
    Position à {stamp:%H:%M:%S} · Paris<br>{len(path)} position(s) sur ce passage</div>"""
    folium.Marker([r["lat"],r["lon"]], icon=icon, tooltip=f"{name} · {height}",
                  popup=folium.Popup(popup,max_width=260)).add_to(m)
