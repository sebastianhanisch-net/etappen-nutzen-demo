"""Kern gegen Handrechnung: Handbeispiel der README (Kette aus drei Feldern), Etappen, Reproduzierbarkeit."""

import numpy as np

import etn_kern as k
import etn_messung as M


def test_hand_example_stage_in_the_wrong_direction_makes_the_way_longer():
    """Kette aus drei Feldern, Ziel rechts, ohne Abrutschen: ziellos von links 6 Schritte, mit der Etappe „nach ganz links“ 9."""
    kette = k.Welt(("wwwww", "w   w", "wwwww"), p=0.0)
    links, mitte, rechts = (kette.s((1, c)) for c in (1, 2, 3))
    A = k.aktionen(kette)
    E = k.teilziel_optionen(kette, [links])
    assert int(E.init[0].sum()) == 2 and not E.init[0, links]
    # Einzelschritte: in jedem Feld vier Züge, zwei davon gegen die Wand
    zweimal = M.trefferzeit(kette, k.Optionen(A.pol[[1, 3]], A.beta[[1, 3]], A.init[[1, 3]], ["ost", "west"]), (1, 3), (1, 1))
    assert np.isclose(zweimal, 6.0)
    mit = M.trefferzeit(kette, k.Optionen(A.pol[[1, 3]], A.beta[[1, 3]], A.init[[1, 3]], ["ost", "west"]) + E, (1, 3), (1, 1))
    assert np.isclose(mit, 9.0)


def test_one_way_stage_leads_to_its_door_from_everywhere(welt):
    for tor in k.TUEREN:
        H = k.teilziel_optionen(welt, [welt.s(tor)])
        ziel = welt.s(tor)
        d = welt.abstaende(ziel)
        for s in range(welt.S):
            if s != ziel:
                assert H.pol[0, s] >= 0 and d[welt.nach[s, H.pol[0, s]]] == d[s] - 1


def test_a_stage_does_not_change_the_optimum(welt):
    for tor in range(4):
        opt = M.menge(welt, M.weg(tor))
        for zelle in ((7, 9), (9, 3)):
            z = welt.s(zelle)
            R, F = k.modell(welt, opt, z)
            assert np.isclose(k.wert_iteration(R, F, opt.init, z)[0][welt.s(k.START)], M.optimum(welt, zelle), atol=1e-7)


def test_all_named_sets_exist(welt):
    for name in ["einzel"] + [M.weg(j) for j in range(4)] + list(M.MENGEN):
        assert M.menge(welt, name).n >= 4


def test_runs_are_reproducible():
    a, _ = M.lauf(M.weg(2), (9, 9), 0.25, laeufe=5, schritte=2000)
    b, _ = M.lauf(M.weg(2), (9, 9), 0.25, laeufe=5, schritte=2000)
    assert np.array_equal(a["wert"], b["wert"])
