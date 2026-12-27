# Hilft eine Etappe oder schadet sie? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-etappen-nutzen-demo.streamlit.app/)**

Stück 2 von 3 der Reihe „Lernen in Etappen“ in den Konzepte-Demos für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Ein Lager mit vier Hallen (104 Felder, vier Tore), ein
Roboter, ein Ziel. Zu den vier Einzelschritten kommt **eine** fertige Etappe („fahre zu diesem Tor“), wählbar in jedem Feld außer ihrem Zieltor. Alles ist **simuliert**; die Lernkurven sind gemessen und gespeichert, die
Zahl der Schritte bis zum Ziel rechnet die App exakt.

## Warum dieses Problem

Größere Bausteine klingen immer nach Vorteil. Sie verändern aber, wohin ein Roboter kommt, der noch nichts weiß. Die Frage ist, **wann eine Etappe hilft und wann sie schadet**.

**Kernaussage:** Dieselbe Etappe kann den Roboter früh weit nach vorn bringen, oder er lernt in 100 000 Schritten fast nichts. Ein Teil des frühen Vorsprungs, bei der besten Paarung der größte, kommt schon daher, dass die zufällige Wahl der Etappe ihn ans Ziel bringt. Nach 100 000 Schritten war sie in keiner der 16 Paarungen spürbar besser als gar keine.

## Modell

- **Halle:** wie in Stück 1; ein Zug rutscht in 1 von 3 Fällen in eine andere Richtung; Lohn +1 beim Erreichen des Ziels, γ = 0,9.
- **Etappe:** kürzester Weg zu einem Tor, von überall wählbar; sie endet am Tor.
- **Lernen:** Q-Lernen über Züge und Etappe, Startwerte 0, in 10 % der Entscheidungen zufällig, Gleichstände ausgelost. Schrittweite je Menge und Ziel aus {1/16, 1/8, 1/4, 1/2, 1} nach der Fläche unter der Lernkurve
  auf Zufalls-Seed 1 (30 Läufe), gemessen auf Zufalls-Seed 2026 (100 Läufe).
- **Ziellose Fahrt:** Bevor der Roboter das erste Mal ankommt, sind alle Werte 0, er wählt also gleich wahrscheinlich einen Zug oder die Etappe. Die mittlere Zahl der Schritte bis zum Ziel folgt aus einem linearen Gleichungssystem.

Die Formeln stehen im Expander „Mathematische Formulierung“ der App. `tools/etn_erzeugen.py` rechnet alles und schreibt `etn_daten.json`.

## Befunde (gemessen, keine Behauptungen)

Anteil am Bestmöglichen **mit / ohne** die Etappe nach 2 000 Schritten (Median über 100 Läufe):

| Etappe zum | rechtes Tor | Halle unten rechts | Halle oben rechts | Halle unten links |
|---|---|---|---|---|
| Tor oben | 0,00 / 0,00 | 0,00 / 0,00 | 0,73 / 0,01 | 0,00 / 0,01 |
| Tor links | 0,00 / 0,00 | 0,00 / 0,00 | 0,00 / 0,01 | 0,65 / 0,01 |
| Tor rechts | 0,88 / 0,00 | 0,83 / 0,00 | 0,32 / 0,01 | 0,00 / 0,01 |
| Tor unten | 0,03 / 0,00 | 0,45 / 0,00 | 0,01 / 0,01 | 0,20 / 0,01 |

Dasselbe nach 100 000 Schritten:

| Etappe zum | rechtes Tor | Halle unten rechts | Halle oben rechts | Halle unten links |
|---|---|---|---|---|
| Tor oben | 0,89 / 0,90 | 0,82 / 0,90 | 0,92 / 0,92 | 0,00 / 0,93 |
| Tor links | 0,00 / 0,90 | 0,00 / 0,90 | 0,00 / 0,92 | 0,89 / 0,93 |
| Tor rechts | 0,88 / 0,90 | 0,81 / 0,90 | 0,43 / 0,92 | 0,00 / 0,93 |
| Tor unten | 0,28 / 0,90 | 0,60 / 0,90 | 0,01 / 0,92 | 0,45 / 0,93 |

- Nach 2 000 Schritten hilft die Etappe (mindestens 0,05 mehr) in 7 Paarungen und schadet in keiner (ohne Etappe steht der Roboter dort noch bei höchstens 0,01); nach 20 000 hilft sie in 2 und schadet in 12; nach 100 000 hilft sie in keiner und schadet in 12.
- Stimmt man die Schrittweite auf den Stand nach 100 000 Schritten ab, ist sie dort in keiner Paarung besser (2 gleichauf, 14 schlechter).
- **Ohne Lernen:** Schon die ungelernte Zufallswahl erreicht mit der Etappe zum rechten Tor beim Ziel auf diesem Tor 70 % des Bestmöglichen (ohne Etappe 0,1 %), beim Ziel unten rechts 20 %, oben rechts 26 %.
- **Ziellos zum Ziel** (gerechnet ohne die Begrenzung der Fahrten auf 1000 Schritte): ohne Etappe im Mittel zwischen 652 und 806 Schritte, je nach Ziel. Mit der Etappe zum rechten Tor sind es beim Ziel auf diesem Tor 30, beim Ziel unten links 58 568; mit der Etappe zum linken Tor beim Ziel auf dem rechten Tor 1 322 798.
- **Zusammenhang mit der ziellosen Fahrt** (über 16 Paarungen, keine nachgewiesene Ursache): In 9 Paarungen kommt der ziellose Roboter mit der Etappe später an; in keiner davon lernt er über den Lernverlauf besser. In 7 Paarungen kommt er früher an; in 5 davon lernt er besser.
- **Andere Mengen** (Mittel über den Lernverlauf und die vier Ziele, immer mit Einzelschritten): nur Einzelschritte 0,42; 4 Wege zu den Hallenmitten 0,77; 8 Eigen-Etappen 0,66; 8 zufällige Zielfelder 0,46 bis 0,64; Tor-Etappen 0,57; 4 Wege zu den Toren von überall 0,50; 4 Wege zu den Ecken 0,39.
  Zwei der vier Ziele sind selbst Hallenmitten; auch bei den beiden anderen liegt diese Menge klar vor den reinen Einzelschritten (0,83 und 0,69 statt 0,40 und 0,48).
- **Schneller am Ziel ist nicht alles:** Mit 4 Wegen zu den Ecken kommt man beim Ziel unten rechts ziellos in 156 statt 806 Schritten an und lernt trotzdem schlechter (0,19 statt 0,32).

Die Schnellstarts:

| Schnellstart | Etappe | Ziel | Schritte | mit / ohne |
|---|---|---|---|---|
| Passt | Tor rechts | Halle unten rechts | 2 000 | 83 % / 0 % |
| Passt nicht | Tor rechts | Halle unten links | 20 000 | 0 % / 89 % |
| Früh gut, später nicht | Tor links | Halle unten links | 20 000 | 80 % / 89 % (nach 2 000: 65 % / 1 %) |

## Ehrliche Grenzen

- Die Etappe ist in jedem Feld außer ihrem Zieltor wählbar. Bei Jong, Hester und Stone war eine eingeschränkte Wahl günstiger; hier ist sie nicht gemessen.
- Eine Halle, ein Startfeld, ein Rutschgrad, einfaches Q-Lernen mit Startwerten 0.
- „Spürbar besser“ heißt: mindestens 0,05 mehr. In einer Paarung liegt die Etappe nach 100 000 Schritten um 0,001 vorn.
- Die Erklärung über das ziellose Fahren passt nicht in jedem Fall (2 der 7 früheren Ankünfte lernen trotzdem nicht besser).
- Jong, Hester und Stone haben denselben Mechanismus beschrieben; diese Demo zeigt ihn in einer kleinen Halle mit genauen Zahlen.

## Abgrenzung

- [trefferzeit-demo](https://sebastianhanisch-trefferzeit-demo.streamlit.app/): was die mittlere Zeit bis zum ersten Treffer in Markow-Ketten ist.
- Die beiden anderen Stücke der Reihe: [ob Etappen schneller lernen lassen](https://sebastianhanisch-etappen-lernen-demo.streamlit.app/) und [ob der Roboter die Tore selbst findet](https://sebastianhanisch-etappen-finden-demo.streamlit.app/).

## Literatur

- R. S. Sutton, D. Precup, S. Singh: *Between MDPs and semi-MDPs*, Artificial Intelligence 112, 1999, S. 181–211. Gelesen: Abschnitte 2 bis 8.
- N. K. Jong, T. Hester, P. Stone: *The Utility of Temporal Abstraction in Reinforcement Learning*, AAMAS 2008. Gelesen: ganz.
- M. C. Machado, M. G. Bellemare, M. Bowling: *A Laplacian Framework for Option Discovery in Reinforcement Learning*, ICML 2017. Gelesen: Abschnitte 4 und 5.1.

## Tests

`tests/test_claims.py` prüft die Zahlen dieser README gegen `etn_daten.json` und rechnet einen Teil der Kurven und Trefferzeiten neu. Dazu: Handbeispiel und Kern (`test_algorithm.py`), ein zweiter Rechenweg für die
Zahl der Schritte bis zum Ziel durch Simulation und Iteration (`test_oracle_etappen_nutzen.py`), Verdikte, Randfälle, Presets mit ihrem Verdikt, AppTest, Layout, Footer, Laufzeit-Importe und `modul_frisch`.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `etn_kern.py`, `etn_rng.py` | Halle, Etappen, Lerner, Zufall (SplitMix64) |
| `etn_messung.py` | Abstimmung, Lernläufe, exakte Schritte bis zum Ziel |
| `etn_daten.json` | gemessene Kurven |
| `tools/etn_erzeugen.py` | rechnet `etn_daten.json` neu |
| `etn_evaluation.py` | Verdikte, Zugriff auf die Daten |
| `etn_constants.py`, `etn_presets.py` | Regler-Werte, Presets, Permalink |
| `etn_visualization.py`, `etn_layout.py`, `etn_pdf_export.py` | Abbildungen, fester Kopf, PDF |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit- und Testbibliotheken |
| `.streamlit/config.toml`, `.github/workflows/tests.yml`, `.gitignore` | Einstellungen und CI |

## Bewusst nicht umgesetzt

- Kein Live-Lernen in der App: die Lernkurven sind vorab gemessen und gespeichert.
- Keine Etappen, die nur in der Nähe ihres Ziels wählbar sind.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy, SciPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
