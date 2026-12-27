"""Messungen der Demo: eine Etappe zu einem Tor gegen ohne, dazu die Vergleichsmengen und die Zeit bis zum ersten Treffer.

Genutzt von tools/etn_erzeugen.py (schreibt etn_daten.json), von der App (nur die exakte Trefferzeit) und von den Tests.
Regeln: Schrittweite je Menge und Ziel aus ALPHAS nach der Fläche unter der Lernkurve auf Zufalls-Seed 1 (30 Läufe), gemessen auf Zufalls-Seed 2026
mit 100 Läufen. Gleichstände werden ausgelost. Einheit sind primitive Schritte in der Welt."""

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve

import etn_kern as k
import etn_rng as rng

SCHRITTE = 100_000
ALPHAS = (0.0625, 0.125, 0.25, 0.5, 1.0)
ZIELE = ((7, 9), (9, 9), (2, 9), (9, 3))
STELLEN = (2000, 5000, 20000, 100000)
ABSTIMM_LAEUFE, ABSTIMM_SEED = 30, 1
LAEUFE, SEED = 100, 2026
RAUMMITTEN = ((3, 3), (3, 9), (9, 9), (9, 3))
ECKEN = ((1, 1), (1, 11), (11, 1), (11, 11))

# Vergleichsmengen des Fachteils: alle enthalten die vier Einzelschritte
MENGEN = ("tor_etappen", "wege_tore", "mitten", "ecken", "eigen", "zufall1", "zufall2", "zufall3")


def weg(tor):
    """Name der Menge „Einzelschritte und eine Etappe zum Tor Nummer `tor`“."""
    return "weg%d" % tor


def schluessel(menge_name, ziel):
    return "%s|%d,%d" % (menge_name, ziel[0], ziel[1])


def menge(w, name):
    A = k.aktionen(w)
    von_ueberall = lambda zellen: k.teilziel_optionen(w, [w.s(z) for z in zellen])
    if name == "einzel":
        return A
    if name.startswith("weg") and name[3:].isdigit():
        return A + von_ueberall(k.TUEREN[int(name[3:]):int(name[3:]) + 1])
    if name == "tor_etappen":
        return A + k.tuer_optionen(w)
    if name == "wege_tore":
        return A + von_ueberall(k.TUEREN)
    if name == "mitten":
        return A + von_ueberall(RAUMMITTEN)
    if name == "ecken":
        return A + von_ueberall(ECKEN)
    if name == "eigen":
        return A + k.eigen_optionen(w, 4)[0]
    if name.startswith("zufall"):
        j = int(name[6:])
        return A + k.teilziel_optionen(w, [int(x) for x in rng.rang_auswahl(j, 41, 0, np.arange(w.S), 8)])
    raise ValueError(name)


def optimum(w, ziel):
    A = k.aktionen(w)
    R, F = k.modell(w, A, w.s(ziel))
    return float(k.wert_iteration(R, F, A.init, w.s(ziel))[0][w.s(k.START)])


def lauf(name, ziel, alpha, laeufe=LAEUFE, seed=SEED, schritte=SCHRITTE):
    w = k.Welt()
    e = k.lerne(w, menge(w, name), w.s(ziel), laeufe=laeufe, schritte=schritte, alpha=alpha, seed=seed)
    return e, optimum(w, ziel)


def kennzahlen(e, vopt):
    anteil = e["wert"] / vopt
    punkte = [int(x) for x in e["punkte"]]
    r = {
        "punkte": punkte,
        "median": [round(float(x), 6) for x in np.median(anteil, 0)],
        "q25": [round(float(x), 6) for x in np.quantile(anteil, 0.25, axis=0)],
        "q75": [round(float(x), 6) for x in np.quantile(anteil, 0.75, axis=0)],
        "flaeche": round(k.flaeche(e, vopt), 6),
        "vopt": round(vopt, 9),
    }
    for t in STELLEN:
        if t in punkte:
            r["bei%d" % t] = round(float(np.median(anteil[:, punkte.index(t)])), 6)
    return r


def messe(auftrag):
    name, ziel, alpha, laeufe, seed = auftrag
    e, vopt = lauf(name, ziel, alpha, laeufe, seed)
    return {"menge": name, "ziel": list(ziel), "alpha": alpha, **kennzahlen(e, vopt)}


def kette(w, opt):
    """Markow-Kette des ziellos fahrenden Roboters über (Feld, laufende Etappe): in jeder Entscheidung eine der wählbaren Etappen gleich wahrscheinlich."""
    S, n = w.S, opt.n
    zeilen, spalten, werte = [], [], []
    waehlbar = [np.flatnonzero(opt.init[:, s]) for s in range(S)]
    idx = lambda s, o: S + o * S + s
    for s in range(S):
        quellen = [(idx(s, o), o) for o in range(n) if opt.pol[o, s] >= 0 and opt.beta[o, s] < 1.0] + [(s, None)]
        for zeile, o in quellen:
            for j, g in ([(o, 1.0)] if o is not None else [(int(x), 1.0 / len(waehlbar[s])) for x in waehlbar[s]]):
                a = opt.pol[j, s]
                for s2 in np.flatnonzero(w.P[s, a]):
                    p, b = g * w.P[s, a, s2], opt.beta[j, s2]
                    if b > 0:
                        zeilen.append(zeile)
                        spalten.append(s2)
                        werte.append(p * b)
                    if b < 1:
                        zeilen.append(zeile)
                        spalten.append(idx(s2, j))
                        werte.append(p * (1 - b))
    N = S + n * S
    return sp.csr_matrix((werte, (zeilen, spalten)), shape=(N, N))


def trefferzeit(w, opt, ziel, start=k.START):
    """Mittlere Zahl primitiver Schritte vom Start bis zum ersten Betreten des Ziels bei zufälliger Wahl (exakt, lineares Gleichungssystem)."""
    M = kette(w, opt)
    N = M.shape[0]
    frei = np.ones(N, bool)
    frei[w.s(ziel)::w.S] = False
    f = np.flatnonzero(frei)
    x = spsolve((sp.identity(N, format="csr") - M)[f][:, f].tocsc(), np.ones(len(f)))
    return float(x[int(np.searchsorted(f, w.s(start)))])
