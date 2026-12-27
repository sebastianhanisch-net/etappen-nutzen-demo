"""Erzeugt etn_daten.json. Aufruf im Ordner der Demo: python tools/etn_erzeugen.py (einige Minuten auf 16 Kernen)."""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import etn_kern as k  # noqa: E402
import etn_messung as M  # noqa: E402

ZIEL_DATEI = Path(__file__).resolve().parent.parent / "etn_daten.json"


def main():
    namen = ["einzel"] + [M.weg(j) for j in range(4)] + list(M.MENGEN)
    faelle = [(n, z) for n in namen for z in M.ZIELE]
    auftraege = [(n, z, a, M.ABSTIMM_LAEUFE, M.ABSTIMM_SEED) for n, z in faelle for a in M.ALPHAS]
    with ProcessPoolExecutor(max_workers=10) as ex:
        abst = list(ex.map(M.messe, auftraege, chunksize=1))
        print("Abstimmung fertig", flush=True)
        beste, m = [], len(M.ALPHAS)
        for i, (n, z) in enumerate(faelle):
            teil = abst[i * m:(i + 1) * m]
            beste.append(("haupt", (n, z, max(teil, key=lambda r: r["flaeche"])["alpha"], M.LAEUFE, M.SEED)))
            if n == "einzel" or n.startswith("weg"):
                beste.append(("endwert", (n, z, max(teil, key=lambda r: (r["bei100000"], r["flaeche"]))["alpha"], M.LAEUFE, M.SEED)))
        erg = list(ex.map(M.messe, [b for _, b in beste], chunksize=1))
    w = k.Welt()
    daten = {"meta": {"schritte": M.SCHRITTE, "laeufe": M.LAEUFE, "seed": M.SEED, "abstimm_laeufe": M.ABSTIMM_LAEUFE, "abstimm_seed": M.ABSTIMM_SEED,
                      "alphas": list(M.ALPHAS)},
             "haupt": {}, "endwert": {}, "trefferzeit": {}}
    for (gruppe, auftrag), r in zip(beste, erg):
        daten[gruppe][M.schluessel(auftrag[0], auftrag[1])] = r
    for n in namen:
        opt = M.menge(w, n)
        for z in M.ZIELE:
            daten["trefferzeit"][M.schluessel(n, z)] = round(M.trefferzeit(w, opt, z), 3)
    ZIEL_DATEI.write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print("geschrieben:", ZIEL_DATEI.name)


if __name__ == "__main__":
    main()
