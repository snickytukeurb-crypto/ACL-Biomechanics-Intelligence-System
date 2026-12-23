"""ระบบวิเคราะห์ความเสี่ยงการบาดเจ็บเอ็นไขว้หน้าหัวเข่า (ACL)

จุดเริ่มของหน้าเว็บ มีหน้าที่แค่ตั้งค่าหน้า เลือกภาษา และส่งต่อไปยังแต่ละหน้าใน ui/
การคำนวณทั้งหมดอยู่ในแพ็กเกจ acl/ ค่าตั้งหลังบ้านอยู่ที่ ui/config.py
เรียกใช้ด้วย:  .venv/bin/streamlit run app.py
"""

import streamlit as st

from ui import page_analyse, page_principles
from ui.i18n import LANGUAGES, t
from ui.theme import CSS

st.set_page_config(
    page_title="ACL Biomechanics Intelligence System", page_icon=":material/orthopedics:",
    layout="wide",
)
st.html(CSS)

# ลิงก์ที่มี ?lang=en เปิดเป็นภาษาอังกฤษได้เลย หลังจากนั้นปุ่มเลือกภาษาเป็นตัวคุม
if "lang" not in st.session_state:
    wanted = st.query_params.get("lang")
    st.session_state.lang = wanted if wanted in LANGUAGES else "th"
page_analyse.init_state()


def _change_language() -> None:
    # กดซ้ำที่ตัวเดิมทำให้ segmented_control คืน None ซึ่งไม่ใช่การเปลี่ยนภาษา
    st.session_state.lang = st.session_state.lang_choice or st.session_state.lang
    st.query_params["lang"] = st.session_state.lang


page = st.navigation(
    [
        st.Page(page_analyse.render, title=t("nav_analyse"), icon=":material/directions_run:",
                url_path="analyse", default=True),
        st.Page(page_principles.render, title=t("nav_principles"), icon=":material/function:",
                url_path="principles"),
    ],
    position="top",
)
with st.container(key="lang_bar"):
    st.session_state.lang_choice = st.session_state.lang
    st.segmented_control(
        t("language"), list(LANGUAGES), key="lang_choice", format_func=LANGUAGES.get,
        label_visibility="collapsed", on_change=_change_language,
        # การเปลี่ยนภาษาทำให้หน้ารีรัน ซึ่งจะตัดการวิเคราะห์ที่กำลังทำอยู่ทิ้งกลางคัน
        disabled=st.session_state.running,
    )
page.run()
