"""Die Zahlen der README gegen etn_daten.json; ein Teil wird neu gerechnet."""

import numpy as np

import etn_constants as C
import etn_evaluation as ev
import etn_kern as k
import etn_messung as M

ZIELE = ("79", "99", "29", "93")
MIT_2000 = [[0.00, 0.00, 0.73, 0.00], [0.00, 0.00, 0.00, 0.65], [0.88, 0.83, 0.32, 0.00], [0.03, 0.45, 0.01, 0.20]]
OHNE_2000 = [0.00, 0.00, 0.01, 0.01]
MIT_ENDE = [[0.89, 0.82, 0.92, 0.00], [0.00, 0.00, 0.00, 0.89], [0.88, 0.81, 0.43, 0.00], [0.28, 0.60, 0.01, 0.45]]
OHNE_ENDE = [0.90, 0.90, 0.92, 0.93]


def _tabelle(daten, t):
    return [[round(ev.wert(daten, M.weg(j), z, t), 2) for z in ZIELE] for j in range(4)]


def test_readme_tables(daten):
    assert _tabelle(daten, 2000) == MIT_2000 and _tabelle(daten, 100000) == MIT_ENDE
    assert [round(ev.wert(daten, "einzel", z, 2000), 2) for z in ZIELE] == OHNE_2000
    assert [round(ev.wert(daten, "einzel", z, 100000), 2) for z in ZIELE] == OHNE_ENDE


def test_readme_counts_of_pairs(daten):
    assert ev.zaehlung(ev.zeilen_alle(daten, 2000)) == (7, 9, 0)
    assert ev.zaehlung(ev.zeilen_alle(daten, 20000)) == (2, 2, 12)
    hilft, kaum, schadet = ev.zaehlung(ev.zeilen_alle(daten, 100000))
    assert (hilft, schadet) == (0, 12)
    vorn = [z["mit"] - z["ohne"] for z in ev.zeilen_alle(daten, 100000) if z["mit"] > z["ohne"]]
    assert len(vorn) == 1 and vorn[0] < 0.0015


def test_readme_step_size_tuned_for_the_end(daten):
    diff = [daten["endwert"][M.schluessel(M.weg(j), C.ZIEL_ZELLEN[z])]["bei100000"] - daten["endwert"][M.schluessel("einzel", C.ZIEL_ZELLEN[z])]["bei100000"]
            for j in range(4) for z in ZIELE]
    lagen = [ev.lage(d, 0.0) for d in diff]
    assert (lagen.count("hilft"), lagen.count("kaum"), lagen.count("schadet")) == (0, 2, 14) and max(diff) <= 0


def test_readme_hitting_times(daten):
    zeit = lambda menge, z: daten["trefferzeit"][M.schluessel(menge, z)]
    ohne = [zeit("einzel", C.ZIEL_ZELLEN[z]) for z in ZIELE]
    assert round(min(ohne)) == 652 and round(max(ohne)) == 806
    assert round(zeit(M.weg(2), (7, 9))) == 30 and round(zeit(M.weg(2), (9, 3))) == 58568 and round(zeit(M.weg(1), (7, 9))) == 1322798
    assert round(zeit("ecken", (9, 9))) == 156 and round(zeit("einzel", (9, 9))) == 806
    assert ev.frueher_und_besser(daten) == (5, 7, 0, 9)


def test_readme_other_sets(daten):
    mittel = {m: round(ev.flaechen_mittel(daten, m), 2) for m in C.MENGEN_NAMEN}
    assert mittel["einzel"] == 0.42 and mittel["mitten"] == 0.77 and mittel["eigen"] == 0.66 and mittel["tor_etappen"] == 0.57
    assert mittel["wege_tore"] == 0.50 and mittel["ecken"] == 0.39
    zufall = [mittel["zufall%d" % j] for j in (1, 2, 3)]
    assert (min(zufall), max(zufall)) == (0.46, 0.64)
    f = lambda m, z: round(ev.kurve(daten, m, z)["flaeche"], 2)
    assert (f("mitten", "79"), f("mitten", "29"), f("einzel", "79"), f("einzel", "29")) == (0.83, 0.69, 0.40, 0.48)
    assert (f("ecken", "99"), f("einzel", "99")) == (0.19, 0.32)


def test_readme_presets_table(daten):
    p = C.PRESETS
    paar = lambda name, t=None: tuple(round(100 * ev.wert(daten, m, p[name]["ziel"], t or p[name]["schritte"])) for m in (M.weg(int(p[name]["tor"])), "einzel"))
    assert paar("Passt") == (83, 0) and paar("Passt nicht") == (0, 89)
    assert paar("Früh gut, später nicht") == (80, 89) and paar("Früh gut, später nicht", 2000) == (65, 1)


def test_stored_curve_and_times_can_be_recomputed(daten, welt):
    name = M.weg(2)
    kv = daten["haupt"][M.schluessel(name, (9, 9))]
    e, vopt = M.lauf(name, (9, 9), kv["alpha"], schritte=5000)
    median = np.median(e["wert"] / vopt, 0)
    for t in (2000, 5000):
        i = [int(x) for x in e["punkte"]].index(t)
        assert abs(median[i] - kv["bei%d" % t]) < 1e-5
    for menge, z in (("einzel", (9, 9)), (M.weg(2), (9, 3)), (M.weg(1), (7, 9))):
        exakt = M.trefferzeit(welt, M.menge(welt, menge), z)
        assert abs(exakt - daten["trefferzeit"][M.schluessel(menge, z)]) / exakt < 1e-6


def _ungelernt(welt, opt, ziel):
    """Exakter Anteil am Bestmöglichen, wenn noch nichts gelernt ist: jede wählbare Etappe gleich wahrscheinlich."""
    z = welt.s(ziel)
    R, F = k.modell(welt, opt, z)
    gew = opt.init.T.astype(float)
    gew /= gew.sum(1, keepdims=True)
    return float(k.wert_gemischt(R, F, gew, z)[welt.s(k.START)]) / M.optimum(welt, ziel)


def test_readme_share_without_any_learning(welt):
    rechts = M.menge(welt, "weg2")
    assert [round(100 * _ungelernt(welt, rechts, z)) for z in ((7, 9), (9, 9), (2, 9))] == [70, 20, 26]
    assert round(100 * _ungelernt(welt, M.menge(welt, "einzel"), (7, 9)), 1) == 0.1
