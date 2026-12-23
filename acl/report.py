"""สร้างรายงานสรุปผลการวิเคราะห์เป็นไฟล์ PDF

แปลง HTML เป็น PDF ด้วย Google Chrome แบบ headless เพราะการวางสระบน-ล่าง
และวรรณยุกต์ของภาษาไทยต้องใช้เอนจินจัดรูปอักษร (text shaping) ที่ครบถ้วน
ไลบรารีสร้าง PDF ทั่วไปวางรูปสระผิดตำแหน่ง ส่วน Chrome ใช้เอนจินเดียวกับที่
เรนเดอร์หน้าเว็บ จึงได้ผลตรงกับที่เห็นบนจอ

ข้อความบนกราฟใช้ภาษาอังกฤษ เพราะ matplotlib ไม่มีเอนจินจัดรูปอักษรไทย
"""

from __future__ import annotations

import base64
import html
import io
import math
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")  # ไม่มีหน้าต่างกราฟิก ต้องเรนเดอร์ลงไฟล์อย่างเดียว

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from .risk import BAND_HIGH, BAND_LOW, WEIGHTS  # noqa: E402

CHROME_CANDIDATES = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "google-chrome",
    "chromium",
)

# บนเครื่องแม่ข่าย Linux (เช่น Streamlit Cloud) Chromium เปิด sandbox ไม่ได้เพราะ
# คอนเทนเนอร์ปิด user namespace ไว้ และ /dev/shm เล็กเกินกว่าจะเรนเดอร์หน้าใหญ่ ๆ ได้
# บน macOS ไม่ต้องใส่ธงพวกนี้ พฤติกรรมเดิมจึงไม่เปลี่ยน
SERVER_FLAGS = ("--no-sandbox", "--disable-dev-shm-usage") if sys.platform.startswith("linux") else ()

SIDE_LABELS = {"left": "ขาซ้าย", "right": "ขาขวา"}

# ข้อความของรายงานสองภาษา ภาษาไทยเป็นค่าตั้งต้นของทุกฟังก์ชันในไฟล์นี้
TEXT = {
    "th": {
        "sides": SIDE_LABELS, "both": "รวม",
        "stats": ("ความเสี่ยงเฉลี่ย", "ความเสี่ยงสูงสุด", "มุมข้อเข่าน้อยสุด (°)",
                  "มุมข้อเข่าสูงสุด (°)", "Knee Valgus สูงสุด (°)",
                  "ความเร็วเชิงมุมสูงสุด (°/s)", "ความเร่งเชิงมุมสูงสุด (°/s²)"),
        "variables": ("θ มุมข้อเข่า (°)", "γ Knee Valgus (°)",
                      "ω ความเร็วเชิงมุม (°/s)", "α ความเร่งเชิงมุม (°/s²)"),
        "levels": {"Low": "ความเสี่ยงต่ำ", "Moderate": "ความเสี่ยงปานกลาง",
                   "High": "ความเสี่ยงสูง"},
        "genders": {"ชาย": "ชาย", "หญิง": "หญิง"},
        "participant": "{gender} · {age} ปี · {weight:.1f} กก. · {height:.1f} ซม. · BMI {bmi}",
        "tester": "ผู้ทดสอบ: {label}",
        "no_critical": "ไม่พบเฟรมที่คำนวณมุมข้อเข่าได้",
        "critical_note": ("เฟรมที่ {frame} · วินาทีที่ {time:.2f} · มุมข้อเข่าน้อยที่สุด "
                          "{theta:.1f}° · ค่าดัชนีมาจาก{side}ซึ่งเสี่ยงกว่า"),
        "print": "พิมพ์ / บันทึกเป็น PDF",
        "title": "รายงานการวิเคราะห์ความเสี่ยงการบาดเจ็บเอ็นไขว้หน้าหัวเข่า (ACL)",
        "meta": ("แหล่งข้อมูล: {source} · ความยาว {duration:.1f} วินาที · "
                 "วิเคราะห์ได้ {frames} เฟรม · อัตราเฟรม {fps:.0f} · ออกรายงาน {stamp} น."),
        "h_summary": "ตารางสรุป", "h_critical": "เฟรมวิกฤต (Critical Frame)",
        "h_risk": "ดัชนีความเสี่ยงตลอดช่วงที่วิเคราะห์",
        "h_angle": "มุมข้อเข่าตลอดช่วงที่วิเคราะห์",
        "criteria": "เกณฑ์", "dashed": "เส้นประบนกราฟคือเกณฑ์แบ่งระดับ",
    },
    "en": {
        "sides": {"left": "Left leg", "right": "Right leg"}, "both": "Both",
        "stats": ("Mean risk", "Peak risk", "Smallest knee angle (°)",
                  "Largest knee angle (°)", "Peak knee valgus (°)",
                  "Peak angular velocity (°/s)", "Peak angular acceleration (°/s²)"),
        "variables": ("θ Knee angle (°)", "γ Knee valgus (°)",
                      "ω Angular velocity (°/s)", "α Angular acceleration (°/s²)"),
        "levels": {"Low": "Low risk", "Moderate": "Moderate risk", "High": "High risk"},
        "genders": {"ชาย": "Male", "หญิง": "Female"},
        "participant": "{gender} · {age} y · {weight:.1f} kg · {height:.1f} cm · BMI {bmi}",
        "tester": "Participant: {label}",
        "no_critical": "No frame had a measurable knee angle",
        "critical_note": ("Frame {frame} · at {time:.2f} s · smallest knee angle "
                          "{theta:.1f}° · index taken from the {side}, the riskier one"),
        "print": "Print / save as PDF",
        "title": "Anterior cruciate ligament (ACL) injury risk report",
        "meta": ("Source: {source} · {duration:.1f} s long · {frames} frames analysed · "
                 "{fps:.0f} fps · issued {stamp}"),
        "h_summary": "Summary", "h_critical": "Critical frame",
        "h_risk": "Risk index over time", "h_angle": "Knee angle over time",
        "criteria": "Bands", "dashed": "dashed lines mark the band thresholds",
    },
}


@dataclass(frozen=True)
class Participant:
    """ข้อมูลผู้ทดสอบ — ใช้เป็นข้อมูลอ้างอิงในรายงานและ CSV เท่านั้น

    ห้ามให้ค่าพวกนี้ไหลเข้าสูตร risk_index เด็ดขาด แบบจำลองของรายงานมีตัวแปรอิสระ
    เพียงสี่ตัวคือ θ, γ, ω, α การใส่อายุหรือเพศเข้าไปในการคำนวณเป็นบั๊กเดิมที่แก้ไปแล้ว
    """

    age: int
    gender: str  # "ชาย" / "หญิง"
    weight_kg: float
    height_cm: float

    @property
    def bmi(self) -> float:
        """ดัชนีมวลกาย คืน NaN แทนการโยน error เมื่อส่วนสูงไม่สมเหตุสมผล"""
        if self.height_cm <= 0:
            return float("nan")
        height_m = self.height_cm / 100.0
        return self.weight_kg / (height_m * height_m)

    @property
    def label(self) -> str:
        """ข้อความสรุปหนึ่งบรรทัดภาษาไทย"""
        return self.describe("th")

    def describe(self, lang: str) -> str:
        """ข้อความสรุปหนึ่งบรรทัด ใช้แสดงเป็นชิปบนหน้าเว็บและในหัวรายงาน

        gender เก็บเป็นคำไทยเสมอ แล้วแปลตอนแสดงผลเท่านั้น คอลัมน์ใน CSV จึงมีค่าชุดเดียว
        ไม่ว่าจะใช้หน้าเว็บภาษาไหน นำไฟล์ของหลายคนมาต่อกันได้โดยไม่ต้องแปลงคำก่อน
        """
        words = TEXT[lang]
        bmi = self.bmi
        return words["participant"].format(
            gender=words["genders"].get(self.gender, self.gender), age=self.age,
            weight=self.weight_kg, height=self.height_cm,
            bmi="—" if math.isnan(bmi) else f"{bmi:.1f}",
        )


class ChromeNotFound(RuntimeError):
    """ไม่พบเบราว์เซอร์ที่ใช้แปลง HTML เป็น PDF ได้"""


def _stats(names, risk, theta, valgus, omega, alpha) -> dict:
    """ค่าสรุปของขาหนึ่งข้าง ค่า NaN จากเฟรมที่มองไม่เห็นขาถูกข้ามโดยอัตโนมัติ"""
    return dict(zip(names, (
        risk.mean(), risk.max(), theta.min(), theta.max(),
        valgus.max(), omega.abs().max(), alpha.abs().max(),
    )))


def summarise(session, lang: str = "th") -> pd.DataFrame:
    """ตารางสรุปสามแถว: ขาซ้าย ขาขวา และรวม

    แถว "รวม" ใช้คอลัมน์ risk ซึ่งเป็นค่าของขาที่เสี่ยงกว่าในแต่ละเฟรม
    จึงเป็นตัวเลขชุดเดียวกับที่ Critical Frame รายงาน
    """
    words = TEXT[lang]
    names = words["stats"]
    frame = session.to_dataframe()
    both = lambda name: pd.concat([frame[f"left_{name}"], frame[f"right_{name}"]])
    rows = {
        words["sides"]["left"]: _stats(names, *(frame[f"left_{n}"] for n in
                                      ("risk", "theta", "valgus", "omega", "alpha"))),
        words["sides"]["right"]: _stats(names, *(frame[f"right_{n}"] for n in
                                       ("risk", "theta", "valgus", "omega", "alpha"))),
        words["both"]: _stats(names, frame["risk"], both("theta"), both("valgus"),
                      both("omega"), both("alpha")),
    }
    return pd.DataFrame(rows).T


# สีประจำขาเดียวกับบนหน้าเว็บ แต่เข้มขึ้นให้อ่านออกบนกระดาษขาว
CHART_COLORS = {"Left": "#1B7FB3", "Right": "#C2447C"}


def _chart_png(frame, columns, labels, ylabel, bands=False) -> str:
    """เรนเดอร์กราฟหนึ่งรูปเป็น PNG ที่ฝังใน HTML ได้เลย"""
    figure, axes = plt.subplots(figsize=(9.0, 1.75), dpi=150)
    for column, label in zip(columns, labels):
        axes.plot(frame["time_s"], frame[column], linewidth=1.3, label=label,
                  color=CHART_COLORS[label])
    if bands:
        # เส้นเกณฑ์ เพื่อให้อ่านกราฟในไฟล์ PDF ได้โดยไม่ต้องเปิดหน้าเว็บดูคำอธิบาย
        for level, color in ((BAND_LOW, "#f59e0b"), (BAND_HIGH, "#ef4444")):
            axes.axhline(level, color=color, linewidth=0.9, linestyle="--", alpha=0.8)
    axes.set_xlabel("Time (s)")
    axes.set_ylabel(ylabel)
    axes.grid(alpha=0.25)
    axes.legend(loc="upper right", fontsize=8)
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", bbox_inches="tight")
    plt.close(figure)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


FRAME_MAX_WIDTH = 900


def _image_png(image_rgb) -> str:
    """เข้ารหัสภาพเฟรมวิกฤตเป็น PNG ฝังในหน้า

    ย่อภาพก่อน เพราะภาพ 1080p ที่เข้ารหัส base64 ทำให้ไฟล์ PDF ใหญ่เกินจำเป็น
    ขณะที่ความกว้างระดับนี้ก็เกินพอสำหรับพิมพ์ลงกระดาษ A4
    """
    image = image_rgb
    if image.shape[1] > FRAME_MAX_WIDTH:
        scale = FRAME_MAX_WIDTH / image.shape[1]
        image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    ok, encoded = cv2.imencode(".png", cv2.cvtColor(image, cv2.COLOR_RGB2BGR))
    if not ok:
        return ""
    return base64.b64encode(encoded.tobytes()).decode("ascii")


def _format(value) -> str:
    return "—" if value != value else f"{value:.1f}"


def _summary_table_html(summary: pd.DataFrame) -> str:
    head = "".join(f"<th>{html.escape(c)}</th>" for c in summary.columns)
    body = ""
    for name, row in summary.iterrows():
        cells = "".join(f"<td>{_format(v)}</td>" for v in row)
        body += f"<tr><th class='row'>{html.escape(name)}</th>{cells}</tr>"
    return f"<table><thead><tr><th></th>{head}</tr></thead><tbody>{body}</tbody></table>"


def build_html(session, source_label: str, critical_image=None,
               generated_at: datetime | None = None,
               participant: Participant | None = None, lang: str = "th") -> str:
    """ประกอบรายงานทั้งฉบับเป็น HTML หน้าเดียวที่ฝังภาพและกราฟไว้ในตัว"""
    frame = session.to_dataframe()
    words = TEXT[lang]
    critical = session.critical_frame
    stamp = (generated_at or datetime.now()).strftime("%d/%m/%Y %H:%M")
    duration = frame["time_s"].iloc[-1] if len(frame) else 0.0

    risk_chart = _chart_png(frame, ["left_risk", "right_risk"],
                            ["Left", "Right"], "ACL Risk Index", bands=True)
    angle_chart = _chart_png(frame, ["left_theta", "right_theta"],
                             ["Left", "Right"], "Knee angle (deg)")

    # บรรทัดผู้ทดสอบเป็นข้อมูลอ้างอิงเพิ่มเติมเท่านั้น ไม่มีผลต่อค่าที่คำนวณด้านล่าง
    participant_line = (
        f"<div class=\"muted\">{html.escape(words['tester'].format(label=participant.describe(lang)))}</div>"
        if participant is not None else ""
    )

    critical_block = f"<p class='muted'>{words['no_critical']}</p>"
    if critical is not None:
        side = critical.worst_side
        items = "".join(
            f"<div class='cell'><div class='key'>{html.escape(k)}</div>"
            f"<div class='val'>{_format(v)}</div></div>"
            for k, v in zip(
                words["variables"],
                (getattr(critical, f"{side}_{n}") for n in ("theta", "valgus", "omega", "alpha")),
            )
        )
        picture = ""
        if critical_image is not None:
            encoded = _image_png(critical_image)
            if encoded:
                picture = f"<img class='frame' src='data:image/png;base64,{encoded}'>"
        critical_block = f"""
<div class="critical">
  <div class="score">{critical.risk:.1f}</div>
  <div>
    <div class="level">{critical.level + " — " if lang == "th" else ""}{words["levels"][critical.level]}</div>
    <div class="muted">{words["critical_note"].format(
        frame=critical.frame_index, time=critical.time_s, theta=critical.min_theta,
        side=words["sides"][side] if lang == "th" else words["sides"][side].lower())}</div>
  </div>
</div>
<div class="detail">{picture}<div class="grid">{items}</div></div>"""

    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><title>ACL Report</title>
<style>
@page {{ size: A4; margin: 10mm 14mm; }}
body {{ font-family: "Thonburi", "Sarabun", "Leelawadee UI", "Tahoma",
       "Noto Sans Thai", "Helvetica Neue", sans-serif;
       color: #0f172a; font-size: 12px; line-height: 1.55; }}
h1 {{ font-size: 21px; margin: 0 0 2px; }}
h2 {{ break-after: avoid; font-size: 14px; margin: 14px 0 6px; border-bottom: 1px solid #cbd5e1;
      padding-bottom: 4px; }}
.muted {{ color: #64748b; font-size: 11px; }}
table {{ border-collapse: collapse; width: 100%; font-size: 11px; }}
th, td {{ border: 1px solid #cbd5e1; padding: 5px 7px; text-align: right; }}
thead th {{ background: #f1f5f9; text-align: center; font-weight: 600; }}
th.row {{ text-align: left; background: #f8fafc; white-space: nowrap; }}
.critical {{ display: flex; align-items: center; gap: 18px;
             border: 1px solid #cbd5e1; border-radius: 10px; padding: 7px 16px; }}
.score {{ font-size: 40px; font-weight: 700; }}
.level {{ font-size: 15px; font-weight: 600; }}
.detail {{ display: flex; gap: 10px; margin-top: 9px; align-items: flex-start; }}
.grid {{ flex: 1; display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }}
.cell {{ border: 1px solid #e2e8f0; border-radius: 8px; padding: 7px 9px; }}
.key {{ color: #64748b; font-size: 10px; }}
.val {{ font-size: 16px; font-weight: 600; }}
/* คลิปแนวตั้งสูงกว่าแนวนอนมาก จำกัดความสูงไว้ให้รายงานจบในหน้าเดียว */
img.frame {{ max-width: 52%; max-height: 140px; border-radius: 8px; }}
img.chart {{ width: 100%; margin-top: 4px; }}
footer {{ margin-top: 12px; color: #64748b; font-size: 10px;
          border-top: 1px solid #cbd5e1; padding-top: 7px; }}
/* แถบปุ่มสั่งพิมพ์ สำหรับคนที่เปิดไฟล์ HTML นี้เอง เพราะเป็นทางเดียวที่ได้ PDF
   เมื่อเครื่องที่รันแอปไม่มี Chrome ให้เรียก ซ่อนตอนพิมพ์ จึงไม่ติดไปในไฟล์ PDF */
.printbar {{ position: fixed; top: 14px; right: 14px; }}
.printbar button {{ font: inherit; padding: 9px 15px; border-radius: 9px;
       border: 0; background: #0f172a; color: #f8fafc; cursor: pointer; }}
@media print {{ .printbar {{ display: none; }} body {{ margin: 0; }} }}
/* จอแคบ ๆ ปุ่มลอยจะทับหัวเรื่องที่ตัดบรรทัด จึงให้ไหลไปตามเนื้อหาแทน */
@media (max-width: 700px) {{ .printbar {{ position: static; margin-bottom: 10px; }} }}
</style></head><body>

<div class="printbar"><button onclick="window.print()">{words["print"]}</button></div>

<h1>{words["title"]}</h1>
<div class="muted">{words["meta"].format(
    source=html.escape(source_label), duration=duration, frames=len(frame),
    fps=session.fps, stamp=stamp)}</div>
{participant_line}

<h2>{words["h_summary"]}</h2>
{_summary_table_html(summarise(session, lang))}

<h2>{words["h_critical"]}</h2>
{critical_block}

<h2>{words["h_risk"]}</h2>
<img class="chart" src="data:image/png;base64,{risk_chart}">

<h2>{words["h_angle"]}</h2>
<img class="chart" src="data:image/png;base64,{angle_chart}">

<footer>
R<sub>ACL</sub> = 100 · [{WEIGHTS[0]:.2f}·f(θ) + {WEIGHTS[1]:.2f}·f(γ) + {WEIGHTS[2]:.2f}·f(ω) + {WEIGHTS[3]:.2f}·f(α)] ·
{words["criteria"]} Low &lt; {BAND_LOW:.0f} ≤ Moderate &lt; {BAND_HIGH:.0f} ≤ High ·
{words["dashed"]}
</footer>
</body></html>"""


def find_chrome() -> str | None:
    """หาเบราว์เซอร์ที่ใช้แปลงเป็น PDF ได้ คืน None เมื่อไม่พบ"""
    for candidate in CHROME_CANDIDATES:
        if Path(candidate).exists():
            return candidate
        found = shutil.which(candidate)
        if found:
            return found
    return None


def render_pdf(page_html: str, timeout: float = 60.0) -> bytes:
    """แปลง HTML เป็น PDF ด้วย Chrome แบบ headless"""
    browser = find_chrome()
    if browser is None:
        raise ChromeNotFound(
            "ไม่พบ Google Chrome ในเครื่อง จึงสร้างไฟล์ PDF ไม่ได้\n"
            "ติดตั้ง Chrome แล้วลองใหม่ หรือดาวน์โหลดผลรายเฟรมเป็น CSV แทน"
        )

    with tempfile.TemporaryDirectory() as workspace:
        source = Path(workspace) / "report.html"
        target = Path(workspace) / "report.pdf"
        source.write_text(page_html, encoding="utf-8")
        subprocess.run(
            # ห้ามใส่ --user-data-dir: โหมด headless ใช้โปรไฟล์ชั่วคราวอยู่แล้ว
            # และการบังคับโปรไฟล์ใหม่ทำให้ Chrome ค้างเมื่อผู้ใช้เปิด Chrome ไว้อยู่
            [
                browser, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                f"--print-to-pdf={target}",
                "--virtual-time-budget=8000",
                *SERVER_FLAGS,
                source.as_uri(),
            ],
            check=True, capture_output=True, timeout=timeout,
        )
        if not target.exists():
            raise ChromeNotFound("Chrome ทำงานแล้วแต่ไม่ได้สร้างไฟล์ PDF ออกมา")
        return target.read_bytes()


def build_pdf(session, source_label: str, critical_image=None,
              participant: Participant | None = None, lang: str = "th") -> bytes:
    """ทางลัดที่ใช้จริงในหน้าเว็บ: ประกอบ HTML แล้วแปลงเป็น PDF"""
    return render_pdf(build_html(session, source_label, critical_image,
                                  participant=participant, lang=lang))


def csv_bytes(session, participant: Participant | None = None) -> bytes:
    """ส่งออกผลรายเฟรมเป็น CSV โดยเลือกแปะคอลัมน์ผู้ทดสอบซ้ำทุกแถว

    ทำให้นำ CSV ของหลายคนมาต่อกันเป็นตารางเดียวเพื่อวิเคราะห์รวมได้ทันที
    โดยไม่ต้องเปิดไฟล์แยกดูว่าแถวไหนเป็นของใคร เมื่อไม่มีผู้ทดสอบ ผลลัพธ์ต้อง
    เหมือนกับ session.to_csv_bytes() ทุกไบต์ จึงปล่อยให้ฟังก์ชันนั้นยังเป็น
    ทางลัดเดิมสำหรับกรณีไม่มีผู้ทดสอบ
    """
    frame = session.to_dataframe()
    if participant is not None:
        frame = frame.copy()
        frame.insert(0, "participant_bmi", participant.bmi)
        frame.insert(0, "participant_height_cm", participant.height_cm)
        frame.insert(0, "participant_weight_kg", participant.weight_kg)
        frame.insert(0, "participant_gender", participant.gender)
        frame.insert(0, "participant_age", participant.age)
    return frame.to_csv(index=False).encode("utf-8-sig")
