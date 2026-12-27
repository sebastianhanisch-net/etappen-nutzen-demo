"""Hilft eine Etappe oder schadet sie? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein Roboter lernt in einem Lager mit vier Hallen den Weg zu einem Ziel. Zu den Einzelschritten kommt eine einzige Etappe „fahre zu diesem Tor“.
Die Lernkurven liegen in etn_daten.json (Neuberechnung: tools/etn_erzeugen.py); live gerechnet wird nur die exakte Zahl der Schritte bis zum Ziel.

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")       # ein BLAS-Thread vor dem ersten numpy-Import: gleiche Rundung auf jedem Rechner
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import etn_constants as C
import etn_evaluation as ev
import etn_kern as k
import etn_messung as M
from etn_layout import dunkles_design, kopf_css
from etn_pdf_export import bericht
from etn_presets import (
    init_session_state_defaults,
    load_permalink_settings,
    sidebar_presets,
    sync_query_params,
)
from etn_visualization import figur_halle, figur_kurven

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Hilft eine Etappe oder schadet sie? – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _daten():
    return ev.lade_daten()


@st.cache_data(show_spinner=False, max_entries=40)
def _trefferzeit(menge, ziel):
    w = k.Welt()
    return M.trefferzeit(w, M.menge(w, menge), ziel)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in etn_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🚪 Hilft eine Etappe oder schadet sie?")
st.markdown(
    """
Ein Roboter lernt in einem Lager mit **vier Hallen** den Weg zu einem Ziel. Zu den **Einzelschritten** bekommt er **eine** fertige **Etappe**: „fahre zu diesem Tor“.
Die Frage: **Lernt er dadurch schneller**, und wovon hängt das ab?

Weiter unten: die Lernkurven, die **Kernfrage**, **alle 16 Paarungen**, **andere Etappenmengen**, **Wo die Annahmen enden** und die **Mathematische Formulierung**. Ohne Formeln erklärt es „💬 In einfachen Worten“.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/etappen-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein Roboter soll in einem Lager den Weg zu einem Ziel lernen und kennt den Grundriss nicht. Neben einzelnen Zügen bekommt er eine fertige **Etappe**: den Weg zu einem Tor. Er kann sie in jedem Feld wählen, außer am Tor selbst. Solange er noch nichts gelernt hat, wählt er zufällig, und die Etappe verschiebt, wo er dabei hinkommt. Liegt das Ziel am Weg oder nahe beim Tor, findet er es oft früher. Liegt es weit davon, zieht ihn die Etappe immer wieder weg. Ein Teil des Vorsprungs am Anfang entsteht ohne jedes Lernen. Die Demo zeigt an einer kleinen Halle, wann die Etappe hilft und wann sie bremst.

        """
    )
# erklaerseite:einfach:end

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    tor = st.selectbox("Etappe zum", list(C.TOR_NAMEN), format_func=C.TOR_NAMEN.get, key="tor_wahl", help="Zu welchem der vier Tore die eine Etappe führt. Sie ist in jedem Feld außer diesem Tor wählbar.")
    ziel = st.selectbox("Ziel", list(C.ZIEL_NAMEN), format_func=C.ZIEL_NAMEN.get, key="ziel_wahl", help="Wo das Ziel Z liegt. Der Start S ist immer oben links.")
    t = st.select_slider("Gelernte Schritte", options=C.SCHRITTE_WAHL, format_func=ev.zahl, key="schritte_wahl",
                         help="Nach wie vielen Schritten in der Halle verglichen wird. Auch ein Schritt innerhalb der Etappe zählt.")

t = int(t)
sync_query_params({"tor_wahl": tor, "ziel_wahl": ziel, "schritte_wahl": t})
daten = _daten()
zelle = C.ZIEL_ZELLEN[ziel]
menge = M.weg(int(tor))
mit, ohne = ev.wert(daten, menge, ziel, t), ev.wert(daten, "einzel", ziel, t)
zeit_mit, zeit_ohne = _trefferzeit(menge, zelle), _trefferzeit("einzel", zelle)

with st.expander("So funktioniert eine Etappe", expanded=True):
    links, rechts = st.columns([1, 1])
    with links:
        st.plotly_chart(figur_halle(int(tor), zelle), width="stretch", key="bild_halle")
        st.caption(f"Pfeile: die Etappe zum {C.TOR_NAMEN[tor]} (grün). S Start, Z Ziel.")
    with rechts:
        st.markdown(
            """
Eine **Etappe** (Fachwort: *Option*) ist ein fertiges Teilstück: Wählt der Roboter sie, folgt er den Pfeilen, bis er am Tor ist. Er wählt sie wie einen einzelnen Zug und lernt ihren Wert,
wenn sie endet.

Belohnt wird nur die Ankunft am Ziel. Am Anfang weiß der Roboter nichts und wählt ziellos, mal einen Zug, mal die Etappe. Die Etappe verschiebt also, **wo** er dabei hinkommt:
Liegt das Ziel am Weg oder nahe beim Tor, findet er es oft früher. Liegt es weit davon, zieht ihn die Etappe immer wieder weg.

Die Halle ist **rutschig**: In 2 von 3 Fällen fährt er wie gewählt, sonst in eine der drei anderen Richtungen.
            """
        )

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
st.markdown(f"Etappe zum **{C.TOR_NAMEN[tor]}**, Ziel **{C.ZIEL_NAMEN[ziel]}**, verglichen nach **{ev.zahl(t)} Schritten** (Median über {daten['meta']['laeufe']} Lernläufe).")
m1, m2 = st.columns(2)
m1.metric("Ohne die Etappe", ev.prozent(ohne), help="Anteil am Bestmöglichen, den das Gelernte erreicht.")
m2.metric("Mit der Etappe", ev.prozent(mit), delta=f"{round(100 * (mit - ohne)):+d} Punkte")
m3, m4 = st.columns(2)
m3.metric("Schritte ziellos, ohne", ev.zahl(zeit_ohne),
          help="Mittlere Zahl der Schritte vom Start bis zum ersten Betreten des Ziels, wenn der Roboter jedes Mal zufällig wählt. Exakt gerechnet.")
m4.metric("Schritte ziellos, mit", ev.zahl(zeit_mit), delta=f"{'-' if zeit_mit < zeit_ohne else '+'}{ev.zahl(abs(zeit_mit - zeit_ohne))} Schritte", delta_color="inverse")

kurven = {"ohne": ev.kurve(daten, "einzel", ziel), "mit": ev.kurve(daten, menge, ziel)}
st.plotly_chart(figur_kurven(kurven, t), width="stretch", key="bild_kurven")
st.caption("Median der Läufe; die Flächen zeigen die mittlere Hälfte der Läufe. Die Schritte-Achse ist gestaucht (logarithmisch).")
pdf_bereich = st.container()

st.markdown("---")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Hilft die Etappe?")
art, text = ev.verdict_etappe(mit, ohne, t)
getattr(st, art)(text)
art2, text2 = ev.verdict_trefferzeit(zeit_mit, zeit_ohne)
getattr(st, art2)(text2)

st.markdown("---")

# --- Alle Paarungen -------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Alle 16 Paarungen aus Tor und Ziel")
zeilen = ev.zeilen_alle(daten, t)
kopf = "| Etappe zum | " + " | ".join(C.ZIEL_NAMEN.values()) + " |\n|---|" + "---|" * len(C.ZIEL_NAMEN) + "\n"
rumpf = []
for tt in C.TOR_NAMEN:
    zellen_md = []
    for z in zeilen:
        if z["tor"] == tt:
            s = f"{ev.prozent(z['mit'])} / {ev.prozent(z['ohne'])}"
            zellen_md.append(f"**{s}**" if (tt, z["ziel"]) == (tor, ziel) else s)
    rumpf.append(f"| {C.TOR_NAMEN[tt]} | " + " | ".join(zellen_md) + " |")
st.markdown(kopf + "\n".join(rumpf))
st.caption("Je Feld: Anteil am Bestmöglichen **mit / ohne** die Etappe nach der gewählten Zahl von Schritten.")
art, text = ev.verdict_alle(zeilen, t)
getattr(st, art)(text)
frueh_besser, frueh, spaet_besser, spaet = ev.frueher_und_besser(daten)
st.markdown(
    f"**Womit hängt das zusammen?** In {spaet} Paarungen kommt der ziellose Roboter mit der Etappe **später** ans Ziel: In {spaet_besser or 'keiner'} davon lernt er besser. In {frueh} Paarungen kommt er **früher** an: "
    f"In {frueh_besser} davon lernt er besser. „Besser“ meint hier über den ganzen Lernverlauf."
)

st.markdown("---")

# --- Andere Mengen ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Und mit mehreren Etappen?")
reihe = sorted(C.MENGEN_NAMEN, key=lambda m: -ev.flaechen_mittel(daten, m))
st.markdown(
    "| Etappenmenge (immer mit Einzelschritten) | Mittel über den Lernverlauf |\n|---|---|\n"
    + "\n".join(f"| {C.MENGEN_NAMEN[m]} | {ev.prozent(ev.flaechen_mittel(daten, m))} |" for m in reihe)
)
st.caption(
    "Anteil am Bestmöglichen, gemittelt über alle Messpunkte von 500 bis 100 000 Schritten (frühe Schritte zählen stärker, weil die Messpunkte dort dichter liegen) und über die vier Ziele. "
    f"Mit 4 Wegen zu den Ecken kommt man beim Ziel unten rechts ziellos viel schneller hin ({ev.zahl(_trefferzeit('ecken', (9, 9)))} statt {ev.zahl(_trefferzeit('einzel', (9, 9)))} Schritte) "
    f"und lernt trotzdem schlechter ({ev.prozent(ev.kurve(daten, 'ecken', '99')['flaeche'])} statt {ev.prozent(ev.kurve(daten, 'einzel', '99')['flaeche'])}): "
    "Schneller am Ziel zu sein ist wichtig, aber nicht alles. "
    "Zwei der vier Ziele sind selbst Hallenmitten; dort führt eine der Etappen zu den Hallenmitten genau ins Ziel."
)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was das bedeutet |
|---|---|
| **Die Etappe ist in jedem Feld außer ihrem Zieltor wählbar** | Bei Jong, Hester und Stone war eine eingeschränkte Wahl günstiger; hier ist sie nicht gemessen. |
| **Ein Teil des Vorsprungs braucht kein Lernen** | Schon die ungelernte Zufallswahl erreicht mit der Etappe zum rechten Tor beim Ziel auf diesem Tor 70 % des Bestmöglichen (ohne Etappe 0,1 %). |
| **Eine Halle, ein Startfeld** | Andere Grundrisse, Starts und Rutschgrade sind nicht gemessen. |
| **Einfaches Lernen, Werte starten bei null** | Andere Lernverfahren und Startwerte sind hier nicht gemessen. |
| **Die Etappe ist fertig vorgegeben** | Woher sie kommt, ist hier nicht Thema. |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/etappen-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind eine Halle mit rutschigen Zügen, ein Ziel und eine Etappe zu einem Tor. Gesucht ist, was der Roboter in jedem Feld tun soll, und was die Etappe an seiner ziellosen Fahrt ändert.

| Symbol | Bedeutung |
|---|---|
| $s$, $s'$ | Feld der Halle; Feld, in dem eine Etappe endet |
| $o$, $\pi_o$, $\beta_o$ | Wahl (Zug oder Etappe), ihr Vorgehen und ihr Abbruch |
| $\gamma = 0{,}9$ | Abzinsung je Schritt |
| $Q(s,o)$ | gelernter Wert der Wahl im Feld, Start 0 |
| $\alpha$ | Schrittweite, je Menge und Ziel abgestimmt |
| $\tau$, $r$ | Dauer der Etappe in Schritten, abgezinster Lohn unterwegs |
| $h(s)$ | mittlere Schritte bis zum Ziel bei zufälliger Wahl |

        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Lernen am Ende einer Etappe** (ein Zug ist eine Etappe der Länge 1):
$$Q(s,o) \leftarrow Q(s,o) + \alpha\,\big[\,r + \gamma^{\tau} \max_{o'} Q(s',o') - Q(s,o)\,\big]$$

**Ziellose Fahrt:** In jeder Entscheidung wird gleich wahrscheinlich eine wählbare Etappe oder ein Zug genommen. Die mittleren Schritte bis zum Ziel erfüllen für die Kette über
(Feld, laufende Etappe) das lineare Gleichungssystem $h = 1 + P h$ mit $h = 0$ am Ziel; das wird exakt gelöst.
        """
    )
    st.markdown(
        """
**Literatur.** R. S. Sutton, D. Precup, S. Singh: *Between MDPs and semi-MDPs*, Artificial Intelligence 112, 1999, S. 181–211 (gelesen: Abschnitte 2 bis 8; Halle, Etappen, Lernregel).
N. K. Jong, T. Hester, P. Stone: *The Utility of Temporal Abstraction in Reinforcement Learning*, AAMAS 2008 (gelesen: ganz): Auch dort lernt ein Roboter mit richtigen, überall wählbaren Etappen schlechter, weil die
Zufallszüge an deren Zielen landen.
M. C. Machado, M. G. Bellemare, M. Bowling: *A Laplacian Framework for Option Discovery in Reinforcement Learning*, ICML 2017 (gelesen: Abschnitte 4 und 5.1; Eigen-Etappen).
"""
    )

with pdf_bereich:
    zeilen_pdf = [("Etappe zum", C.TOR_NAMEN[tor]), ("Ziel", C.ZIEL_NAMEN[ziel]), ("Gelernte Schritte", ev.zahl(t)), ("Ohne die Etappe", ev.prozent(ohne)),
                  ("Mit der Etappe", ev.prozent(mit)), ("Ziellos zum Ziel, ohne", f"{ev.zahl(zeit_ohne)} Schritte"), ("Ziellos zum Ziel, mit", f"{ev.zahl(zeit_mit)} Schritte")]
    stand = (tor, ziel, t)
    if st.button("📄 PDF erstellen", key="pdf_knopf"):
        verdikte = [ev.verdict_etappe(mit, ohne, t)[1], ev.verdict_trefferzeit(zeit_mit, zeit_ohne)[1], ev.verdict_alle(zeilen, t)[1]]
        st.session_state["pdf"] = (bericht("Hilft eine Etappe oder schadet sie?", zeilen_pdf, verdikte), stand)
    if st.session_state.get("pdf", (None, None))[1] == stand:
        st.download_button("📥 PDF herunterladen", st.session_state["pdf"][0], file_name="etappen-nutzen.pdf", mime="application/pdf", key="pdf_laden")

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
