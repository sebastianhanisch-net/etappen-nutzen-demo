"""Randfälle: Formatierung, Permalink, Arbeit der Pfeile."""

import etn_evaluation as ev
import etn_kern as k
import etn_presets as P
import etn_visualization as vis


def test_number_formats():
    assert ev.zahl(2000) == "2\u00a0000" and ev.zahl(29.6) == "30" and ev.prozent(0.0) == "0\u00a0%" and ev.komma(0.25) == "0,25"


def test_arrows_cover_every_cell_but_the_door(welt):
    for tor in range(4):
        zuege = vis.etappen_zuege(tor)
        assert len(zuege) == welt.S - 1 and k.TUEREN[tor] not in zuege


def test_settings_accept_only_listed_values():
    for spec in P.SETTING_SPECS.values():
        assert spec.default in spec.wahl and spec.lo == spec.wahl[0] and spec.hi == spec.wahl[-1]
