import unittest
from unittest.mock import patch, Mock
import tempfile
from pathlib import Path
import collector as c
import radar

class TestRadar(unittest.TestCase):
    def test_map_and_retry(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"test.db"
            db = c.connect(path)
            try:
                for t in (100,340):
                    c.record(db,[("abc","TEST",t,c.LAT_HOME+.1,c.LON_HOME+t/10000,3000,120,90)],t)
                with patch.object(radar,"connect",lambda:c.connect(path)):
                    _,rows,page = radar.update_data(0,50)
                    self.assertEqual(rows[0]["kmh"],432)
                    self.assertEqual(page.count("L.circle("),5)
                    self.assertIn("L.polyline(",page)
                    self.assertIn("rotate(90",page)
                    self.assertIn("Domicile",page)
                    self.assertEqual(radar.poll(0,None)["due"],340+c.INTERVAL)
                    response = Mock(status_code=429,headers={"X-Rate-Limit-Retry-After-Seconds":"800"})
                    error = c.requests.HTTPError(response=response)
                    with patch("collector.time.time",return_value=600), self.assertLogs():
                        self.assertEqual(c.collect(db,Mock(side_effect=error)),800)
                    self.assertEqual(radar.poll(1,None)["due"],1400)
                    self.assertEqual(radar.update_history(0,24)[2],[])
            finally:
                db.close()

    def test_collection(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"test.db"
            db = c.connect(path)

            def flight(t):
                return ("abc","TEST",t,c.LAT_HOME+.1,c.LON_HOME,2000,110)
            for t in (100,100,340,1200):
                c.record(db,[flight(t)],t)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM positions").fetchone()[0],3)
            db.close()
            with patch.object(radar,"connect",lambda:c.connect(path)):
                self.assertEqual(len(radar.update_data(0,20)[1]),1)
                self.assertEqual(len(radar.update_data(0,5)[1]),0)
                self.assertEqual([x["duration_seconds"] for x in radar.update_history(0)[2]],[0,240])
                db = c.connect(path)
                with self.assertLogs():
                    c.collect(db,Mock(side_effect=c.requests.Timeout()))
                self.assertIn("indisponible",radar.update_data(0,20)[0])
                self.assertEqual(len(radar.update_data(0,20)[1]),1)
                c.record(db,[],1400)
                self.assertEqual(radar.update_data(0,20)[1],[])
                db.close()

    @patch("collector.requests.get")
    def test_opensky(self,get):
        state=["abc","TEST ",None,100,None,5.3,43.5,1200,False,200]
        get.return_value.json.return_value={"time":110,"states":[state,state[:8]+[True,200]]}
        self.assertEqual(c.opensky(),[("abc","TEST",100,43.5,5.3,1200,200,None)])
        state.append(270)
        self.assertEqual(c.opensky()[0][-1],270)
        get.return_value.json.return_value={"time":110,"states":None}
        self.assertEqual(c.opensky(),[])

