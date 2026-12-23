"""หน้าหลักการคำนวณ: โมเดลสามมิติแบบโต้ตอบ ตามด้วยที่มาของสมการ

ตัวเลขทุกตัวในหน้านี้คำนวณจากแพ็กเกจ acl/ หรือดึงค่าคงที่มาจากที่นั่น
ห้ามพิมพ์ค่าน้ำหนักหรือเกณฑ์ลงในข้อความตรง ๆ มิฉะนั้นคำอธิบายจะเพี้ยนจากระบบจริง
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from acl import risk
from acl.biomech import knee_angle, knee_valgus

from . import config
from .i18n import current, level_name
from .theory_text import SCENE_TEXT, page_text

THEORY = Path(__file__).parent / "theory"
STATIC = Path(__file__).parent.parent / "static"

# ท่าตัวอย่างสำหรับแสดงวิธีทำ พิกัดเมตร แกน y ชี้ลงแบบเดียวกับ MediaPipe
EXAMPLE = {"hip": (0.10, 0.00, 0.00), "knee": (0.03, 0.27, -0.30), "ankle": (0.10, 0.60, -0.06),
           "omega": -210.0, "alpha": 900.0}


def scene_config(lang: str) -> dict:
    return {
        "weights": risk.WEIGHTS, "thetaRef": risk.THETA_REF, "valgusRef": risk.VALGUS_REF,
        "omegaRef": risk.OMEGA_REF, "alphaRef": risk.ALPHA_REF,
        "bands": (risk.BAND_LOW, risk.BAND_HIGH), "window": config.SMOOTHING_WINDOW,
        "levels": config.LEVEL_COLORS, "text": SCENE_TEXT[lang],
    }


@st.cache_data(show_spinner=False)
def scene_html(lang: str) -> str:
    """รวมทุกอย่างเป็น HTML ไฟล์เดียว ฉากจึงทำงานได้แม้ไม่มีอินเทอร์เน็ต"""
    def read(name: str) -> str:
        return (THEORY / name).read_text(encoding="utf-8")

    def font(name: str) -> str:
        return base64.b64encode((STATIC / name).read_bytes()).decode("ascii")

    css = read("style.css").replace("__ANUPHAN__", font("Anuphan.woff2"))
    css = css.replace("__CHAKRA__", font("Chakra.woff2"))
    page = read("template.html").replace("__LANG__", lang).replace("__CSS__", css)
    page = page.replace("__CONFIG__", json.dumps(scene_config(lang), ensure_ascii=False))
    page = page.replace("__MODEL__", read("model.js")).replace("__SCENE__", read("scene.js"))
    return page.replace("__THREE__", read("three.bundle.min.js"))


def _worked_example(text: dict) -> None:
    hip, knee, ankle = EXAMPLE["hip"], EXAMPLE["knee"], EXAMPLE["ankle"]
    omega, alpha = EXAMPLE["omega"], EXAMPLE["alpha"]
    theta, gamma = knee_angle(hip, knee, ankle), knee_valgus(hip, knee, ankle)
    factors = risk.normalize(theta, gamma, omega, alpha)
    index = risk.risk_index(theta, gamma, omega, alpha)
    st.markdown(text["example_intro"].format(
        *hip, *knee, *ankle, omega=f"{omega:.0f}".replace("-", "−"), alpha=f"{alpha:.0f}"))
    rows = [
        (name, value, reference, factor, weight, 100 * factor * weight)
        for name, value, reference, factor, weight in zip(
            ("θ (°)", "γ (°)", "ω (°/s)", "α (°/s²)"), (theta, gamma, omega, alpha),
            (risk.THETA_REF, risk.VALGUS_REF, risk.OMEGA_REF, risk.ALPHA_REF), factors, risk.WEIGHTS,
        )
    ]
    columns = text["example_columns"]
    st.dataframe(
        pd.DataFrame(rows, columns=columns), hide_index=True, width="stretch",
        column_config={
            columns[1]: st.column_config.NumberColumn(format="%.1f"),
            columns[2]: st.column_config.NumberColumn(format="%.0f"),
            columns[3]: st.column_config.NumberColumn(format="%.3f"),
            columns[4]: st.column_config.NumberColumn(format="%.2f"),
            columns[5]: st.column_config.NumberColumn(format="%.1f"),
        },
    )
    points = " + ".join(f"{row[5]:.1f}" for row in rows)
    st.latex(rf"R = {points} = {index:.1f}")
    st.markdown(text["example_result"].format(risk=index, level=level_name(risk.risk_level(index))))


def render() -> None:
    lang = current()
    text = page_text(lang)
    st.title(text["title"], anchor=False)
    st.markdown(text["intro"])
    st.iframe(scene_html(lang), height="content")
    st.caption(text["scene_note"])

    for section in text["sections"]:
        st.header(section["title"], anchor=False, divider="blue")
        words, maths = st.columns([1, 1], gap="large", vertical_alignment="center")
        words.markdown(section["body"])
        for formula in section["maths"]:
            maths.latex(formula)

    st.header(text["example_title"], anchor=False, divider="blue")
    _worked_example(text)
    st.header(text["limits_title"], anchor=False, divider="blue")
    st.markdown(text["limits"])
