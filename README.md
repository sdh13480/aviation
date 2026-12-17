# Aviation — version locale OpenSky

Depuis le dossier du projet sous Windows, lancer dans deux terminaux PowerShell distincts avec l’environnement existant.

1. Collecte (une seule instance) — `.\.venv\Scripts\python.exe collector.py`
2. Interface — `.\.venv\Scripts\python.exe radar.py`
3. Ouvrir http://127.0.0.1:8050 en arrêtant au préalable toute ancienne interface sur ce port.

Ctrl+C arrête chaque programme. Fermer le navigateur laisse le collecteur actif tant que le PC et le processus restent en marche. Pour recréer l’environnement, utiliser Python 3.13 et pip install -r requirements.txt.

Le collecteur envoie à OpenSky une zone centrée sur LAT_HOME et LON_HOME dans collector.py. Garder ces coordonnées privées. Carte et styles nécessitent Internet. Ne pas exposer le serveur de développement sur Internet.

Le relevé toutes les 240 secondes concerne les appareils en vol jusqu’à 50 km avec une position datant au plus de 60 secondes à la source. Le curseur filtre uniquement le dernier relevé. La page vérifie le dernier relevé toutes les 5 secondes. Le compteur suit le prochain essai prévu par le collecteur. Les pointillés relient les positions reçues. L’avion indique la route au sol mesurée ou estimée sur deux positions. Un point indique une direction inconnue. Un même ICAO24 après plus de 510 secondes sans observation commence un nouveau passage. Durées et distances minimales sont observées, les survols brefs peuvent manquer. Historique en heure de Paris limité à 2 000 passages à l’écran, sans purge dans aviation.sqlite3.

Tests hors ligne — `.\.venv\Scripts\python.exe -B -m unittest test_radar`

