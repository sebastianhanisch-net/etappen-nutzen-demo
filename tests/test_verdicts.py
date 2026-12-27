"""Verdikte an von Hand gesetzten Werten."""

import etn_evaluation as ev

NB = "\u00a0"


def test_verdict_helps_hurts_or_neither():
    art, text = ev.verdict_etappe(0.83, 0.0, 2000)
    assert art == "success" and "hilft" in text and f"83{NB}%" in text and f"0{NB}%" in text and f"2{NB}000" in text
    art, text = ev.verdict_etappe(0.0, 0.89, 20000)
    assert art == "warning" and "schadet" in text and f"89{NB}%" in text
    art, text = ev.verdict_etappe(0.50, 0.52, 5000)
    assert art == "info" and "kaum einen Unterschied" in text


def test_verdict_threshold_is_inclusive():
    assert ev.verdict_etappe(0.55, 0.50, 2000)[0] == "success"
    assert ev.verdict_etappe(0.50, 0.55, 2000)[0] == "warning"
    assert ev.verdict_etappe(0.549, 0.50, 2000)[0] == "info"


def test_hitting_time_sentences():
    art, text = ev.verdict_trefferzeit(30.4, 700.0)
    assert art == "info" and "früher" in text and f"30 Schritte" in text and "700" in text
    art, text = ev.verdict_trefferzeit(1322798.2, 652.0)
    assert art == "warning" and "später" in text and f"1{NB}322{NB}798" in text


def test_counting_over_all_pairs():
    zeilen = [{"mit": 0.9, "ohne": 0.0}] * 3 + [{"mit": 0.0, "ohne": 0.9}] * 2 + [{"mit": 0.5, "ohne": 0.5}]
    assert ev.zaehlung(zeilen) == (3, 1, 2)
    art, text = ev.verdict_alle(zeilen, 2000)
    assert art == "info" and "in 3 von 6" in text and "schadet in 2" in text and "in 1 kaum" in text
    assert ev.verdict_alle([{"mit": 0.9, "ohne": 0.0}], 500)[0] == "success"
    assert ev.verdict_alle([{"mit": 0.0, "ohne": 0.9}], 500)[0] == "warning"
