import math
import requests
import folium
from datetime import datetime
from io import BytesIO

from dash import Dash, html, dcc, dash_table, Output, Input
import dash_bootstrap_components as dbc

LAT_HOME = 43.45
LON_HOME = 5.38
RAYON_KM_DEFAULT = 20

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

def build_map(states, rayon_km):
    m = folium.Map(location=[LAT_HOME, LON_HOME], zoom_start=11)

    folium.Marker(
        [LAT_HOME, LON_HOME],
        popup="Chez toi",
        icon=folium.Icon(color="red")
    ).add_to(m)

    for s in states:
        lat, lon = s[6], s[5]
        if lat is None or lon is None:
            continue

        d = distance_km(LAT_HOME, LON_HOME, lat, lon)
        if d <= rayon_km:
            folium.Marker(
                [lat, lon],
                popup=f"{s[1]}<br>{d:.1f} km<br>Alt: {s[7]} m<br>Vitesse: {s[9]} m/s",
                icon=folium.Icon(color="blue")
            ).add_to(m)

    return m._repr_html_()

app = Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])

app.layout = dbc.Container([
    html.H2("Trafic aérien autour de Cabriès"),
    html.Div(f"Position: {LAT_HOME}, {LON_HOME}"),

    dbc.Row([
        dbc.Col([
            html.Label("Rayon (km)"),
            dcc.Slider(
                id="rayon-slider",
                min=5,
                max=50,
                step=5,
                value=RAYON_KM_DEFAULT,
                marks={i: str(i) for i in range(5, 55, 5)}
            ),
            html.Br(),
            html.Div(id="info-compteur"),
            html.Br(),
            dash_table.DataTable(
                id="table-avions",
                columns=[
                    {"name": "Appel", "id": "callsign"},
                    {"name": "Distance (km)", "id": "distance"},
                    {"name": "Altitude (m)", "id": "altitude"},
                    {"name": "Vitesse (m/s)", "id": "speed"},
                ],
                page_size=10
            )
        ], md=4),

        dbc.Col([
            html.Iframe(
                id="map-frame",
                srcDoc="",
                style={"width": "100%", "height": "600px", "border": "none"}
            )
        ], md=8)
    ]),

    dcc.Interval(
        id="interval-update",
        interval=30 * 1000,  # 30 s
        n_intervals=0
    )
], fluid=True)

@app.callback(
    [Output("info-compteur", "children"),
     Output("table-avions", "data"),
     Output("map-frame", "srcDoc")],
    [Input("interval-update", "n_intervals"),
     Input("rayon-slider", "value")]
)
def update_data(n, rayon_km):
    states = get_planes()
    rows = []
    for s in states:
        lat, lon = s[6], s[5]
        if lat is None or lon is None:
            continue
        d = distance_km(LAT_HOME, LON_HOME, lat, lon)
        if d <= rayon_km:
            rows.append({
                "callsign": s[1],
                "distance": round(d, 1),
                "altitude": s[7],
                "speed": s[9]
            })

    compteur = f"{len(rows)} avion(s) dans un rayon de {rayon_km} km (mise à jour {datetime.now().strftime('%H:%M:%S')})"
    map_html = build_map(states, rayon_km)

    return compteur, rows, map_html

if __name__ == "__main__":
    app.run(debug=True, port=8050)

