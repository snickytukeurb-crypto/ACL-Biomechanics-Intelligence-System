"""ตรวจหน้าเว็บด้วย AppTest และข้อความสองภาษา (ไม่ได้ตรวจหน้าตาจริงบนจอ)"""

import string

import pytest
from streamlit.testing.v1 import AppTest

from acl import report
from acl.session import Session
from ui import config
from ui.i18n import TEXT
from ui.pipeline import usable_fps
from ui.theory_text import SCENE_TEXT, page_text


def _fields(text):
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


def _has_thai(text):
    return any("\u0e00" <= char <= "\u0e7f" for char in text)


@pytest.mark.parametrize("key", TEXT)
def test_every_string_exists_in_both_languages(key):
    thai, english = TEXT[key]
    assert thai and english
    assert not _has_thai(english)
    assert _fields(thai) == _fields(english)


def test_theory_page_has_the_same_structure_in_both_languages():
    assert SCENE_TEXT["th"].keys() == SCENE_TEXT["en"].keys()
    thai, english = page_text("th"), page_text("en")
    assert thai.keys() == english.keys()
    assert [s["maths"] for s in thai["sections"]] == [s["maths"] for s in english["sections"]]
    assert not _has_thai(str(english)) and not _has_thai(str(SCENE_TEXT["en"]))


@pytest.mark.parametrize("value", [0, None, float("nan"), 90000.0, -5])
def test_impossible_frame_rates_fall_back(value):
    assert usable_fps(value) == config.FPS_FALLBACK


def _app(lang="th"):
    app = AppTest.from_file("../app.py", default_timeout=60)
    app.query_params["lang"] = lang
    return app


def _session():
    session = Session(fps=50)
    for index in range(40):
        depth = 0.3 * index / 40
        leg = ((0.0, -0.4 + depth, 0.0), (0.05, 0.0, 0.2), (0.0, 0.4, 0.0))
        session.update(index, leg, leg if index % 5 else None)
    return session


@pytest.mark.parametrize("lang", ["th", "en"])
def test_participant_gate_then_source(lang):
    app = _app(lang).run()
    assert not app.exception
    assert app.session_state.participant is None
    app.number_input[0].set_value(16)
    app.button[0].click().run()
    assert not app.exception
    assert app.session_state.participant.age == 16
    # กดเริ่มโดยไม่เลือกคลิปต้องได้คำแนะนำ ไม่ใช่เข้าโหมดวิเคราะห์
    next(b for b in app.button if b.label == TEXT["start"][lang == "en"]).click().run()
    assert app.warning and not app.session_state.running


def test_editing_keeps_entered_values_and_refreshes_the_report():
    app = _app()
    app.session_state.participant = report.Participant(16, "หญิง", 51.0, 158.0)
    app.session_state.session = _session()
    app.run()
    assert not app.exception
    next(b for b in app.button if b.label == TEXT["edit_participant"][0]).click().run()
    assert app.number_input[0].value == 16
    assert app.selectbox[0].value == "หญิง"
    app.number_input[0].set_value(18)
    next(b for b in app.button if b.label == TEXT["save_participant"][0]).click().run()
    assert not app.exception
    key = ("th", app.session_state.participant)
    assert "18 ปี" in app.session_state.reports[key]["html"]


@pytest.mark.parametrize("lang", ["th", "en"])
def test_results_render(lang):
    app = _app(lang)
    app.session_state.participant = report.Participant(16, "หญิง", 51.0, 158.0)
    app.session_state.session = _session()
    app.run()
    assert not app.exception
    assert len(app.tabs) == 4
    next(b for b in app.button if b.label == TEXT["new_analysis"][lang == "en"]).click().run()
    assert not app.exception
    assert app.session_state.session is None


@pytest.mark.parametrize("lang", ["th", "en"])
def test_principles_page_renders(lang):
    def page(lang):
        import streamlit as st
        from ui import page_principles

        st.session_state.lang = lang
        page_principles.render()

    app = AppTest.from_function(page, args=(lang,), default_timeout=60).run()
    assert not app.exception
    assert len(app.header) == 7
