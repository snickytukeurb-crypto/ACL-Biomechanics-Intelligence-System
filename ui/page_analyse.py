"""หน้าวิเคราะห์: ข้อมูลผู้ทดสอบ -> แหล่งวิดีโอ -> ระหว่างวิเคราะห์ -> ผลลัพธ์"""

from __future__ import annotations

import os
import shutil
import tempfile
import time
from pathlib import Path

import cv2
import streamlit as st
from streamlit_webrtc import WebRtcMode, webrtc_streamer

from acl import pose, report, video
from acl.session import Session

from . import config, results
from .i18n import level_name, t
from .pipeline import (
    FramePipeline, LiveProcessor, new_video_path, remove_files, resize_for_processing, usable_fps,
)

HERO = Path(__file__).parent.parent / "static" / "hero.webp"

DEFAULTS = {
    "running": False, "session": None, "critical_image": None, "source_label": "",
    "participant": None, "editing": False, "upload_path": None, "video_path": None,
    "live_processor": None, "notice": None,
}


def init_state() -> None:
    for key, value in DEFAULTS.items():
        st.session_state.setdefault(key, value)
    st.session_state.setdefault("video_variants", {})
    st.session_state.setdefault("reports", {})


def _clear_result() -> None:
    """ล้างผลรอบก่อนพร้อมไฟล์วิดีโอชั่วคราว กันไฟล์ค้างสะสมทุกครั้งที่วิเคราะห์ใหม่"""
    state = st.session_state
    remove_files([state.video_path, *state.video_variants.values()])
    state.session = state.critical_image = state.video_path = None
    state.video_variants = {}
    state.reports = {}


@st.cache_resource(show_spinner=False)
def _ensure_model():
    return pose.ensure_model()


def _prepare_model() -> bool:
    """ดึงไฟล์โมเดลมาไว้ในเครื่อง คืน False พร้อมบอกผู้ใช้เมื่อไม่สำเร็จ"""
    try:
        with st.spinner(t("preparing_model")):
            _ensure_model()
        return True
    except pose.ModelNotFound:
        return False


# ------------------------------------------------------------------ ผู้ทดสอบ
def _participant_form() -> None:
    saved = st.session_state.participant
    # ฟอร์มแก้ไขต้องเริ่มจากค่าที่กรอกไว้แล้ว ไม่ใช่ค่าตั้งต้น
    with st.form("participant_form"):
        st.subheader(t("participant_title"), anchor=False)
        st.caption(t("participant_help"))
        first, second = st.columns(2)
        age = first.number_input(
            t("age"), min_value=10, max_value=100, value=saved.age if saved else 17, step=1
        )
        genders = ["ชาย", "หญิง"]
        gender = second.selectbox(
            t("gender"), genders, index=genders.index(saved.gender) if saved else 0,
            format_func=report.TEXT[st.session_state.lang]["genders"].get,
        )
        weight = first.number_input(
            t("weight"), min_value=20.0, max_value=200.0,
            value=saved.weight_kg if saved else 60.0, step=0.5,
        )
        height = second.number_input(
            t("height"), min_value=100.0, max_value=250.0,
            value=saved.height_cm if saved else 170.0, step=0.5,
        )
        if st.form_submit_button(t("save_participant"), type="primary"):
            st.session_state.participant = report.Participant(age, gender, weight, height)
            st.session_state.editing = False
            st.rerun()


def _participant_row(with_new: bool) -> None:
    with st.container(horizontal=True, vertical_alignment="center"):
        label = st.session_state.participant.describe(st.session_state.lang)
        st.markdown(f":material/person: {label}")
        if st.button(t("edit_participant"), icon=":material/edit:"):
            st.session_state.editing = True
            st.rerun()
        if with_new and st.button(t("new_analysis"), icon=":material/add:"):
            _clear_result()
            st.rerun()


# ------------------------------------------------------------------ แหล่งวิดีโอ
def _upload_source() -> None:
    uploaded = st.file_uploader(t("uploader"), type=["mp4", "avi", "mov", "mkv", "m4v"])
    if not st.button(t("start"), type="primary", icon=":material/play_arrow:"):
        return
    if uploaded is None:
        st.warning(t("err_no_file"))
        return
    _clear_result()
    st.session_state.source_label = uploaded.name
    # เขียนลงไฟล์ชั่วคราวแล้วเก็บแค่ path แทนการอมไฟล์ทั้งก้อนไว้ในแรมตลอดอายุ session
    suffix = os.path.splitext(uploaded.name)[1] or ".mp4"
    uploaded.seek(0)
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as handle:
        shutil.copyfileobj(uploaded, handle)
    st.session_state.upload_path = handle.name
    st.session_state.running = True
    st.rerun()


def _camera_source() -> None:
    st.caption(t("camera_help"))
    if not _prepare_model():
        st.error(t("err_model"))
        return
    try:
        context = webrtc_streamer(
            key="acl-live",
            mode=WebRtcMode.SENDRECV,
            video_processor_factory=LiveProcessor,
            media_stream_constraints={
                "video": {"width": {"ideal": 960}, "frameRate": {"ideal": config.LIVE_FPS}},
                "audio": False,
            },
            rtc_configuration={"iceServers": [{"urls": ["stun:stun.l.google.com:19302"]}]},
            async_processing=True,
            translations={
                "start": t("camera_start"), "stop": t("camera_stop"),
                "select_device": t("camera_device"), "select_camera": t("camera_device"),
                "device_ask_permission": t("camera_ask"),
                "device_not_available": t("camera_missing"),
                "device_access_denied": t("camera_denied"),
                "media_api_not_available": t("camera_api"),
            },
        )
    except AttributeError:
        # streamlit-webrtc ต้องพึ่ง Streamlit Runtime จริง ซึ่งไม่มีให้ใต้ AppTest
        st.info(t("camera_runtime"))
        return
    # video_processor มีค่าเฉพาะตอนสตรีมกำลังเล่น จึงต้องเก็บ reference ไว้ทุกรอบที่รีรัน
    # แล้วค่อยเก็บเกี่ยวผลเมื่อค่ากลับเป็น None มิฉะนั้นผลของกล้องจะหายไปเงียบ ๆ
    if context.video_processor is not None:
        st.session_state.live_processor = context.video_processor
    else:
        _harvest_live()


def _harvest_live() -> None:
    """ย้ายผลจากกล้องที่เพิ่งหยุดเข้ามาเป็นผลลัพธ์ปัจจุบัน"""
    live = st.session_state.live_processor
    if live is None:
        return
    st.session_state.live_processor = None
    pipeline = live.pipeline
    # ปิดไฟล์ให้เรียบร้อยก่อนอ่าน เพราะ on_ended() อาจยังทำงานไม่จบบนอีกเธรด
    pipeline.finish()
    _clear_result()
    if pipeline.session.records:
        st.session_state.session = pipeline.session
        st.session_state.critical_image = pipeline.critical_image
        st.session_state.video_path = pipeline.video_path
        st.session_state.source_label = ""  # ว่าง = กล้อง ให้ชื่อเปลี่ยนตามภาษาตอนแสดงผล
    else:
        remove_files([pipeline.video_path])
        st.session_state.notice = "err_no_joints"
    st.rerun()


def _start_page() -> None:
    left, right = st.columns([5, 6], gap="large")
    with left:
        st.title(t("hero_title"), anchor=False)
        st.markdown(t("hero_body"))
        st.image(HERO, width="stretch")
    with right:
        if st.session_state.participant is None or st.session_state.editing:
            _participant_form()
        else:
            _participant_row(with_new=False)
            if st.session_state.notice:
                st.error(t(st.session_state.notice))
                st.session_state.notice = None
            with st.container(border=True):
                st.subheader(t("source_title"), anchor=False)
                sources = {"file": t("source_file"), "camera": t("source_camera")}
                mode = st.segmented_control(
                    t("source_label"), list(sources), default="file", key="source_mode",
                    format_func=sources.get, label_visibility="collapsed",
                ) or "file"
                if mode == "file":
                    # ออกจากโหมดกล้องทั้งที่ยังเล่นอยู่ ต้องเก็บผลที่อัดไว้แล้วด้วย
                    _harvest_live()
                    _upload_source()
                else:
                    _camera_source()
        st.markdown(f"**{t('tips_title')}**\n\n{t('tips')}")
        st.caption(t("disclaimer"))


# ------------------------------------------------------------------ ระหว่างวิเคราะห์
def _live_html(record, risk, level) -> str:
    if record is None:
        return f'<div class="live" style="--level:{config.COLORS["line"]}">{t("no_person")}</div>'
    head = "".join(
        f'<th><i class="leg-dot" style="background:{config.COLORS[side]}"></i>{t(side)}</th>'
        for side in ("left", "right")
    )
    rows = "".join(
        f"<tr><th>{symbol} {t(name)} ({unit})</th>"
        + "".join(
            f"<td>{results.number(getattr(record, f'{side}_{name}'))}</td>"
            for side in ("left", "right")
        )
        + "</tr>"
        for symbol, name, unit in results.VARIABLES
    )
    return f"""
<div class="live" style="--level:{config.LEVEL_COLORS[level]}">
  <div class="live-level"><span>{level_name(level)}</span><span>{risk:.0f}</span></div>
  <small>{t("current_level", seconds=config.LEVEL_HOLD_SECONDS)}</small>
  <table><thead><tr><th>{t("variable")}</th>{head}</tr></thead><tbody>{rows}</tbody></table>
</div>"""


def _analyse(capture, pipeline, fps: float, total: int) -> None:
    """วนอ่านทีละเฟรม คำนวณทุกเฟรม แต่อัปเดตหน้าจอเป็นช่วง ๆ

    การส่งภาพให้เบราว์เซอร์ทุกเฟรมช้ากว่าการคำนวณเอง คลิป 50 fps จึงเคยกระตุกและค้างคิว
    """
    video_column, metric_column = st.columns(list(config.LIVE_LAYOUT_RATIO), gap="medium")
    image_slot = video_column.empty()
    metric_slot = metric_column.empty()
    progress_slot = metric_column.empty()
    last_shown = 0.0
    index = 0
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        frame = resize_for_processing(frame)
        record, risk, level = pipeline.process(frame, index / fps * 1000.0)
        index += 1
        now = time.perf_counter()
        if now - last_shown < config.PREVIEW_INTERVAL and index != total:
            continue
        last_shown = now
        image_slot.image(frame, channels="BGR", width="stretch", output_format="JPEG")
        metric_slot.html(_live_html(record, risk, level))
        # จำนวนเฟรมในหัวไฟล์เป็นค่าประมาณ ค่าจริงอาจเกิน จึงต้องกันไม่ให้แถบล้นเกิน 1
        if total > 0:
            progress_slot.progress(
                min(index / total, 1.0), text=t("progress", done=index, total=max(total, index))
            )
        else:
            progress_slot.caption(t("progress_open", done=index))


def _running_page() -> None:
    state = st.session_state
    with st.container(horizontal=True, vertical_alignment="center"):
        st.markdown(f":material/movie: {state.source_label}")
        # การกดปุ่มทำให้ Streamlit ขัดจังหวะลูปด้านล่าง ส่วนสถานะถูกเก็บกวาดใน finally
        st.button(t("stop"), type="primary", icon=":material/stop:")

    capture = pipeline = None
    try:
        path = state.upload_path
        if not path or not os.path.exists(path):
            state.notice = "err_no_file"
        elif not _prepare_model():
            state.notice = "err_model"
        else:
            capture = cv2.VideoCapture(path)
            if not capture.isOpened():
                state.notice = "err_unreadable"
            else:
                fps = usable_fps(capture.get(cv2.CAP_PROP_FPS))
                total = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
                session = Session(fps=fps, smoothing_window=config.SMOOTHING_WINDOW)
                # ต้องเก็บก่อนเริ่มลูป เพราะปุ่มหยุดขัดจังหวะกลางลูปและข้ามโค้ดหลังจากนั้น
                state.session = session
                state.video_path = new_video_path()
                pipeline = FramePipeline(session, state.video_path, fps)
                _analyse(capture, pipeline, fps, total)
                if not session.records:
                    state.notice = "err_no_joints" if pipeline.frame_index else "err_unreadable"
    except video.EncoderNotAvailable:
        state.notice = "err_encoder"
    finally:
        # ทำงานทั้งตอนจบปกติ กดหยุด เปลี่ยนหน้า และเกิดข้อผิดพลาด
        if capture is not None:
            capture.release()
        if pipeline is not None:
            pipeline.finish()
            state.critical_image = pipeline.critical_image
        remove_files([state.upload_path])
        state.upload_path = None
        state.running = False
    st.rerun()


def render() -> None:
    init_state()
    state = st.session_state
    if state.running:
        _running_page()
    elif state.session is not None and state.session.records:
        if state.editing:
            _participant_form()
        else:
            _participant_row(with_new=True)
        results.render(state.session)
    else:
        _start_page()
