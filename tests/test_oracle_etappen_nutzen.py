"""Orakel: die exakte Zahl der Schritte bis zum Ziel gegen eine unabhängige Simulation der ziellosen Fahrt.

Die Simulation würfelt Zug für Zug mit einem eigenen Zufallsgenerator (random), ohne Kette und Gleichungslöser des Kerns."""

import random

import numpy as np

import etn_kern as k
import etn_messung as M


def _simuliere(welt, opt, ziel, fahrten, seed):
    zufall = random.Random(seed)
    summe = 0
    start = welt.s(k.START)
    for _ in range(fahrten):
        s, o, t = start, None, 0
        while s != ziel:
            if o is None:
                o = zufall.choice([j for j in range(opt.n) if opt.init[j, s]])
            a = int(opt.pol[o, s])
            if zufall.random() < welt.p:
                a = zufall.choice([b for b in range(4) if b != a])
            s = int(welt.nach[s, a])
            t += 1
            if zufall.random() < opt.beta[o, s]:
                o = None
        summe += t
    return summe / fahrten


def test_hitting_time_matches_simulation_with_and_without_a_stage(welt):
    ziel = (7, 9)
    for name, fahrten in (("einzel", 1500), (M.weg(2), 4000)):
        opt = M.menge(welt, name)
        exakt = M.trefferzeit(welt, opt, ziel)
        sim = _simuliere(welt, opt, welt.s(ziel), fahrten, seed=5)
        assert abs(sim - exakt) / exakt < 0.1, (name, sim, exakt)


def test_hitting_time_without_stages_matches_step_by_step_iteration(welt):
    """Zweiter Rechenweg: h = 1 + P h iteriert statt gelöst."""
    ziel = welt.s((9, 9))
    P = welt.P.mean(axis=1)
    h = np.zeros(welt.S)
    for _ in range(40000):
        neu = 1.0 + P @ h
        neu[ziel] = 0.0
        if np.max(np.abs(neu - h)) < 1e-9:
            break
        h = neu
    assert np.isclose(neu[welt.s(k.START)], M.trefferzeit(welt, M.menge(welt, "einzel"), (9, 9)), rtol=1e-5)
