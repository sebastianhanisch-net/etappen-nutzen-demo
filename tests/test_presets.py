"""Presets: vollständig, gültig, Standard = erstes Preset, und jedes zeigt, was sein Name verspricht."""

import etn_constants as C
import etn_evaluation as ev
import etn_messung as M
import etn_presets as P


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        for key, state_key in P.PRESET_KEYS.items():
            assert preset[key] in P.SETTING_SPECS[state_key].wahl, (name, key)


def test_first_preset_is_the_default():
    erstes = next(iter(C.PRESETS.values()))
    assert (erstes["tor"], erstes["ziel"], erstes["schritte"]) == (C.DEFAULT_TOR, C.DEFAULT_ZIEL, C.DEFAULT_SCHRITTE)


def _paar(daten, preset, t):
    return ev.wert(daten, M.weg(int(preset["tor"])), preset["ziel"], t), ev.wert(daten, "einzel", preset["ziel"], t)


def test_each_preset_shows_what_its_name_promises(daten):
    passt, nicht, frueh = (C.PRESETS[n] for n in ("Passt", "Passt nicht", "Früh gut, später nicht"))
    assert ev.verdict_etappe(*_paar(daten, passt, passt["schritte"]), passt["schritte"])[0] == "success"
    assert ev.verdict_etappe(*_paar(daten, nicht, nicht["schritte"]), nicht["schritte"])[0] == "warning"
    assert ev.verdict_etappe(*_paar(daten, frueh, 2000), 2000)[0] == "success"
    assert ev.verdict_etappe(*_paar(daten, frueh, frueh["schritte"]), frueh["schritte"])[0] == "warning"
