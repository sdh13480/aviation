import math
import sqlite3
import time
import logging
from pathlib import Path
from datetime import datetime, timezone
import requests

LAT_HOME, LON_HOME = 43.470234, 5.3361025
DB = Path(__file__).with_name("aviation.sqlite3")
INTERVAL = 240
GAP = 2 * INTERVAL + 30


def distance_km(lat1, lon1, lat2, lon2):
    a, b = map(math.radians, (lat1, lat2))
    h = math.sin((b-a)/2)**2 + math.cos(a)*math.cos(b)*math.sin(math.radians(lon2-lon1)/2)**2
    return 12742 * math.asin(math.sqrt(h))


def connect(path=DB):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS status(id INTEGER PRIMARY KEY, success INTEGER, error TEXT);
    INSERT OR IGNORE INTO status VALUES(1,NULL,NULL);
    CREATE TABLE IF NOT EXISTS passages(
        id INTEGER PRIMARY KEY, icao TEXT, callsign TEXT, first_seen INTEGER,
        last_seen INTEGER, min_distance REAL, max_altitude REAL, max_speed REAL);
    CREATE INDEX IF NOT EXISTS aircraft_time ON passages(icao,last_seen);
    CREATE TABLE IF NOT EXISTS positions(
        icao TEXT, stamp INTEGER, passage INTEGER REFERENCES passages(id),
        lat REAL, lon REAL, distance REAL, altitude REAL, speed REAL,
        PRIMARY KEY(icao,stamp));
    CREATE INDEX IF NOT EXISTS by_snapshot ON positions(stamp);
    CREATE TABLE IF NOT EXISTS current(icao TEXT PRIMARY KEY, stamp INTEGER);
    CREATE INDEX IF NOT EXISTS passage_path ON positions(passage,stamp);
    CREATE TABLE IF NOT EXISTS tracks(icao TEXT, stamp INTEGER, degrees REAL,
        PRIMARY KEY(icao,stamp));
    CREATE TABLE IF NOT EXISTS schedule(id INTEGER PRIMARY KEY, due INTEGER);
    """)
    return db


def opensky():
    params = dict(lamin=LAT_HOME-.46, lamax=LAT_HOME+.46,
                  lomin=LON_HOME-.64, lomax=LON_HOME+.64)
    r = requests.get("https://opensky-network.org/api/states/all", params=params, timeout=15)
    r.raise_for_status()
    data = r.json()
    planes = []
    for s in data["states"] or []:
        if s[8] or None in (s[0], s[3], s[5], s[6]) or data["time"]-s[3] > 60:
            continue
        planes.append((s[0], (s[1] or "").strip(), s[3], s[6], s[5], s[7], s[9],
                       s[10] if len(s)>10 else None))
    return planes


def record(db, planes, now):
    with db:
        db.execute("DELETE FROM current")
        for code, name, stamp, lat, lon, alt, speed, *track in planes:
            d = distance_km(LAT_HOME, LON_HOME, lat, lon)
            if d > 50:
                continue
            old = db.execute("SELECT * FROM passages WHERE icao=? ORDER BY last_seen DESC LIMIT 1", (code,)).fetchone()
            if old and stamp < old["last_seen"]:
                continue
            db.execute("INSERT OR REPLACE INTO current VALUES(?,?)", (code, stamp))
            if track and track[0] is not None:
                db.execute("INSERT OR REPLACE INTO tracks VALUES(?,?,?)",
                           (code,stamp,float(track[0]) % 360))
            if old and stamp == old["last_seen"]:
                continue
            if not old or stamp-old["last_seen"] > GAP:
                pid = db.execute("INSERT INTO passages VALUES(NULL,?,?,?,?,?,?,?)",
                                 (code,name,stamp,stamp,d,alt,speed)).lastrowid
            else:
                pid = old["id"]
                def peak(key, value):
                    return max((x for x in (old[key],value) if x is not None), default=None)
                db.execute("""UPDATE passages SET callsign=?,last_seen=?,min_distance=?,
                           max_altitude=?,max_speed=? WHERE id=?""",
                           (name or old["callsign"],stamp,min(d,old["min_distance"]),
                            peak("max_altitude",alt),peak("max_speed",speed),pid))
            db.execute("INSERT INTO positions VALUES(?,?,?,?,?,?,?,?)",
                       (code,stamp,pid,lat,lon,d,alt,speed))
        db.execute("UPDATE status SET success=?, error=NULL", (now,))
        db.execute("INSERT OR REPLACE INTO schedule VALUES(1,?)", (now+INTERVAL,))


def collect(db, source=opensky):
    try:
        record(db, source(), int(time.time()))
    except (requests.RequestException, ValueError, KeyError, TypeError, IndexError) as exc:
        logging.warning("Collecte impossible : %s", exc)
        response = getattr(exc, "response", None)
        limited = response is not None and response.status_code == 429
        delay = INTERVAL
        if limited:
            retry = response.headers.get("X-Rate-Limit-Retry-After-Seconds", "")
            delay = max(INTERVAL,int(retry)) if retry.isdigit() else 3600
        with db:
            db.execute("UPDATE status SET error=?", ("Quota atteint" if limited else "Source indisponible",))
            db.execute("INSERT OR REPLACE INTO schedule VALUES(1,?)", (int(time.time())+delay,))
        return delay
    return INTERVAL


if __name__ == "__main__":
    db = connect()
    while True:
        delay = collect(db)
        print(datetime.now(timezone.utc), "Prochain essai dans", delay, "s", flush=True)
        time.sleep(delay)
