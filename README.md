# Kaysersberg – Didaktour

Begehbare 3D-Simulation der Reichsstadt Kaysersberg (Elsass) an einem Winterabend um 1500.
Für Gesellschaftslehre Klasse 7: funktionsräumliche Gliederung der mittelalterlichen Stadt.

**Spielen:** über GitHub Pages: https://smimueller.github.io/Kaysersberg_Didaktour/
(Die Seite braucht einen Webserver; per Doppelklick als Datei startet sie nicht.)

Steuerung: WASD + Maus (Laptop) oder Joystick + Wischen (iPad). E/Klick: sprechen, M: Stadtplan, B: Auftragsbuch, T: Ton.

Begleitmaterial: `begleitbogen.html` (Arbeitsblatt, 3 Seiten, druckbar) und `lehrkraft.html` (Verlauf, Erwartungshorizont mit Lösungskarte, Prüfung des Ergebnisbogens). Der Fortschritt wird im Browser gespeichert; das Abschlussquiz im Auftragsbuch erzeugt einen druckbaren Ergebnisbogen mit Prüfcode.

## Aufbau
- `index.html` – die Simulation (Three.js 0.170 in `lib/`)
- `assets/npc/*.glb` – 22 Figuren, in Blender erzeugt
- `assets/houses/*.glb` – 49 Hausmodelle (Giebel- und Traufhäuser, Erker, Hoftore, Gauben, Scheunen), in Blender erzeugt, als Zeilen gesetzt
- `assets/tex/` – Materialtexturen (Putz, Fachwerk, Sandstein, Biberschwanz, Butzenscheiben, Pflaster, Schnee …) mit Normal- und Rauheitskarten, erzeugt mit `tools/textures.py`
- `assets/landmarks/*.glb` – Kirche, Rathaus, Brücke, Stadtmauer mit Türmen und Toren, Burg, Kapelle und die vier Innenräume (Qualität „Hoch“)
- `assets/kaykit.*` – Requisiten und Bäume
- `tools/` – Python-Skripte, mit denen Figuren (`export_one.py`, `mhchar.py`) Häuser (`houses.py`) und Bauwerke (`landmarks.py`, Grundriss aus `walls.json`) in Blender (bpy) erzeugt werden; `gen_sheets.py` erzeugt die Begleitseiten aus `plan.json`
- Alle Modelle sind mit gltfpack (meshopt) komprimiert; der Decoder liegt in `lib/jsm/libs/`

## Lizenzen
- Three.js: MIT
- Figuren: auf Grundlage des MakeHuman-Grundmodells und seiner Formvorlagen (MPFB, Assets CC0); Kleidung, Haare und Ausarbeitung eigene Erstellung
- Requisiten und Bäume: KayKit Medieval Hexagon Pack von Kay Lousberg, CC0 (`assets/kaykit-LICENSE.txt`)
- Stadtgrundriss (Straßen, Fluss, Mauerring) nach © OpenStreetMap-Mitwirkende, ODbL, vereinfacht
- Gebäude, Tiere, Klänge (im Browser erzeugt) und Texte: eigene Erstellung. Personen und Namen sind erfunden.
