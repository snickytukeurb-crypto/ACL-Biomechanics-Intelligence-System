"""ส่วนแสดงผลหลังวิเคราะห์เสร็จ"""

from __future__ import annotations

import html
import os
import subprocess

import altair as alt
import streamlit as st

from acl import report, video
from acl.risk import BAND_HIGH, BAND_LOW, WEIGHTS, normalize

from . import config
from .i18n import current, leg_name, level_name, t
from .pipeline import new_video_path

VARIABLES = (
    ("θ", "theta", "°"), ("γ", "valgus", "°"), ("ω", "omega", "°/s"), ("α", "alpha", "°/s²"),
)


def number(value, digits: int = 1) -> str:
    return "—" if value != value else f"{value:,.{digits}f}"


def _verdict_html(critical) -> str:
    side = critical.worst_side
    other = "right" if side == "left" else "left"
    bands = "".join(
        f'<i style="width:{width}%;background:{config.LEVEL_COLORS[level]}"></i>'
        for level, width in (
            ("Low", BAND_LOW), ("Moderate", BAND_HIGH - BAND_LOW), ("High", 100 - BAND_HIGH)
        )
    )
    ticks = "".join(
        f'<span style="left:{v:.0f}%">{v:.0f}</span>' for v in (0, BAND_LOW, BAND_HIGH, 100)
    )
    note = t(
        "verdict_note", time=critical.time_s, frame=critical.frame_index,
        theta=critical.min_theta, side=leg_name(side),
    )
    other_risk = getattr(critical, f"{other}_risk")
    if other_risk == other_risk:
        note += " " + t("verdict_other", side=leg_name(other), risk=number(other_risk))
    return f"""
<div class="verdict">
  <div class="verdict-top">
    <div class="verdict-score">{critical.risk:.1f}</div>
    <div class="verdict-level" style="color:{config.LEVEL_COLORS[critical.level]}">{level_name(critical.level)}</div>
  </div>
  <div class="scale">
    <div class="scale-track">{bands}</div>
    <div class="scale-pin" style="left:{min(critical.risk, 100):.1f}%"></div>
    <div class="scale-ticks">{ticks}</div>
  </div>
  <p>{html.escape(note)}</p>
</div>"""


def _breakdown_html(critical) -> str:
    side = critical.worst_side
    values = [getattr(critical, f"{side}_{name}") for _, name, _ in VARIABLES]
    rows = ""
    for (symbol, name, unit), value, factor, weight in zip(
        VARIABLES, values, normalize(*values), WEIGHTS
    ):
        points = t("breakdown_points", points=100 * weight * factor, maximum=100 * weight)
        # รางยาวตามน้ำหนัก เทียบกับตัวแปรที่น้ำหนักมากที่สุด
        rail = 100 * weight / max(WEIGHTS)
        rows += (
            f'<div class="name"><b>{symbol}</b> {t(name)}<span>{number(value)}{unit}</span></div>'
            f'<div class="rail-cell"><div class="rail" style="width:{rail:.1f}%">'
            f'<i style="width:{100 * factor:.1f}%"></i></div></div>'
            f'<div class="points">{points}</div>'
        )
    return f'<div class="parts">{rows}</div>'


def _time_chart(frame, name: str, unit: str, critical, bands: bool = False):
    """กราฟเส้นสองขาตามเวลา พร้อมเส้นเฟรมวิกฤตและค่าที่อ่านได้เมื่อชี้"""
    legs = {f"{side}_{name}": t(f"{side}_leg") for side in ("left", "right")}
    data = frame[["time_s", *legs]].rename(columns=legs)
    names = list(legs.values())
    long = data.melt("time_s", var_name="leg", value_name="value")
    colour = alt.Color(
        "leg:N", title=None, legend=alt.Legend(orient="top"),
        scale=alt.Scale(domain=names, range=[config.COLORS["left"], config.COLORS["right"]]),
    )
    x = alt.X("time_s:Q", title=t("time_axis"), axis=alt.Axis(grid=False))
    title = f"{t(name)} ({unit})" if unit else t(name)
    lines = alt.Chart(long).mark_line(strokeWidth=2).encode(
        x=x, y=alt.Y("value:Q", title=title, scale=alt.Scale(zero=name != "theta")), color=colour
    )
    layers = [lines]
    if bands:
        for level, limit in (("Moderate", BAND_LOW), ("High", BAND_HIGH)):
            layers.append(
                alt.Chart(alt.Data(values=[{"y": limit}]))
                .mark_rule(strokeDash=[5, 4], color=config.LEVEL_COLORS[level])
                .encode(y="y:Q")
            )
    layers.append(
        alt.Chart(alt.Data(values=[{"x": critical.time_s}]))
        .mark_rule(color=config.COLORS["text"], opacity=0.75).encode(x="x:Q")
    )
    nearest = alt.selection_point(
        nearest=True, on="pointermove", fields=["time_s"], empty=False, clear="pointerout"
    )
    layers.append(
        alt.Chart(data).mark_rule(color=config.COLORS["muted"]).encode(
            x="time_s:Q",
            opacity=alt.condition(nearest, alt.value(0.8), alt.value(0)),
            tooltip=[alt.Tooltip("time_s:Q", title=t("time_axis"), format=".2f")]
            + [alt.Tooltip(f"{n}:Q", format=".1f") for n in names],
        ).add_params(nearest)
    )
    return alt.layer(*layers).properties(height=250)


def _charts(session, critical) -> None:
    frame = session.to_dataframe()
    st.altair_chart(_time_chart(frame, "risk", "", critical, bands=True), width="stretch")
    options = {name: (symbol, unit) for symbol, name, unit in VARIABLES}
    chosen = st.segmented_control(
        t("chart_variable"), list(options), default="theta", key="chart_variable",
        format_func=lambda name: f"{options[name][0]} {t(name)}",
    ) or "theta"
    st.altair_chart(_time_chart(frame, chosen, options[chosen][1], critical), width="stretch")
    st.caption(t("chart_note"))


def _video() -> None:
    source = st.session_state.video_path
    if not source or not os.path.exists(source) or os.path.getsize(source) == 0:
        st.warning(t("video_missing"))
        return
    st.caption(t("video_note"))
    size = st.segmented_control(
        t("video_size"), list(video.SIZE_CHOICES), default=video.DEFAULT_SIZE, key="video_size",
        format_func=lambda key: t("size_original") if video.SIZE_CHOICES[key] is None else key,
    ) or video.DEFAULT_SIZE

    playable = source
    width = video.SIZE_CHOICES[size]
    if width is not None:
        # ย่อครั้งเดียวต่อหนึ่งขนาด แล้วเก็บไว้ใช้ซ้ำทุกครั้งที่หน้าเว็บรีรัน
        variants = st.session_state.video_variants
        if not os.path.exists(variants.get(size, "")):
            target = new_video_path()
            with st.spinner(t("resizing")):
                try:
                    video.rescale(source, target, width, crf=config.VIDEO_CRF)
                    variants[size] = target
                except (video.EncoderNotAvailable, subprocess.SubprocessError):
                    os.unlink(target)
                    st.warning(t("resize_failed"))
        playable = variants.get(size, source)

    st.video(playable, width=config.RESULT_VIDEO_WIDTH)
    with open(playable, "rb") as handle:
        st.download_button(
            t("download_video"), data=handle.read(), file_name="acl_analysed.mp4",
            mime="video/mp4", on_click="ignore", icon=":material/download:",
        )


def _exports(session) -> None:
    lang = current()
    participant = st.session_state.participant
    # คีย์รวมภาษาและผู้ทดสอบไว้ด้วย รายงานที่แคชไว้จึงไม่ค้างเป็นข้อมูลชุดเก่า
    # หลังแก้ข้อมูลผู้ทดสอบหรือสลับภาษา
    key = (lang, participant)
    cache = st.session_state.reports
    if key not in cache:
        source = st.session_state.source_label or t("camera_name")
        cache[key] = {
            "html": report.build_html(
                session, source, st.session_state.critical_image,
                participant=participant, lang=lang,
            )
        }
    entry = cache[key]
    has_chrome = report.find_chrome() is not None

    with st.container(horizontal=True):
        if has_chrome and "pdf" not in entry:
            if st.button(t("build_pdf"), type="primary", icon=":material/picture_as_pdf:"):
                with st.spinner(t("building_pdf")):
                    try:
                        entry["pdf"] = report.render_pdf(entry["html"])
                    except (report.ChromeNotFound, subprocess.SubprocessError):
                        entry["failed"] = True
                st.rerun()
        elif has_chrome:
            st.download_button(
                t("download_pdf"), data=entry["pdf"], file_name="acl_report.pdf",
                mime="application/pdf", type="primary", on_click="ignore",
                icon=":material/download:",
            )
        st.download_button(
            t("download_html"), data=entry["html"].encode("utf-8"), file_name="acl_report.html",
            mime="text/html", on_click="ignore", icon=":material/description:",
            type="secondary" if has_chrome else "primary",
        )
        st.download_button(
            t("download_csv"), data=report.csv_bytes(session, participant),
            file_name="acl_session.csv", mime="text/csv", on_click="ignore",
            icon=":material/table:",
        )
    if entry.pop("failed", False):
        st.error(t("pdf_failed"))
    if not has_chrome:
        st.caption(t("print_hint"))


def render(session) -> None:
    critical = session.critical_frame
    image = st.session_state.critical_image
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.html(_verdict_html(critical))
        st.subheader(t("breakdown"))
        st.html(_breakdown_html(critical))
    if image is not None:
        # คลิปแนวตั้งต้องจำกัดความกว้าง ไม่งั้นภาพสูงเกินหนึ่งจอ
        portrait = image.shape[0] > image.shape[1]
        right.image(image, caption=t("critical_caption"), width=320 if portrait else "stretch")

    _exports(session)

    charts, clip, summary, frames = st.tabs(
        [t("tab_charts"), t("tab_video"), t("tab_summary"), t("tab_frames")]
    )
    with charts:
        _charts(session, critical)
    with clip:
        _video()
    with summary:
        table = report.summarise(session, current()).T
        st.dataframe(
            table, width="stretch",
            column_config={c: st.column_config.NumberColumn(format="%.1f") for c in table},
        )
    with frames:
        # จัดรูปฝั่งเบราว์เซอร์ด้วย column_config แทน DataFrame.style ซึ่งสร้างสำเนาตาราง
        # เป็นสตริงใหม่ทุกครั้งที่หน้าเว็บรีรัน คลิปยาวหลายพันเฟรมคือหลายสิบ MB ต่อครั้ง
        table = session.to_dataframe()
        decimals = table.select_dtypes("float").columns
        st.dataframe(
            table, width="stretch", height=420, hide_index=True,
            column_config={
                name: st.column_config.NumberColumn(format="%.2f" if name == "time_s" else "%.1f")
                for name in decimals
            },
        )
