"""Erzeugt begleitbogen.html (Schüler) und lehrkraft.html (Lehrkraft) aus plan.json (Dump aus dem Spiel)."""
import json, math, os, html
D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'plan.json')))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
QC = {q['id']: q['c'] for q in D['q']}
SP = D['sp']; CH = D['ch']; BR = D['brg']
MARK = [(1, 'Rathaus', SP['rat']), (2, 'Heilig-Kreuz-Kirche', {'x': CH['cx'], 'z': CH['cz']}), (3, 'Kornhaus', SP['korn']), (4, 'Stube der Kaufleute (Gilde)', SP['gilde']),
        (5, 'Schmiede', SP['schm']), (6, 'Gerberei und Färberei', SP['ger2']), (7, 'Winzerhof und Küferei', SP['win2']), (8, 'Spital', SP['spital']),
        (9, 'Badstube', SP['bad']), (10, 'Wehrbrücke', {'x': BR['c'][0], 'z': BR['c'][1]})]
pts = lambda P: ' '.join(f'{x:.1f},{z:.1f}' for x, z in P)

def svg(solution=False):
    o = ['<svg viewBox="-332 -214 566 492" xmlns="http://www.w3.org/2000/svg" font-family="Alegreya Sans, Arial, sans-serif">',
         '<defs><pattern id="reb" width="7" height="7" patternUnits="userSpaceOnUse"><path d="M0 3.5h7" stroke="#8aa36a" stroke-width="1.1"/><circle cx="3.5" cy="3.5" r=".9" fill="#8aa36a"/></pattern>'
         '<pattern id="hang" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(35)"><path d="M0 0v10" stroke="#c9c4bb" stroke-width="1.2"/></pattern></defs>',
         '<rect x="-332" y="-214" width="566" height="492" fill="#ffffff"/>']
    # Burgberg und Reben
    o.append(f'<path d="M-130 -214 L-130 -60 L-46 -46 L232 -52 L232 -214 Z" fill="url(#hang)" opacity=".7"/>')
    o.append('<path d="M-44 -54 L228 -56 L228 -205 L-44 -205 Z" fill="url(#reb)" opacity=".85"/>')
    o.append(f'<polygon points="{pts(D["town"])}" fill="#fbfaf6" stroke="none"/>')
    if solution:
        o.append(f'<rect x="{D["plaza"][0]}" y="{D["plaza"][2]-7}" width="{D["plaza"][1]-D["plaza"][0]}" height="{D["plaza"][3]-D["plaza"][2]+7}" fill="{QC["markt"]}" opacity=".35"/>')
    o.append(f'<polyline points="{pts(D["rv"])}" fill="none" stroke="#9cc0e0" stroke-width="11" stroke-linejoin="round"/>')
    for s in D['streets']:
        o.append(f'<polyline points="{pts(s["p"])}" fill="none" stroke="{"#d8cfbf" if not s["f"] else "#cfc6b4"}" stroke-width="{s["w"]}" stroke-linecap="round" stroke-linejoin="round"' + (' stroke-dasharray="4 3"' if s['f'] else '') + '/>')
    a, b = BR['a'], BR['b']
    o.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="#7d756c" stroke-width="6"/>')
    for h in D['houses']:
        if solution:
            col = '#7c6a9a' if h['k'] == 'kirche' else QC.get(h['q'], '#9a948e')
            o.append(f'<polygon points="{pts(h["c"])}" fill="{col}" stroke="#3b3631" stroke-width=".5"/>')
        else:
            o.append(f'<polygon points="{pts(h["c"])}" fill="{"#8f8a84" if h["k"] == "kirche" else "#d9d4cc"}" stroke="#4b4640" stroke-width=".6"/>')
    o.append(f'<polygon points="{pts(D["town"])}" fill="none" stroke="#2b2b30" stroke-width="2.6" stroke-linejoin="round"/>')
    o.append('<polyline points="-134,-131 -117,-145 -105,-157" fill="none" stroke="#2b2b30" stroke-width="2.2"/>')
    for t in D['towers']:
        o.append(f'<circle cx="{t["x"]}" cy="{t["z"]}" r="{t["r"]+.6}" fill="#2b2b30"/>')
    c = D['castle']
    o.append(f'<ellipse cx="{c["x"]}" cy="{c["z"]}" rx="16" ry="20" fill="#e9e6df" stroke="#2b2b30" stroke-width="2.4"/><circle cx="{c["x"]}" cy="{c["z"]}" r="5.4" fill="#2b2b30"/>')
    lab = lambda x, z, t, sz=10, w='700', anchor='middle', fill='#1c1e28': o.append(f'<text x="{x}" y="{z}" font-size="{sz}" font-weight="{w}" text-anchor="{anchor}" fill="{fill}" stroke="#fff" stroke-width="3" paint-order="stroke">{html.escape(t)}</text>')
    for g in D['gates']:
        o.append(f'<rect x="{g["x"]-4}" y="{g["z"]-4}" width="8" height="8" fill="#2b2b30"/>')
    lab(-300, -146, 'Obertor', 10, 'normal', 'middle'); lab(206, 44, 'Untertor', 10, 'normal', 'end'); lab(-90, -50, 'Burgtor', 10, 'normal'); lab(112, -58, 'Rebtor', 10, 'normal')
    lab(c['x'], c['z'] - 25, 'Reichsburg', 11); lab(150, -150, 'Rebhänge', 11, '700', 'middle', '#4f6b2e')
    lab(-196, -228 + 40, 'Weiss', 11, '700', 'middle', '#2f6a9e'); lab(-60, 240, 'Weiss', 11, '700', 'middle', '#2f6a9e')
    lab(-320, -126, 'nach Lothringen', 8, 'normal', 'start'); lab(228, 64, 'in die Rheinebene', 8, 'normal', 'end')
    # Nummern
    for n, name, p in MARK:
        o.append(f'<circle cx="{p["x"]}" cy="{p["z"]}" r="7.2" fill="#b3262f" stroke="#fff" stroke-width="1.6"/><text x="{p["x"]}" y="{p["z"]+3.4}" font-size="9" font-weight="700" text-anchor="middle" fill="#fff">{n}</text>')
    if solution:
        for qid, x, z in [('markt', 47, 66), ('kirche', -14, -24), ('gerber', -132, 126), ('winzer', 150, -16), ('schmiede', -150, -150), ('vorstadt', -262, 60), ('wohnen', 110, 150)]:
            nm = next(q['n'] for q in D['q'] if q['id'] == qid); lab(x, z, nm, 9.5)
    # Nordpfeil und Maßstab
    o.append('<g transform="translate(205,-190)"><path d="M0 -14 L6 6 L0 2 L-6 6 Z" fill="#1c1e28"/><text x="0" y="18" font-size="10" font-weight="700" text-anchor="middle">N</text></g>')
    o.append('<g transform="translate(-320,262)"><rect x="0" y="-3" width="50" height="3" fill="#1c1e28"/><rect x="50" y="-3" width="50" height="3" fill="#fff" stroke="#1c1e28" stroke-width=".8"/><text x="0" y="-6" font-size="8">0</text><text x="100" y="-6" font-size="8" text-anchor="middle">100 m</text></g>')
    o.append('<text x="232" y="274" font-size="7" text-anchor="end" fill="#666">Grundriss nach © OpenStreetMap-Mitwirkende, vereinfacht</text>')
    o.append('</svg>')
    return '\n'.join(o)

CSS = """@page{size:A4;margin:13mm 14mm}
*{box-sizing:border-box}body{font-family:'Alegreya Sans',Arial,sans-serif;color:#1c1e28;margin:0;background:#e9ebf0;font-size:11.5pt;line-height:1.38}
.sheet{background:#fff;width:210mm;min-height:297mm;margin:10mm auto;padding:13mm 14mm;box-shadow:0 4px 24px rgba(0,0,0,.15)}
h1{font-family:Alegreya,Georgia,serif;font-size:21pt;margin:0 0 2mm;color:#b3262f;line-height:1.15}h2{font-family:Alegreya,Georgia,serif;font-size:14pt;margin:5mm 0 2mm;color:#b3262f}
h3{font-size:12pt;margin:3mm 0 1.5mm}p{margin:1.5mm 0}.head{display:flex;gap:6mm;font-size:10.5pt;margin-bottom:3mm}.head span{flex:1;border-bottom:1px solid #777;padding-bottom:1mm}
.box{border:1.5px solid #b3262f;border-radius:3mm;padding:3mm 4mm;margin:2mm 0}.lead{font-family:Alegreya,Georgia,serif;font-size:14pt;font-weight:700}
svg{width:100%;max-width:168mm;height:auto;display:block;margin:0 auto;border:1px solid #bbb}table{border-collapse:collapse;width:100%;font-size:10.5pt}td,th{border:1px solid #999;padding:1.6mm 2mm;vertical-align:top;text-align:left}th{background:#f0eee9}
.lines div{border-bottom:1px solid #999;height:8mm}.legend{display:grid;grid-template-columns:1fr 1fr;gap:1mm 6mm;font-size:10pt}.legend span{display:flex;align-items:center;gap:2mm}.legend i{display:inline-block;width:9mm;height:4.5mm;border:1px solid #555;border-radius:1mm}
.nums{display:grid;grid-template-columns:1fr 1fr;gap:0 6mm;font-size:10.5pt}.nums div{border-bottom:1px solid #999;padding:1.4mm 0 .6mm}
.tip{font-size:10pt;color:#555}.small{font-size:9.5pt;color:#555}.pb{page-break-before:always}
.toolbar{position:sticky;top:0;background:#1c1e28;color:#fff;padding:8px 14px;display:flex;gap:12px;align-items:center;z-index:2}.toolbar button,.toolbar a{font:inherit;background:#fff;color:#1c1e28;border:0;border-radius:8px;padding:7px 14px;cursor:pointer;text-decoration:none}
@media print{body{background:#fff}.sheet{margin:0;box-shadow:none;width:auto;min-height:0;padding:0}.toolbar{display:none}}
"""
HEAD = lambda title: f"""<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Alegreya:wght@500;700&family=Alegreya+Sans:wght@400;700&display=swap" rel="stylesheet"><style>{CSS}</style></head><body>
<div class="toolbar"><b>{title}</b><button onclick="print()">Drucken / als PDF speichern</button><a href="index.html">Zur Simulation</a></div>"""
lines = lambda n: '<div class="lines">' + '<div></div>' * n + '</div>'
QUART = [q for q in D['q'] if q['id'] not in ('fluss',)]
SUG = {'markt': 'gelb', 'kirche': 'lila', 'gerber': 'oliv', 'winzer': 'weinrot', 'schmiede': 'orange', 'vorstadt': 'grün', 'wohnen': 'hellblau', 'burg': 'grau', 'reben': 'hellgrün'}

ROWS = [('Markt und Rathaus', 'Mitte, an der Hauptstraße', 'Hier kreuzen sich die Wege; Handel braucht viele Menschen. Der Rat beaufsichtigt den Handel und tagt im Rathaus am Markt.'),
        ('Kornhaus', 'am Markt', 'Bauern liefern, Bäcker und Bürger kaufen; der Rat legt Vorräte für Notzeiten an. Kurze Wege.'),
        ('Kaufleute (Gilde)', 'am Markt', 'Sie handeln mit Waren von weit her; am Markt sind Kunden und Rat nah. Ihre Stube ist Treffpunkt der Gilde.'),
        ('Schmiede', 'an der Brücke, Rand der Altstadt', 'Fuhrleute mit Pferden und Wagen kommen hier durch; Feuer (Brandgefahr) und Lärm bleiben am Rand.'),
        ('Gerber und Färber', 'am Fluss, wo er die Stadt verlässt', 'Brauchen viel Wasser; Gestank und Schmutzwasser sollen flussabwärts aus der Stadt fließen.'),
        ('Winzer und Küfer', 'Nordrand, am Rebtor', 'Kurze Wege zu den Reben am Hang; kühle Keller unter den Häusern; Küfer liefern die Fässer gleich nebenan.'),
        ('Spital', 'Südrand, an der Mauer', 'Ruhige Lage für Alte und Kranke, Platz für Garten und Vorräte; lebt von Stiftungen.'),
        ('Badstube', 'nah am Fluss, bei der Brücke', 'Braucht viel Wasser und Feuerholz.'),
        ('Burg', 'auf dem Berg über der Stadt', 'Kontrolliert das Weisstal und den Weg zwischen Rheinebene und Lothringen; die Stadt wuchs unter ihr.'),
        ('Mauer und Tore', 'rund um die Stadt', 'Schutz; drinnen gilt Stadtrecht; an den Toren wird kontrolliert und Zoll erhoben.')]

def begleitbogen():
    leg = ''.join(f'<span><i></i>{html.escape(q["n"])} <em class="small">({SUG.get(q["id"], "")})</em></span>' for q in QUART)
    nums = ''.join(f'<div><b>{n}</b> </div>' for n, _, _ in MARK)
    rows = ''.join(f'<tr><td><b>{html.escape(r[0])}</b></td><td style="height:13mm"></td><td></td></tr>' for r in ROWS)
    return HEAD('Begleitbogen · Kaysersberg um 1500') + f"""
<style>.p1 svg{{max-width:140mm}}.p1 .nums{{grid-template-columns:repeat(5,1fr);gap:0 4mm}}.p1 .nums div{{padding-top:3mm}}.p1 .legend{{font-size:9.5pt}}.p1 h3{{margin-top:2mm}}</style>
<div class="sheet p1"><div class="head"><span>Name:</span><span>Klasse:</span><span>Datum:</span></div>
<h1>Kaysersberg um 1500 – Wer wohnt und arbeitet wo?</h1>
<div class="box"><div class="lead">Leitfrage: Warum wohnt und arbeitet wer wo in Kaysersberg?</div>
<p>Du erkundest an einem Winterabend die Reichsstadt Kaysersberg im Elsass. Sprich mit den Leuten (E), lies die Tafeln, schau in die Häuser. Dein <b>Auftragsbuch (B)</b> sagt dir, was du herausfinden sollst. Der <b>Stadtplan (M)</b> zeigt dir, welche Viertel du schon entdeckt hast.</p></div>
<h2>1 · Der Stadtplan</h2>
<p>a) Male die Viertel in den vorgeschlagenen Farben aus. &nbsp; b) Schreibe zu jeder Nummer, welches Gebäude dort steht.</p>
{svg(False)}
<div class="legend" style="margin-top:2mm">{leg}</div>
<h3>Gebäude</h3><div class="nums">{nums}</div>
</div>
<div class="sheet pb"><div class="head"><span>Name:</span><span>Klasse:</span></div>
<h2>2 · Wo – und warum gerade dort?</h2>
<p>Trage ein, wo das Gewerbe oder Gebäude liegt und warum es dort liegt. Die Gespräche und Tafeln helfen dir.</p>
<table><tr><th style="width:24%">Gewerbe / Gebäude</th><th style="width:26%">Wo liegt es?</th><th>Warum gerade dort?</th></tr>{rows}</table>
<h2>3 · Fachbegriffe</h2>
<table><tr><td style="width:24%"><b>Zunft</b></td><td style="height:10mm"></td></tr><tr><td><b>Gilde</b></td><td style="height:10mm"></td></tr><tr><td><b>Reichsstadt</b></td><td style="height:10mm"></td></tr><tr><td><b>Rat</b></td><td style="height:10mm"></td></tr></table>
</div><div class="sheet pb"><div class="head"><span>Name:</span><span>Klasse:</span></div>
<h2>4 · Antwort auf die Leitfrage</h2>
<p>Beantworte die Leitfrage in 4 bis 6 Sätzen. Verwende die Wörter <b>Mitte</b>, <b>Rand</b>, <b>Fluss</b> und <b>kurze Wege</b>.</p>
{lines(10)}
<h2>5 · Zum Weiterdenken</h2>
<p>Wo würdest du heute in deinem Ort eine Kläranlage, einen Supermarkt und eine Feuerwache bauen? Begründe so, wie die Menschen in Kaysersberg ihre Werkstätten verteilt haben.</p>
{lines(7)}
<p class="tip">Zum Schluss: Mach im Auftragsbuch das Abschlussquiz und zeige deiner Lehrkraft den Ergebnisbogen.</p>
</div></body></html>"""

CHECK = """<script>
function hash6(str){let h=2166136261;for(const ch of str){h^=ch.codePointAt(0);h=Math.imul(h,16777619)>>>0}return h.toString(36).toUpperCase().padStart(7,'0').slice(-6)}
function chk(){const v=id=>document.getElementById(id).value.trim();const c=hash6([v('cN'),v('cK'),v('cD'),v('cQ'),v('cA'),v('cV'),v('cG')].join('|'));const ok=c===v('cC').toUpperCase();
 const r=document.getElementById('cR');r.textContent=ok?'Der Prüfcode passt zu diesen Angaben.':'Der Prüfcode passt nicht. Erwartet wäre: '+c;r.style.color=ok?'#2c6e3a':'#b3262f'}
</script>"""

def lehrkraft():
    sol = ''.join(f'<tr><td><b>{html.escape(r[0])}</b></td><td>{html.escape(r[1])}</td><td>{html.escape(r[2])}</td></tr>' for r in ROWS)
    nums = ''.join(f'<div><b>{n}</b> {html.escape(name)}</div>' for n, name, _ in MARK)
    leg = ''.join(f'<span><i style="background:{q["c"]}"></i>{html.escape(q["n"])}</span>' for q in QUART)
    return HEAD('Für Lehrkräfte · Kaysersberg um 1500') + f"""
<div class="sheet">
<h1>Kaysersberg um 1500 – Hinweise für Lehrkräfte</h1>
<p><b>Thema:</b> Funktionsräumliche Gliederung einer mittelalterlichen Stadt · <b>Klasse:</b> 7, Gesellschaftslehre · <b>Umfang:</b> Doppelstunde (90 min) · <b>Geräte:</b> Laptop oder iPad, Kopfhörer empfohlen</p>
<h2>Lernziele</h2>
<p>Die Schülerinnen und Schüler</p>
<ul><li>beschreiben die Lage von Markt, Rathaus, Kirche und Gewerben in Kaysersberg,</li><li>erklären die Lage mit den Bedürfnissen der Gewerbe (Wasser, Kundschaft, Rohstoffe) und mit Störungen (Feuer, Lärm, Gestank),</li><li>unterscheiden Zunft und Gilde und benennen den Rat als Regierung der Reichsstadt,</li><li>übertragen das Prinzip auf die Gegenwart.</li></ul>
<h2>Möglicher Verlauf</h2>
<table><tr><th style="width:18%">Phase</th><th style="width:10%">Zeit</th><th>Inhalt</th></tr>
<tr><td>Einstieg</td><td>10 min</td><td>Startbild der Simulation zeigen, Leitfrage notieren, Vermutungen sammeln: Wo würdet ihr in einer Stadt um 1500 einen Gerber, einen Schmied, einen Händler ansiedeln?</td></tr>
<tr><td>Erarbeitung I</td><td>40 min</td><td>Erkundung in Einzel- oder Partnerarbeit mit dem Auftragsbuch. Parallel Begleitbogen Aufgabe 1 (Karte) und 2 (Tabelle).</td></tr>
<tr><td>Sicherung I</td><td>10 min</td><td>Lösungskarte (unten) zeigen, Tabelle vergleichen, Zunft und Gilde klären (Aufgabe 3).</td></tr>
<tr><td>Erarbeitung II</td><td>15 min</td><td>Abschlussquiz im Auftragsbuch, danach Aufgabe 4 (Antwort auf die Leitfrage).</td></tr>
<tr><td>Sicherung II</td><td>15 min</td><td>Zwei bis drei Antworten vorlesen, Merksatz festhalten, Aufgabe 5 als Transfer oder Hausaufgabe.</td></tr></table>
<p class="box"><b>Merksatz:</b> Jedes Gewerbe liegt dort, wo es findet, was es braucht, und wo es andere am wenigsten stört. In der Mitte liegen Markt, Rathaus und Kirche; Gewerbe mit Feuer, Lärm oder Gestank liegen am Rand, wer viel Wasser braucht, am Fluss.</p>

</div>
<div class="sheet pb">
<h2>Erwartungshorizont · Aufgabe 1</h2>
{svg(True)}
<div class="legend" style="margin-top:2mm">{leg}</div>
<h3>Gebäude</h3><div class="nums">{nums}</div>
</div>
<div class="sheet pb">
<h2>Erwartungshorizont · Aufgabe 2</h2>
<table><tr><th style="width:20%">Gewerbe / Gebäude</th><th style="width:22%">Wo?</th><th>Warum gerade dort?</th></tr>{sol}</table>
<h2>Aufgabe 3 · Fachbegriffe</h2>
<table><tr><td style="width:20%"><b>Zunft</b></td><td>Zusammenschluss der Handwerker eines Gewerbes (z. B. Bäcker, Schmiede, Gerber). Regelt Ausbildung, Qualität und Preise.</td></tr>
<tr><td><b>Gilde</b></td><td>Zusammenschluss der Kaufleute. Schützt den Handel und trifft sich in ihrer Stube.</td></tr>
<tr><td><b>Reichsstadt</b></td><td>Stadt, die direkt dem Kaiser untersteht und keinem Fürsten. Kaysersberg gehörte seit 1354 zum Zehnstädtebund im Elsass.</td></tr>
<tr><td><b>Rat</b></td><td>Gremium der Bürger, das die Stadt regiert: Steuern, Zölle, Marktregeln, Gericht. Tagt im Rathaus.</td></tr></table>
</div><div class="sheet pb">
<h2>Aufgabe 4 · Mögliche Antwort</h2>
<p>In der Mitte der Stadt liegen Markt, Rathaus und Kirche, weil sich dort die Wege kreuzen und viele Menschen zusammenkommen. Kaufleute und das Kornhaus liegen am Markt, weil sie dort ihre Kunden finden. Gerber und Färber arbeiten am Fluss, weil sie viel Wasser brauchen, und dort, wo er die Stadt verlässt, damit Gestank und Schmutzwasser hinausfließen. Die Schmiede liegt an der Brücke, wo Fuhrleute vorbeikommen, und am Rand, weil Feuer und Lärm stören. Die Winzer wohnen am Nordrand, weil die Reben am Hang nah sind. Jeder ist dort, wo er kurze Wege hat und andere wenig stört.</p>
<h3>Bewertungshilfe Aufgabe 4 (je 0–2 Punkte)</h3>
<table><tr><th>Kriterium</th><th style="width:16%">Punkte</th></tr><tr><td>Zentrum: Markt, Rat, Kirche und Handel in der Mitte, begründet</td><td></td></tr><tr><td>Rand: störende Gewerbe (Feuer, Lärm, Gestank) am Rand, begründet</td><td></td></tr><tr><td>Fluss: Wasserbedarf und Abwasser (flussabwärts)</td><td></td></tr><tr><td>Kurze Wege zu Kunden und Rohstoffen (Fuhrleute, Reben)</td><td></td></tr><tr><td>Fachsprache und Zusammenhang</td><td></td></tr></table>
<h2>Technik</h2>
<ul><li>Adresse: <b>smimueller.github.io/Kaysersberg_Didaktour</b> · Grafik „Normal“ für iPads, „Hoch“ für Laptops.</li>
<li>Steuerung: WASD und Maus (Laptop) bzw. Joystick und Wischen (iPad). E spricht, B öffnet das Auftragsbuch, M den Stadtplan, T schaltet den Ton.</li>
<li>Der Fortschritt wird im Browser gespeichert. Nach einem Neuladen erscheint „Fortsetzen“. Auf geteilten Geräten am Ende „Neu beginnen“ wählen.</li>
<li>Das Abschlussquiz wird ab 6 erledigten Aufträgen freigeschaltet. Der Ergebnisbogen lässt sich drucken oder als PDF speichern und trägt einen Prüfcode.</li></ul>
</div>
<div class="sheet pb">
<h2>Ergebnisbogen prüfen</h2>
<p>Der Prüfcode auf dem Ergebnisbogen entsteht aus den Angaben unten. Wenn jemand eine Zahl auf dem Bogen verändert, passt der Code nicht mehr. Übertrage die Angaben genau so, wie sie auf dem Bogen stehen.</p>
<table>
<tr><td style="width:34%">Name</td><td><input id="cN" style="width:100%"></td></tr><tr><td>Klasse</td><td><input id="cK"></td></tr><tr><td>Datum (wie auf dem Bogen)</td><td><input id="cD" placeholder="15.12.2026"></td></tr>
<tr><td>Abschlussquiz: richtige Antworten</td><td><input id="cQ" placeholder="7"></td></tr><tr><td>Aufträge erledigt</td><td><input id="cA" placeholder="12"></td></tr><tr><td>Viertel entdeckt</td><td><input id="cV" placeholder="9"></td></tr><tr><td>Gespräche</td><td><input id="cG" placeholder="15"></td></tr><tr><td>Prüfcode</td><td><input id="cC" placeholder="ABC123"> <button onclick="chk()">Prüfen</button></td></tr></table>
<p id="cR" style="font-weight:700"></p>
<p class="small">Ohne Quiz steht beim Quiz ein Minuszeichen „-“.</p>
<h2>Historische Grundlage und Vereinfachungen</h2>
<ul><li>Der Stadtgrundriss folgt dem heutigen Straßennetz, Flusslauf und Mauerring nach OpenStreetMap (© OpenStreetMap-Mitwirkende, ODbL). Die Häuser sind nachgebaut, nicht einzeln historisch belegt.</li>
<li>Zeitschnitt um 1500: Die steinerne Wehrbrücke entstand 1514, die Kapelle am Oberhof 1391, die Kirche wurde ab etwa 1230 gebaut, die Burg 1227 von König Heinrich (VII.) erworben.</li>
<li>Die genaue Lage einzelner Werkstätten ist vereinfacht. Sie folgt den typischen Standortregeln mittelalterlicher Städte und Hinweisen wie der Lage der heutigen Schmiedgasse (Rue des Forgerons) an der Brücke.</li>
<li>Der Rebhang nördlich der Mauer und das Rebtor sind didaktisch vereinfacht.</li></ul>
<p class="small">3D-Modelle: eigene Modelle (Blender), Figuren auf Basis von MakeHuman (CC0), Requisiten aus dem KayKit Medieval Hexagon Pack (CC0).</p>
</div>{CHECK}</body></html>"""

open(os.path.join(OUT, 'begleitbogen.html'), 'w').write(begleitbogen())
open(os.path.join(OUT, 'lehrkraft.html'), 'w').write(lehrkraft())
print('ok')
