from contextlib import closing
from datetime import datetime
import time
from collector import connect, INTERVAL, LAT_HOME, LON_HOME
import folium
import pandas as pd
import plotly.express as px


from dash import Dash, html, dcc, dash_table, State, no_update
from symbols import draw_plane, BANDS, PARIS
from dash.dependencies import Input, Output
import dash_bootstrap_components as dbc

# ============================================================
# CONFIG
# ============================================================


RAYON_KM_DEFAULT = 50

def load_history():
    with closing(connect()) as db:
        df = pd.read_sql('''SELECT *,last_seen-first_seen AS duration_seconds
                          FROM passages ORDER BY first_seen DESC LIMIT 2000''', db)
    for col in ("first_seen","last_seen"):
        df[col] = pd.to_datetime(df[col], unit="s", utc=True).dt.tz_convert("Europe/Paris")
    return df


app = Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP]
)

# ============================================================
# LAYOUT
# ============================================================

app.layout = dbc.Container([

    html.H2("Radar aérien Cabriès"),
    html.Div(id="countdown", className="text-primary fw-semibold mb-2"),
    dcc.Store(id="snapshot"),
    dcc.Interval(id="clock", interval=1000),

    dcc.Tabs([

        # ====================================================
        # ONGLET TEMPS REEL
        # ====================================================

        dcc.Tab(
            label="Dernier relevé",
            children=[

                html.Br(),

                dbc.Row([

                    dbc.Col([

                        html.Label("Rayon (km)"),

                        dcc.Slider(
                            id="rayon-slider",
                            min=5,
                            max=50,
                            step=5,
                            value=RAYON_KM_DEFAULT,
                            marks={
                                i: str(i)
                                for i in range(5, 55, 5)
                            }
                        ),

                        html.Br(),

                        html.Div(id="info-compteur"),
                        html.Div("Altitude barométrique", className="fw-semibold mt-3"),
                        html.Div([html.Span("● "+label,style={"color":color,"marginRight":"14px",
                            "whiteSpace":"nowrap"}) for _,color,label in BANDS]),
                        html.Small("Point sans direction connue · Pointillés entre les positions du passage"),

                        html.Br(),

                        dash_table.DataTable(
                            id="table-avions",

                            columns=[
                                {"name": "Vol", "id": "callsign"},
                                {"name": "Distance (km)", "id": "distance"},
                                {"name": "Altitude (m)", "id": "altitude"},
                                {"name": "Vitesse (km/h)", "id": "kmh"},
                            ],

                            page_size=10,
                            sort_action="native"
                        )

                    ], md=4),

                    dbc.Col([

                        html.Iframe(
                            id="map-frame",
                            srcDoc="",
                            style={
                                "width": "100%",
                                "height": "700px",
                                "border": "none"
                            }
                        )

                    ], md=8)

                ])

            ]
        ),

        # ====================================================
        # ONGLET HISTORIQUE
        # ====================================================

        dcc.Tab(
            label="Historique · 50 km · 2 000 derniers passages",
            children=[
                dcc.RadioItems(id="period", options={24:"24 h",168:"7 jours",0:"Tout"},
                               value=0, inline=True, labelStyle={"marginRight":"20px","padding":"12px"}),
                html.Div(id="summary", className="alert alert-light fw-semibold"),

                html.Br(),

                dbc.Row([

                    dbc.Col(
                        dcc.Graph(
                            id="graph-passages-heure"
                        ),
                        md=6
                    ),

                    dbc.Col(
                        dcc.Graph(
                            id="graph-distance"
                        ),
                        md=6
                    )

                ]),

                html.Br(),

                dash_table.DataTable(

                    id="table-historique",

                    columns=[
                        {"name": "Vol", "id": "callsign"},
                        {"name": "ICAO24", "id": "icao"},
                        {"name": "Début", "id": "first_seen"},
                        {"name": "Fin", "id": "last_seen"},
                        {"name": "Distance min (km)", "id": "min_distance"},
                        {"name": "Altitude max (m)", "id": "max_altitude"},
                        {"name": "Vitesse max (km/h)", "id": "max_kmh"},
                        {"name": "Durée (s)", "id": "duration_seconds"},
                    ],

                    page_size=20,
                    sort_action="native",
                    filter_action="native",

                    style_table={
                        "overflowX": "auto"
                    }
                )

            ]
        )

    ]),

    dcc.Interval(
        id="interval-update",
        interval=5 * 1000,
        n_intervals=0
    )

], fluid=True)

# ============================================================
# CALLBACK TEMPS REEL
# ============================================================

@app.callback(Output("snapshot","data"), Input("interval-update","n_intervals"),
              State("snapshot","data"))
def poll(_, previous):
    with closing(connect()) as db:
        state = dict(db.execute("""SELECT success,error,due FROM status
                                  LEFT JOIN schedule USING(id)""").fetchone())
    state["stale"] = bool(state["success"] and time.time()-state["success"] > INTERVAL+60)
    return no_update if state == previous else state


app.clientside_callback("""
function(_, state) {
    if (!state || !state.due) return "En attente du collecteur";
    const s = Math.ceil(state.due - Date.now()/1000);
    if (s < -30) return "Relevé en retard · vérifier le collecteur";
    if (s <= 0) return "En attente du prochain relevé…";
    return (state.error ? "Nouvel essai dans " : "Prochain relevé OpenSky dans ")
        + Math.floor(s/60) + " min " + String(s%60).padStart(2,"0") + " s";
}
""", Output("countdown","children"), Input("clock","n_intervals"), Input("snapshot","data"))


@app.callback(
    [
        Output("info-compteur", "children"),
        Output("table-avions", "data"),
        Output("map-frame", "srcDoc")
    ],
    [
        Input("snapshot", "data"),
        Input("rayon-slider", "value")
    ]
)
def update_data(_, rayon_km):

    with closing(connect()) as db:
        db.execute("BEGIN")
        last, error = db.execute("SELECT success,error FROM status").fetchone()
        rows = [dict(r) for r in db.execute("""SELECT p.*,t.degrees,coalesce(nullif(v.callsign,''),p.icao) callsign
            FROM current c JOIN positions p USING(icao,stamp) JOIN passages v ON v.id=p.passage
            LEFT JOIN tracks t ON t.icao=p.icao AND t.stamp=p.stamp
            ORDER BY distance""")]
        paths = {r["passage"]: [tuple(point) for point in db.execute(
            "SELECT lat,lon FROM positions WHERE passage=? ORDER BY stamp",(r["passage"],))]
            for r in rows if r["distance"] <= rayon_km}
    total = len(rows)
    rows = [r for r in rows if r["distance"] <= rayon_km]
    m = folium.Map(location=[LAT_HOME,LON_HOME],zoom_start=11)
    folium.Marker(
        [LAT_HOME, LON_HOME],
        tooltip="Domicile",
        icon=folium.Icon(color="red", icon="home", prefix="fa"),
    ).add_to(m)
    for km in sorted({5,10,20,30,50,rayon_km}):
        if km > rayon_km:
            continue
        circle = folium.Circle([LAT_HOME,LON_HOME], radius=1000*km,
            color="#26557b", weight=2 if km==rayon_km else 1, opacity=.65,
            tooltip=f"{km} km").add_to(m)
        folium.Marker([LAT_HOME+km/111.195,LON_HOME],interactive=False,
            icon=folium.DivIcon(icon_size=(52,18),icon_anchor=(26,9),class_name="range",
            html=f'<div style="background:#ffffffdd;text-align:center;border-radius:8px;color:#234563">{km} km</div>')).add_to(m)
    for r in rows:
        r["distance"] = round(r["distance"],2)
        r["kmh"] = None if r["speed"] is None else round(r["speed"]*3.6)
        draw_plane(m,r,paths[r["passage"]])
    if last:
        label = f"{len(rows)} avion(s) à moins de {rayon_km} km sur {total} dans les 50 km · relevé du {datetime.fromtimestamp(last,PARIS):%d/%m %H:%M:%S}"
        if time.time()-last > INTERVAL+60:
            label = "Données anciennes — " + label
    else:
        label = "En attente du premier relevé"
    # Leaflet connaît les limites du cercle une fois celui-ci ajouté à la carte.
    m.get_root().render()
    m.get_root().script.add_child(folium.Element(f"""
    (() => {{
        const map = {m.get_name()}, circle = {circle.get_name()};
        const key = 'aviation.radar.view', radius = circle.getRadius();
        let view;
        try {{ view = JSON.parse(sessionStorage.getItem(key)); }} catch (e) {{}}
        if (view && view.radius === radius) {{
            map.setView(view.center, view.zoom, {{animate:false}});
        }} else {{
            map.fitBounds(circle.getBounds(), {{padding:[12,12], animate:false}});
        }}
        function saveView() {{
            const center = map.getCenter(), zoom = map.getZoom();
            try {{ sessionStorage.setItem(key, JSON.stringify({{radius,center,zoom}})); }} catch (e) {{}}
        }}
        saveView();
        map.on('moveend', saveView);
    }})();
    """))
    return ((error+" — " if error else "")+label,rows,m.get_root().render())


# CALLBACK HISTORIQUE
# ============================================================

@app.callback(
    [
        Output("graph-passages-heure", "figure"),
        Output("graph-distance", "figure"),
        Output("table-historique", "data"),
        Output("summary", "children")
    ],
    Input("snapshot", "data"), Input("period","value")
)
def update_history(_, hours=0):

    df = load_history()

    if hours:
        df = df[df.first_seen >= pd.Timestamp.now(tz=PARIS)-pd.Timedelta(hours=hours)].copy()
    if df.empty:
        return {}, {}, [], "Aucun passage sur cette période"
    counts = df.first_seen.dt.hour.value_counts().reindex(range(24),fill_value=0)
    fig1 = px.bar(x=counts.index,y=counts.values,title="Débuts de passage par heure · Paris",
                  labels={"x":"Heure","y":"Passages"},color_discrete_sequence=["#0369a1"])
    fig1.update_xaxes(dtick=2)
    fig2 = px.histogram(df,x="min_distance",title="Distance minimale observée",
                        labels={"min_distance":"Distance (km)"},color_discrete_sequence=["#047857"])
    fig2.update_traces(xbins=dict(start=0,end=50,size=5))
    fig2.update_yaxes(title="Passages")
    summary = (f"{len(df)} passages · {df.icao.nunique()} appareils distincts · "
               f"{(df.min_distance <= 5).sum()} passages à 5 km ou moins · "
               f"Plus proche à {df.min_distance.min():.2f} km")
    df["min_distance"] = df.min_distance.round(2)
    df["max_kmh"] = (pd.to_numeric(df.max_speed)*3.6).round()
    for col in ("first_seen","last_seen"):
        df[col] = df[col].dt.strftime("%Y-%m-%d %H:%M:%S")
    return fig1, fig2, df.to_dict("records"), summary

# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    app.run(
        debug=False,
        port=8050
    )
