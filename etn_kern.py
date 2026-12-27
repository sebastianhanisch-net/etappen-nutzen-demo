"""Messkern der Linie "Lernen in Etappen" (Phase 0): Vier-Räume-Lager, Etappen (Optionen), exakte Löser und Lerner.

Zufall: SplitMix64 (etn_rng.py). Kein numpy.default_rng.
Welt nach Sutton, Precup, Singh (1999), Abschnitt 3: 13 x 13 mit Wänden, 104 freie Zellen, gewählte Richtung mit 2/3, sonst je 1/9 eine der drei anderen.
Belohnung +1 beim Betreten des Ziels, sonst 0, gamma = 0,9.
Einheit aller Lernvergleiche: PRIMITIVE Schritte in der Welt (nicht Episoden, nicht Updates)."""

from collections import deque

import numpy as np

import etn_rng as rng

GAMMA = 0.9
LAYOUT = (
    "wwwwwwwwwwwww",
    "w     w     w",
    "w     w     w",
    "w           w",
    "w     w     w",
    "w     w     w",
    "ww wwww     w",
    "w     www www",
    "w     w     w",
    "w     w     w",
    "w           w",
    "w     w     w",
    "wwwwwwwwwwwww",
)
TUEREN = ((3, 6), (6, 2), (7, 9), (10, 6))
START = (1, 1)
ZIEL_TUER = (7, 9)     # G1: Ziel auf einer Tür (Ziel einer Etappe)
ZIEL_RAUM = (9, 9)     # G2: Ziel mitten in einem Raum
_D = ((-1, 0), (0, 1), (1, 0), (0, -1))

ST_ERKUNDEN, ST_AKTION, ST_RUTSCH, ST_WAHL, ST_PRIO, ST_REPLAY, ST_WALK = 31, 32, 33, 34, 35, 36, 37


class Welt:
    def __init__(self, layout=LAYOUT, p=1.0 / 3.0):
        self.zellen = [(r, c) for r, z in enumerate(layout) for c, x in enumerate(z) if x == " "]
        self.index = {z: i for i, z in enumerate(self.zellen)}
        self.S = len(self.zellen)
        self.p = p
        self.nach = np.array([[self.index.get((r + dr, c + dc), i) for dr, dc in _D] for i, (r, c) in enumerate(self.zellen)])
        W = np.full((4, 4), p / 3.0)
        np.fill_diagonal(W, 1.0 - p)
        self.W = W
        self.P = np.zeros((self.S, 4, self.S))
        for a in range(4):
            for d in range(4):
                np.add.at(self.P[:, a, :], (np.arange(self.S), self.nach[:, d]), W[a, d])

    def s(self, zelle):
        return self.index[tuple(zelle)]

    def nachbarn(self, s):
        return sorted({int(x) for x in self.nach[s] if x != s})

    def abstaende(self, ziel, erlaubt=None):
        """Schritte bis ziel über die reine Geometrie (nur durch erlaubte Zellen); -1 = nicht erreichbar."""
        d = np.full(self.S, -1)
        d[ziel] = 0
        q = deque([ziel])
        while q:
            x = q.popleft()
            for y in self.nachbarn(x):
                if d[y] < 0 and (erlaubt is None or erlaubt[y]):
                    d[y] = d[x] + 1
                    q.append(y)
        return d

    def raeume(self, tueren=TUEREN):
        """Liste der Räume (Mengen von Zustandsnummern) ohne die Türzellen."""
        sperre = {self.s(t) for t in tueren}
        rest, raeume = set(range(self.S)) - sperre, []
        while rest:
            q, raum = [min(rest)], set()
            while q:
                x = q.pop()
                if x in raum:
                    continue
                raum.add(x)
                q.extend(y for y in self.nachbarn(x) if y not in sperre and y not in raum)
            rest -= raum
            raeume.append(raum)
        return raeume


class Optionen:
    """Menge von Etappen: pol[o, s] Aktion (-1 = nicht definiert), beta[o, s] Abbruchwahrscheinlichkeit beim Ankommen in s, init[o, s] wählbar in s."""

    def __init__(self, pol, beta, init, namen):
        self.pol, self.beta, self.init, self.namen = np.asarray(pol), np.asarray(beta, float), np.asarray(init, bool), list(namen)

    @property
    def n(self):
        return len(self.namen)

    def __add__(self, o):
        return Optionen(np.vstack([self.pol, o.pol]), np.vstack([self.beta, o.beta]), np.vstack([self.init, o.init]), self.namen + o.namen)

    def teil(self, idx):
        return Optionen(self.pol[idx], self.beta[idx], self.init[idx], [self.namen[i] for i in idx])


def aktionen(w):
    pol = np.repeat(np.arange(4)[:, None], w.S, axis=1)
    return Optionen(pol, np.ones((4, w.S)), np.ones((4, w.S), bool), ["N", "O", "S", "W"])


def _kuerzeste_aktion(w, d, s):
    for a in range(4):
        t = w.nach[s, a]
        if t != s and d[t] >= 0 and d[t] == d[s] - 1:
            return a
    return -1


def _kuerzeste_ohne_stolpern(w, raum, d, andere):
    """Sutton u. a. (1999), Abschnitt 3: kürzester Weg im Raum zum Zieltor, unter den kürzesten Wegen der mit der kleinsten Gefahr,
    ins andere Tor zu geraten (Wahrscheinlichkeit unter Rutschen; Gleichstand: N, O, S, W)."""
    zellen = sorted(raum, key=lambda s: (d[s], s))
    kand = {s: [a for a in range(4) if w.nach[s, a] != s and d[w.nach[s, a]] == d[s] - 1] for s in zellen}
    u = np.zeros(w.S)
    u[andere] = 1.0
    zug = {s: kand[s][0] for s in zellen}
    for _ in range(100000):
        aenderung = 0.0
        for s in zellen:
            werte = [float(w.P[s, a] @ u) for a in kand[s]]
            j = int(np.argmin(np.round(werte, 12)))
            aenderung = max(aenderung, abs(werte[j] - u[s]))
            u[s], zug[s] = werte[j], kand[s][j]
        if aenderung < 1e-14:
            break
    return zug


def tuer_optionen(w, tueren=TUEREN):
    """Die acht Etappen des Aufsatzes: aus jedem Raum (und von der jeweils anderen Tür) zu einer seiner beiden Türen. Ende: außerhalb des Raums."""
    raeume, tids = w.raeume(tueren), [w.s(t) for t in tueren]
    pol, beta, init, namen = [], [], [], []
    for r, raum in enumerate(raeume):
        an = [t for t in tids if any(x in raum for x in w.nachbarn(t))]
        for ziel in an:
            andere = [t for t in an if t != ziel]
            erlaubt = np.zeros(w.S, bool)
            erlaubt[list(raum) + [ziel]] = True
            d = w.abstaende(ziel, erlaubt)
            p, b, i = np.full(w.S, -1), np.ones(w.S), np.zeros(w.S, bool)
            zuege = _kuerzeste_ohne_stolpern(w, raum, d, andere[0])
            for s in raum:
                p[s], b[s], i[s] = zuege[s], 0.0, True
            for t in andere:
                nach_innen = [a for a in range(4) if w.nach[t, a] in raum]
                p[t], i[t] = min(nach_innen, key=lambda a: d[w.nach[t, a]]), True
            pol.append(p); beta.append(b); init.append(i); namen.append("R%d→T%d" % (r, tids.index(ziel)))
    return Optionen(pol, beta, init, namen)


def teilziel_optionen(w, ziele, weite=None):
    """Je Teilziel eine Etappe auf kürzestem Weg dorthin; wählbar in allen Zellen (oder bis `weite` Schritte entfernt). Ende am Teilziel."""
    pol, beta, init, namen = [], [], [], []
    for g in ziele:
        d = w.abstaende(g)
        drin = (d > 0) & (True if weite is None else d <= weite)
        p = np.array([_kuerzeste_aktion(w, d, s) if drin[s] else -1 for s in range(w.S)])
        b = np.where(drin, 0.0, 1.0)
        pol.append(p); beta.append(b); init.append(drin); namen.append("zu %d,%d" % w.zellen[g])
    return Optionen(pol, beta, init, namen)


def zwischenzentralitaet(n, nachbarn):
    """Brandes: Anteil kürzester Wege durch jeden Knoten (ungerichtet, ungewichtet, ohne Endpunkte)."""
    c = np.zeros(n)
    for q in range(n):
        stapel, vor, sigma, dist = [], [[] for _ in range(n)], np.zeros(n), np.full(n, -1)
        sigma[q], dist[q] = 1, 0
        schlange = deque([q])
        while schlange:
            v = schlange.popleft()
            stapel.append(v)
            for u in nachbarn[v]:
                if dist[u] < 0:
                    dist[u] = dist[v] + 1
                    schlange.append(u)
                if dist[u] == dist[v] + 1:
                    sigma[u] += sigma[v]
                    vor[u].append(v)
        delta = np.zeros(n)
        while stapel:
            u = stapel.pop()
            for v in vor[u]:
                delta[v] += sigma[v] / sigma[u] * (1 + delta[u])
            if u != q:
                c[u] += delta[u]
    return c / 2.0


def lokale_maxima(werte, nachbarn, k=None, knoten=None):
    """Knoten mit höherem Wert als alle Nachbarn (Şimşek und Barto 2008), die k größten."""
    knoten = range(len(werte)) if knoten is None else knoten
    m = [s for s in knoten if nachbarn[s] and all(werte[s] >= werte[u] - 1e-9 for u in nachbarn[s])]
    m.sort(key=lambda s: (-round(float(werte[s]), 9), s))
    return m if k is None else m[:k]


def eigen_optionen(w, k, gamma_e=0.999):
    """Eigenoptions (Machado u. a. 2017): Eigenvektoren 2..k+1 des normierten Graph-Laplace, je Vorzeichen eine Etappe.
    Ziel jeder Etappe: Summe der Differenzen e(s') - e(s); Ende, sobald kein Zug mehr etwas bringt. Deterministische Geometrie."""
    A = np.zeros((w.S, w.S))
    for s in range(w.S):
        A[s, w.nachbarn(s)] = 1.0
    D = A.sum(1)
    L = np.eye(w.S) - A / np.sqrt(np.outer(D, D))
    wert, vek = np.linalg.eigh(L)
    pol, beta, init, namen = [], [], [], []
    for j in range(1, k + 1):
        e = vek[:, j].copy()
        e *= np.sign(e[np.argmax(np.abs(np.round(e, 8)))])
        for vz in (1.0, -1.0):
            x = np.round(vz * e, 10)
            v = np.zeros(w.S)
            for _ in range(2000):
                q = x[w.nach] - x[:, None] + gamma_e * v[w.nach]
                neu = np.maximum(0.0, q.max(1))
                if np.max(np.abs(neu - v)) < 1e-12:
                    break
                v = neu
            q = x[w.nach] - x[:, None] + gamma_e * v[w.nach]
            drin = q.max(1) > 1e-9
            p = np.where(drin, np.argmax(np.round(q, 9), axis=1), -1)
            pol.append(p); beta.append(np.where(drin, 0.0, 1.0)); init.append(drin); namen.append("e%d%s" % (j, "+" if vz > 0 else "-"))
    return Optionen(pol, beta, init, namen), wert[: k + 1]


# ------------------------------------------------------------------ exakte Löser

def modell(w, opt, ziel, gamma=GAMMA):
    """Exaktes Etappenmodell je (o, s): R erwarteter abgezinster Ertrag, F[o, s, x] abgezinste Endverteilung. Ziel ist Endzustand."""
    S = w.S
    R, F = np.zeros((opt.n, S)), np.zeros((opt.n, S, S))
    for o in range(opt.n):
        d = np.flatnonzero(opt.pol[o] >= 0)
        d = d[d != ziel]
        P = w.P[d, opt.pol[o, d]]                      # (|d|, S)
        b = opt.beta[o].copy()
        b[ziel] = 1.0
        weiter = P * (1.0 - b)[None, :]
        assert np.all(np.delete(weiter, d, axis=1) == 0.0), "Etappe läuft in einen Zustand ohne Aktion: " + opt.namen[o]
        A = np.eye(len(d)) - gamma * weiter[:, d]
        R[o, d] = np.linalg.solve(A, P[:, ziel])
        ende = P * b[None, :]
        ende[:, ziel] = 0.0                            # nach dem Ziel kommt nichts mehr
        F[o, d] = np.linalg.solve(A, gamma * ende)
    return R, F


def wert_iteration(R, F, init, ziel, tol=1e-10, v0=0.0, max_iter=10000):
    """V über die Etappen; gibt V, Zahl der Durchläufe und den Verlauf der größten Abweichung vom Endwert zurück."""
    V = np.full(F.shape[1], v0)
    V[ziel] = 0.0
    verlauf = []
    for k in range(1, max_iter + 1):
        Q = R + F @ V
        neu = np.where(init, Q, -np.inf).max(0)
        neu[ziel] = 0.0
        verlauf.append(neu.copy())
        if np.max(np.abs(neu - V)) < tol:
            return neu, k, verlauf
        V = neu
    return V, max_iter, verlauf


def wert_der_wahl(R, F, wahl, ziel):
    """Exakter Wert, wenn in jedem Entscheidungszustand s die Etappe wahl[s] bis zu ihrem Ende läuft. wahl: (..., S)."""
    S = F.shape[1]
    s = np.arange(S)
    Rw = R[wahl, s]
    Fw = F[wahl, s]
    Fw[..., ziel, :] = 0.0
    Rw = Rw.copy()
    Rw[..., ziel] = 0.0
    return np.linalg.solve(np.eye(S) - Fw, Rw[..., None])[..., 0]


def wert_gemischt(R, F, gew, ziel):
    """Exakter Wert, wenn in jedem Entscheidungszustand s die Etappe o mit Wahrscheinlichkeit gew[..., s, o] gewählt wird."""
    S = F.shape[1]
    Fw = np.einsum("...so,osx->...sx", gew, F)
    Rw = np.einsum("...so,os->...s", gew, R)
    Fw[..., ziel, :] = 0.0
    Rw[..., ziel] = 0.0
    return np.linalg.solve(np.eye(S) - Fw, Rw[..., None])[..., 0]


# ------------------------------------------------------------------ Lerner (vektorisiert über N Läufe)

def lerne(w, opt, ziel, laeufe=100, schritte=100_000, alpha=0.25, eps=0.1, q0=0.0, intra=False, unterbrechen=False,
          replay=0, start=START, gamma=GAMMA, messpunkte=None, seed=2026, max_episode=1000, modelle=None):
    """Q-Lernen über die Etappen `opt` (SMDP-Update am Etappenende; intra=True: jeder Schritt für alle passenden Etappen).
    replay = zusätzliche Q-Updates je Schritt aus dem Speicher (nur für reine Aktionsmengen sinnvoll).
    Rückgabe: dict mit Messpunkten, Wert der gierigen Politik am Start (laeufe x Messpunkte), Episodenzahl, Zahl der Updates."""
    S, n, N = w.S, opt.n, laeufe
    if messpunkte is None:
        fest = [x for x in (500, 1000, 2000, 5000, 10000, 20000, 50000, 100000, 150000) if x <= schritte]
        messpunkte = sorted(set(int(x) for x in np.round(np.geomspace(500, schritte, 12))) | set(fest) | {schritte})
    R_m, F_m = modell(w, opt, ziel, gamma) if modelle is None else modelle
    s0 = w.s(start)
    nachf = w.nach
    init = opt.init.T.copy()                          # (S, n)
    n_wahl = init.sum(1)
    assert np.all(n_wahl > 0)
    run = np.arange(N)
    Q = np.full((N, S, n), float(q0))
    Q[:, ziel, :] = 0.0
    s = np.full(N, s0)
    cur = np.full(N, -1)                             # laufende Etappe
    s_beg = s.copy()
    acc, disc = np.zeros(N), np.ones(N)
    dauer = np.zeros(N, int)
    episoden = np.zeros(N, int)
    updates = 0.0
    if replay:
        buf_s, buf_a, buf_s2 = (np.zeros((N, schritte), np.int16) for _ in range(3))
    kurve = []
    BLOCK = 4096
    for t in range(schritte):
        if t % BLOCK == 0:
            z = (np.arange(t, t + BLOCK)[None, :])
            u_e = rng.uniform(seed, ST_ERKUNDEN, run[:, None], z)
            u_w = rng.uniform(seed, ST_WAHL, run[:, None], z)
            u_r = rng.uniform(seed, ST_RUTSCH, run[:, None], z)
            u_g = rng.uniform(seed, ST_PRIO, run[:, None], z)
        k = t % BLOCK
        neu = cur < 0
        if neu.any():
            i = run[neu]
            si = s[i]
            maske = init[si]
            q = np.where(maske, Q[i, si], -np.inf)
            gleich = q == q.max(1, keepdims=True)                    # Gleichstände werden bei jeder Wahl neu ausgelost
            anzahl = gleich.sum(1)
            los = np.minimum((u_g[i, k] * anzahl).astype(int), anzahl - 1)
            wahl = (np.cumsum(gleich, axis=1) <= los[:, None]).sum(1)
            erk = u_e[i, k] < eps
            if erk.any():
                rang = np.minimum((u_w[i, k] * n_wahl[si]).astype(int), n_wahl[si] - 1)
                zuf = (np.cumsum(maske, axis=1) <= rang[:, None]).sum(1)
                wahl = np.where(erk, zuf, wahl)
            cur[i] = wahl
            s_beg[i], acc[i], disc[i] = si, 0.0, 1.0
        a = opt.pol[cur, s]
        # Rutschen: mit p eine der drei anderen Richtungen
        v = u_r[:, k]
        d = np.where(v < w.p, (a + 1 + np.minimum(2, (3 * v / w.p).astype(int))) % 4, a) if w.p > 0 else a
        s2 = nachf[s, d]
        r = (s2 == ziel).astype(float)
        ziel_da = s2 == ziel
        acc += disc * r
        disc *= gamma
        dauer += 1
        q2 = np.where(init[s2], Q[run, s2], -np.inf)
        vmax = np.where(ziel_da, 0.0, q2.max(1))
        ende_b = opt.beta[cur, s2] >= 1.0
        if unterbrechen:
            ende_b = ende_b | (Q[run, s2, cur] < vmax - 1e-9)
        if intra:
            passt = (opt.pol[:, s].T == a[:, None]) & init[s]
            b2 = opt.beta[:, s2].T
            u_wert = np.where(ziel_da[:, None], 0.0, (1 - b2) * Q[run, s2] + b2 * vmax[:, None])
            alt = Q[run, s]
            Q[run, s] = np.where(passt, alt + alpha * (r[:, None] + gamma * u_wert - alt), alt)
            updates += passt.sum() / N
        else:
            fertig = ende_b | ziel_da
            if fertig.any():
                i = run[fertig]
                ziel_wert = acc[i] + disc[i] * vmax[i]
                Q[i, s_beg[i], cur[i]] += alpha * (ziel_wert - Q[i, s_beg[i], cur[i]])
                updates += len(i) / N
        if replay:
            buf_s[:, t], buf_a[:, t], buf_s2[:, t] = s, d if False else a, s2
            u_p = rng.uniform(seed, ST_REPLAY, run[:, None], t * replay + np.arange(replay)[None, :])
            for j in range(replay):
                m = np.minimum((u_p[:, j] * (t + 1)).astype(int), t)
                bs, ba, bs2 = buf_s[run, m], buf_a[run, m], buf_s2[run, m]
                br = (bs2 == ziel).astype(float)
                bv = np.where(bs2 == ziel, 0.0, np.where(init[bs2], Q[run, bs2], -np.inf).max(1))
                Q[run, bs, ba] += alpha * (br + gamma * bv - Q[run, bs, ba])
            updates += replay
        s = s2.copy()
        cur = np.where(ende_b | ziel_da, -1, cur)
        um = ziel_da | (dauer >= max_episode)
        if um.any():
            episoden += um
            s[um], cur[um], dauer[um] = s0, -1, 0
        if t + 1 == messpunkte[len(kurve)]:
            q_g = np.where(init[None], Q, -np.inf)
            gleich = q_g == q_g.max(2, keepdims=True)
            kurve.append(wert_gemischt(R_m, F_m, gleich / gleich.sum(2, keepdims=True), ziel)[:, s0])
            if len(kurve) == len(messpunkte):
                break
    return {"punkte": np.array(messpunkte), "wert": np.array(kurve).T, "episoden": episoden, "updates": updates, "Q": Q}


def bis_anteil(erg, v_opt, anteil=0.9):
    """Je Lauf: erste Messstelle, ab der der Wert bis zum Ende mindestens anteil * v_opt bleibt; inf wenn nie."""
    ok = erg["wert"] >= anteil * v_opt - 1e-12
    bleibt = np.flip(np.logical_and.accumulate(np.flip(ok, 1), axis=1), 1)
    erst = np.where(bleibt.any(1), bleibt.argmax(1), -1)
    return np.where(erst >= 0, erg["punkte"][erst], np.inf)


def flaeche(erg, v_opt):
    """Mittlerer Anteil des erreichten Werts über die Messpunkte (gleichmäßig in log Schritten)."""
    return float(np.mean(np.clip(erg["wert"] / v_opt, 0, 1)))


def bei(erg, t):
    """Werte je Lauf an genau der Messstelle t (kein Zurückgreifen auf eine frühere)."""
    return erg["wert"][:, list(erg["punkte"]).index(t)]
