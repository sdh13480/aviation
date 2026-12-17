# Aviation — Radar aérien de Cabriès

Aviation permet de repérer les avions qui passent près du domicile et de consulter leurs passages sur une carte et dans un historique. Le radar couvre un rayon de **50 km** autour du point choisi et utilise les données publiques du réseau [OpenSky](https://opensky-network.org/).

Python 3.13 · Dash · Folium · Plotly · SQLite · [Version du projet](version.py)

Le collecteur fonctionne indépendamment du navigateur. Il peut donc enregistrer les passages toute la journée, même quand la carte est fermée, tant que l’ordinateur reste éveillé et que le collecteur tourne.

## Installation sous Windows

Utiliser Python 3.13 et ouvrir PowerShell dans le dossier du projet. Une connexion Internet est nécessaire pour interroger OpenSky et charger le fond de carte et les styles.

### Première installation

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

Si le lanceur `py` est absent, remplacer `py -3.13` par le chemin de l’exécutable Python 3.13. Après un déplacement du projet, recréer l’environnement dans le nouveau dossier.

### Choisir le centre de surveillance

Avant le premier relevé, vérifier les constantes `LAT_HOME` et `LON_HOME` dans [collector.py](collector.py). Elles définissent en degrés décimaux le centre de la carte et la référence des distances. Redémarrer les deux programmes après modification. Les distances déjà enregistrées restent calculées par rapport à l’ancien centre.

> **Confidentialité** — Ces coordonnées figurent directement dans le code. OpenSky reçoit les limites de la zone interrogée. Avant de partager le dépôt ou une capture, vérifier les coordonnées, le marqueur du domicile et les anciennes versions du code.

## Démarrage

### Avec PyCharm

1. Choisir `.venv\Scripts\python.exe` comme interpréteur du projet.
2. Faire un clic droit sur `collector.py`, puis choisir **Run**.
3. Faire de même avec `radar.py` en laissant le collecteur actif.
4. Ouvrir [le radar local](http://127.0.0.1:8050).

Pour démarrer les deux programmes en un clic, créer une configuration **Compound** dans **Run → Edit Configurations** et y ajouter les configurations du collecteur et du radar.

### Avec PowerShell

Dans un premier terminal, lancer une seule instance du collecteur.

```powershell
.\.venv\Scripts\python.exe collector.py
```

Dans un second terminal ouvert dans le même dossier, lancer l’interface.

```powershell
.\.venv\Scripts\python.exe radar.py
```

Ouvrir [http://127.0.0.1:8050](http://127.0.0.1:8050). Pour arrêter un programme, utiliser **Ctrl+C** dans son terminal. Le serveur Dash est destiné à un usage local. Ne pas l’exposer directement sur Internet.

## Lire le radar

### Dernier relevé

La **maison rouge** indique le centre de surveillance. Le curseur règle le rayon affiché de 5 à 50 km, par pas de 5 km. La collecte reste active sur 50 km. Les cercles indiquent les distances de 5, 10, 20, 30 et 50 km dans la zone sélectionnée, ainsi que sa limite.

| Couleur de l’appareil | Altitude barométrique |
|---|---|
| Vert | Moins de 1 500 m |
| Bleu | De 1 500 m à moins de 4 000 m |
| Violet | De 4 000 m à moins de 8 000 m |
| Magenta | À partir de 8 000 m |
| Gris | Inconnue |

L’altitude barométrique ne donne pas directement la hauteur au-dessus du domicile. La distance affichée est la distance horizontale au centre.

- La silhouette suit la route au sol fournie par OpenSky. Si elle manque, le radar estime la direction à partir des deux dernières positions distinctes lorsque c’est possible.
- Un point coloré indique que la direction est inconnue.
- Les pointillés relient les positions reçues pendant le passage. Le trajet entre deux relevés reste approximatif.
- Un clic sur un appareil affiche son indicatif, son identifiant ICAO24, sa distance, son altitude, sa vitesse au sol en km/h, sa direction, l’heure de la position et le nombre de points reçus.

<!-- Insérer ici une capture de la carte après vérification des informations de localisation. -->

### Historique et statistiques

L’onglet Historique couvre les 50 km, quel que soit le rayon choisi sur la carte. Il affiche les **2 000 derniers passages** et permet de retenir ceux qui ont débuté dans les dernières 24 heures ou les 7 derniers jours. Le choix **Tout** reste limité à ces 2 000 passages.

Le résumé indique le nombre de passages, le nombre d’appareils distincts, les passages à 5 km ou moins et la distance minimale observée. Les graphiques répartissent les passages par heure de début et par distance minimale. Le tableau est triable et filtrable. Les heures sont affichées dans le fuseau de Paris.

## Fréquence et limites de la collecte

Le collecteur interroge OpenSky en accès anonyme, puis attend **4 minutes** avant le prochain essai en fonctionnement normal. L’interface vérifie la base locale toutes les **5 secondes**. Ouvrir plusieurs onglets ou déplacer le curseur ne déclenche aucun appel supplémentaire à OpenSky.

Seuls les appareils en vol avec une position datant d’au plus 60 secondes au moment du relevé OpenSky sont retenus. Après plus de 510 secondes entre deux positions du même identifiant ICAO24, le collecteur ouvre un nouveau passage.

Un survol bref peut échapper à la collecte. La distance minimale correspond au point observé le plus proche. Un passage avec une seule position a une durée observée de zéro seconde.

En cas d’erreur réseau ou de quota atteint, le radar conserve le dernier relevé disponible et indique le problème. Le compte à rebours suit le prochain essai prévu. Consulter la [documentation de l’API OpenSky](https://openskynetwork.github.io/opensky-api/rest.html) pour les limites d’accès.

## Fichiers et stockage

| Fichier | Rôle |
|---|---|
| [collector.py](collector.py) | Acquisition OpenSky, filtrage, calcul des distances et écriture dans SQLite |
| [radar.py](radar.py) | Interface Dash, carte, tableaux et statistiques |
| [symbols.py](symbols.py) | Symboles, couleurs, orientations et trajectoires |
| [test_radar.py](test_radar.py) | Tests automatisés hors ligne |
| [requirements.txt](requirements.txt) | Dépendances Python |
| [version.py](version.py) | Numéro de version |
| [nuisance.py](nuisance.py) | Prototype de calcul acoustique, encore indépendant du radar |

La base **`aviation.sqlite3`** est créée automatiquement dans le dossier du projet. Elle contient les tables suivantes.

| Table | Contenu |
|---|---|
| `passages` | Début, fin, identité, distance minimale, altitude et vitesse maximales |
| `positions` | Positions horodatées associées à chaque passage |
| `tracks` | Directions au sol fournies par OpenSky |
| `current` | Références des positions du dernier relevé réussi |
| `status` et `schedule` | Dernier succès, erreur éventuelle et prochain essai prévu |

Aucune purge automatique n’est prévue. Pour une sauvegarde simple, arrêter les deux programmes, copier `aviation.sqlite3` dans un dossier de sauvegarde, puis relancer les programmes. La base est exclue de Git.

## Tests et dépannage

Lancer les tests depuis la racine du projet. Ils utilisent des données simulées et une base temporaire.

```powershell
.\.venv\Scripts\python.exe -B -m unittest test_radar
```

| Symptôme | Vérification |
|---|---|
| Aucun avion visible | Sélectionner 50 km et consulter l’heure et le statut du dernier relevé. |
| Relevé en retard | Vérifier la console de `collector.py` et la connexion Internet. |
| Module Python introuvable | Vérifier l’interpréteur PyCharm et réinstaller les dépendances dans le même environnement. |
| Port 8050 occupé | Fermer l’ancienne instance de `radar.py`. |
| Erreur Dash « Callback function not found » après mise à jour | Fermer les anciens onglets du radar, rouvrir la page et faire **Ctrl+F5**. |

## Évolutions envisagées

- Ajouter une source ADS-B locale sur Raspberry Pi.
- Préparer le stockage MariaDB et le déploiement sur un NAS Synology avec Docker.
- Étudier la densité des trajectoires, les passages nocturnes et la météo.
- Évaluer les nuisances sonores avec des données de référence.

## Historique des versions

| Version | Changements |
|---|---|
| 0.1.1 | Documentation de l’installation, de la carte, de l’historique, du stockage et du dépannage. |
| 0.1.0 | Première version fonctionnelle avec collecte OpenSky autonome, carte interactive et historique SQLite. |
