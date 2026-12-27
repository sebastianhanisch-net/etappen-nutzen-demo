"""Gespeicherte Messwerte lesen, Verdikte als reine Funktionen (Art, Text)."""

import json
from pathlib import Path

import etn_constants as C
import etn_messung as M

DATEI = Path(__file__).resolve().parent / "etn_daten.json"


def lade_daten():
    return json.loads(DATEI.read_text(encoding="utf-8"))


def kurve(daten, menge, ziel, gruppe="haupt"):
    """Kennzahlen einer Menge beim Ziel mit dem Schlüssel `ziel` ('79', ...)."""
    return daten[gruppe][M.schluessel(menge, C.ZIEL_ZELLEN[ziel])]


def wert(daten, menge, ziel, t, gruppe="haupt"):
    return kurve(daten, menge, ziel, gruppe)["bei%d" % t]


def prozent(x):
    return "%d\u00a0%%" % round(100 * x)


def zahl(t):
    """1322798 -> „1 322 798“ mit geschütztem Leerzeichen."""
    return f"{int(round(t)):,}".replace(",", "\u00a0")


def komma(x, stellen=2):
    return f"{x:.{stellen}f}".replace(".", ",")


def lage(mit, ohne):
    """'hilft' | 'kaum' | 'schadet'."""
    if mit - ohne >= C.SCHWELLE - 1e-12:
        return "hilft"
    if ohne - mit >= C.SCHWELLE - 1e-12:
        return "schadet"
    return "kaum"


def verdict_etappe(mit, ohne, t):
    """Kernfrage: Hilft die Etappe nach t Schritten oder schadet sie?"""
    zahlen = f"{prozent(mit)} des Bestmöglichen mit ihr, {prozent(ohne)} ohne"
    stand = lage(mit, ohne)
    if stand == "hilft":
        return "success", f"Nach {zahl(t)} Schritten **hilft** die Etappe: {zahlen}."
    if stand == "schadet":
        return "warning", f"Nach {zahl(t)} Schritten **schadet** die Etappe: {zahlen}."
    return "info", f"Nach {zahl(t)} Schritten macht die Etappe **kaum einen Unterschied** (unter {prozent(C.SCHWELLE)}-Punkten): {zahlen}."


def verdict_trefferzeit(mit, ohne):
    """Ziellos fahrender Roboter: kommt er mit der Etappe schneller oder langsamer ans Ziel?"""
    zahlen = f"{zahl(mit)} Schritte mit der Etappe, {zahl(ohne)} ohne"
    if mit < ohne:
        return "info", f"Wer ziellos drauflosfährt, erreicht das Ziel mit ihr **früher**: {zahlen}."
    return "warning", f"Wer ziellos drauflosfährt, erreicht das Ziel mit ihr **später**: {zahlen}. Solange der Roboter nichts gelernt hat, fährt er so."


def zeilen_alle(daten, t):
    """16 Paarungen: (Tor, Ziel, mit, ohne)."""
    return [{"tor": tor, "ziel": z, "mit": wert(daten, M.weg(int(tor)), z, t), "ohne": wert(daten, "einzel", z, t)} for tor in C.TOR_NAMEN for z in C.ZIEL_NAMEN]


def zaehlung(zeilen):
    lagen = [lage(z["mit"], z["ohne"]) for z in zeilen]
    return lagen.count("hilft"), lagen.count("kaum"), lagen.count("schadet")


def verdict_alle(zeilen, t):
    hilft, kaum, schadet = zaehlung(zeilen)
    art = "success" if schadet == 0 else "warning" if hilft == 0 else "info"
    return art, f"Nach {zahl(t)} Schritten hilft eine solche Etappe in {hilft} von {len(zeilen)} Paarungen, schadet in {schadet} und macht in {kaum} kaum einen Unterschied."


def frueher_und_besser(daten):
    """Über die 16 Paarungen: (früher am Ziel und besser gelernt, früher am Ziel, später am Ziel und trotzdem besser, später am Ziel).
    „Besser gelernt“ heißt: größere Fläche unter der Lernkurve als ohne die Etappe."""
    frueh_besser = frueh = spaet_besser = spaet = 0
    for tor in C.TOR_NAMEN:
        for z, zelle in C.ZIEL_ZELLEN.items():
            menge = M.weg(int(tor))
            besser = kurve(daten, menge, z)["flaeche"] > kurve(daten, "einzel", z)["flaeche"]
            if daten["trefferzeit"][M.schluessel(menge, zelle)] < daten["trefferzeit"][M.schluessel("einzel", zelle)]:
                frueh, frueh_besser = frueh + 1, frueh_besser + besser
            else:
                spaet, spaet_besser = spaet + 1, spaet_besser + besser
    return frueh_besser, frueh, spaet_besser, spaet


def flaechen_mittel(daten, menge):
    """Mittlere Fläche unter der Lernkurve über die vier Ziele."""
    return sum(kurve(daten, menge, z)["flaeche"] for z in C.ZIEL_NAMEN) / len(C.ZIEL_NAMEN)
