"""Regler-Werte, Namen, Farben und Presets."""

# Reihenfolge wie etn_kern.TUEREN: (3,6), (6,2), (7,9), (10,6)
TOR_NAMEN = {"0": "Tor oben", "1": "Tor links", "2": "Tor rechts", "3": "Tor unten"}
ZIEL_NAMEN = {"79": "Auf dem rechten Tor", "99": "Halle unten rechts", "29": "Halle oben rechts", "93": "Halle unten links"}
ZIEL_ZELLEN = {"79": (7, 9), "99": (9, 9), "29": (2, 9), "93": (9, 3)}
SCHRITTE_WAHL = (2000, 5000, 20000, 100000)

LINIEN_NAMEN = {"ohne": "ohne die Etappe", "mit": "mit der Etappe"}
FARBEN = {"ohne": "#6b7280", "mit": "#2F6B65"}
BAND = {"ohne": "rgba(107,114,128,0.15)", "mit": "rgba(47,107,101,0.18)"}

MENGEN_NAMEN = {
    "einzel": "nur Einzelschritte",
    "tor_etappen": "Tor-Etappen (je Halle zu ihren zwei Toren)",
    "wege_tore": "4 Wege zu den Toren, von überall",
    "mitten": "4 Wege zu den Hallenmitten",
    "ecken": "4 Wege zu den Ecken",
    "eigen": "8 Eigen-Etappen",
    "zufall1": "8 zufällige Zielfelder (1)",
    "zufall2": "8 zufällige Zielfelder (2)",
    "zufall3": "8 zufällige Zielfelder (3)",
}

# Schwelle des Verdikts: Unterschied im Anteil am Bestmöglichen
SCHWELLE = 0.05

DEFAULT_TOR, DEFAULT_ZIEL, DEFAULT_SCHRITTE = "2", "99", 2000

PRESETS = {
    "Passt": {"tor": "2", "ziel": "99", "schritte": 2000},
    "Passt nicht": {"tor": "2", "ziel": "93", "schritte": 20000},
    "Früh gut, später nicht": {"tor": "1", "ziel": "93", "schritte": 20000},
}
PRESET_HELP = {
    "Passt": "Etappe zum rechten Tor, Ziel unten rechts: nach 2 000 Schritten weit vorn.",
    "Passt nicht": "Dieselbe Etappe, Ziel unten links: das Lernen kommt nicht vom Fleck.",
    "Früh gut, später nicht": "Etappe zum linken Tor, Ziel unten links: früh ein Vorsprung (Kurve), nach 20 000 Schritten liegt „ohne“ vorn.",
}
