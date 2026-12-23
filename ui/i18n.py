"""ข้อความบนหน้าเว็บสองภาษา

หนึ่งคีย์ต่อหนึ่งคู่ (ไทย, อังกฤษ) วางติดกันเพื่อให้แก้ข้อความแล้วไม่ลืมอีกภาษา
tests/test_ui.py ตรวจว่าทุกคีย์มีครบทั้งสองภาษาและใช้ตัวแปรชุดเดียวกัน
"""

from __future__ import annotations

import streamlit as st

LANGUAGES = {"th": "ไทย", "en": "English"}

TEXT: dict[str, tuple[str, str]] = {
    "nav_analyse": ("วิเคราะห์", "Analyse"),
    "nav_principles": ("หลักการคำนวณ", "How it works"),
    "language": ("ภาษา", "Language"),
    # ---- หน้าแรก
    "hero_title": ("ดูว่าเข่ารับแรงอย่างไรตอนลงสู่พื้น", "See how a knee takes a landing"),
    "hero_body": (
        "อัปโหลดคลิปกระโดดลงพื้นหรือเปิดกล้อง ระบบจะหาตำแหน่งสะโพก เข่า ข้อเท้า "
        "แล้วคำนวณดัชนีความเสี่ยงการบาดเจ็บเอ็นไขว้หน้า (ACL) ให้ทุกเฟรม",
        "Upload a jump-landing clip or turn on your camera. The system locates the hip, knee "
        "and ankle, then scores the risk of an anterior cruciate ligament (ACL) injury on "
        "every frame.",
    ),
    "tips_title": ("ถ่ายให้วัดได้แม่น", "Film it so it can be measured"),
    "tips": (
        "- เห็นสะโพก เข่า และข้อเท้าครบทั้งสองข้างตลอดคลิป\n"
        "- วางกล้องนิ่ง ห่าง 2–3 เมตร หันเข้าหาด้านหน้าของผู้ทดสอบ\n"
        "- แสงพอ และมีคนในภาพเพียงคนเดียว",
        "- Keep both hips, knees and ankles in frame for the whole clip\n"
        "- Hold the camera still, 2–3 metres away, facing the participant\n"
        "- Use good light, with only one person in view",
    ),
    "disclaimer": (
        "ใช้เพื่อการศึกษาและคัดกรองเบื้องต้น ไม่ใช่การวินิจฉัยทางการแพทย์",
        "For education and early screening. This is not a medical diagnosis.",
    ),
    # ---- ผู้ทดสอบ
    "participant_title": ("ข้อมูลผู้ทดสอบ", "Participant"),
    "participant_help": (
        "ใช้ระบุเจ้าของผลในรายงานและ CSV เท่านั้น ไม่มีผลต่อค่าความเสี่ยง",
        "Only labels the report and CSV. It never affects the risk score.",
    ),
    "age": ("อายุ (ปี)", "Age (years)"),
    "gender": ("เพศ", "Gender"),
    "weight": ("น้ำหนัก (กก.)", "Weight (kg)"),
    "height": ("ส่วนสูง (ซม.)", "Height (cm)"),
    "save_participant": ("บันทึกและไปต่อ", "Save and continue"),
    "edit_participant": ("แก้ไขข้อมูล", "Edit details"),
    # ---- แหล่งข้อมูล
    "source_title": ("เลือกแหล่งวิดีโอ", "Choose a video source"),
    "source_label": ("แหล่งวิดีโอ", "Video source"),
    "source_file": ("อัปโหลดคลิป", "Upload a clip"),
    "source_camera": ("ใช้กล้อง", "Use camera"),
    "camera_name": ("กล้องผ่านเบราว์เซอร์", "Browser camera"),
    "uploader": ("คลิปวิดีโอ", "Video clip"),
    "start": ("เริ่มวิเคราะห์", "Start analysis"),
    "stop": ("หยุด", "Stop"),
    "camera_help": (
        "ภาพมาจากกล้องของอุปกรณ์ที่คุณเปิดเว็บอยู่ กดเปิดกล้อง อนุญาตการใช้กล้อง "
        "แล้วกดหยุดเมื่อทดสอบเสร็จ ผลสรุปจะขึ้นให้เอง",
        "Video comes from the device you are using now. Start the camera, allow access, and "
        "stop when the test is done. The results then appear by themselves.",
    ),
    "camera_start": ("เปิดกล้อง", "Start camera"),
    "camera_stop": ("หยุดและดูผล", "Stop and see results"),
    "camera_device": ("เลือกกล้อง", "Choose camera"),
    "camera_ask": ("กรุณาอนุญาตให้เว็บไซต์ใช้กล้อง", "Please allow this site to use the camera"),
    "camera_missing": ("ไม่พบกล้องในอุปกรณ์นี้", "No camera was found on this device"),
    "camera_denied": (
        "เบราว์เซอร์ไม่อนุญาตให้ใช้กล้อง เปิดสิทธิ์ในการตั้งค่าเว็บไซต์แล้วลองใหม่",
        "Camera access is blocked. Allow it in the site settings and try again.",
    ),
    "camera_api": (
        "เบราว์เซอร์นี้เปิดกล้องไม่ได้ ต้องเปิดเว็บผ่าน HTTPS หรือ localhost",
        "This browser cannot open the camera. Use HTTPS or localhost.",
    ),
    "camera_runtime": (
        "โหมดกล้องใช้ได้เมื่อรันผ่าน `streamlit run app.py` เท่านั้น",
        "Camera mode only works when started with `streamlit run app.py`.",
    ),
    # ---- ระหว่างวิเคราะห์
    "preparing_model": (
        "กำลังเตรียมโมเดลตรวจจับท่าทาง ครั้งแรกอาจใช้เวลาสักครู่",
        "Preparing the pose model. The first run can take a moment.",
    ),
    "progress": ("วิเคราะห์แล้ว {done} จาก {total} เฟรม", "Analysed {done} of {total} frames"),
    "progress_open": ("วิเคราะห์แล้ว {done} เฟรม", "Analysed {done} frames"),
    "current_level": (
        "ระดับสูงสุดในช่วง {seconds:.0f} วินาทีล่าสุด", "Highest level in the last {seconds:.0f} seconds",
    ),
    "no_person": ("ยังไม่เห็นขาในภาพ", "No legs visible yet"),
    "variable": ("ตัวแปร", "Variable"),
    "theta": ("มุมข้อเข่า", "Knee angle"),
    "valgus": ("Knee valgus", "Knee valgus"),
    "omega": ("ความเร็วเชิงมุม", "Angular velocity"),
    "alpha": ("ความเร่งเชิงมุม", "Angular acceleration"),
    "risk": ("ดัชนีความเสี่ยง", "Risk index"),
    "left": ("ซ้าย", "Left"),
    "right": ("ขวา", "Right"),
    "left_leg": ("ขาซ้าย", "Left leg"),
    "right_leg": ("ขาขวา", "Right leg"),
    # ---- ข้อผิดพลาด
    "err_no_file": ("เลือกคลิปก่อน แล้วกดเริ่มวิเคราะห์", "Choose a clip first, then start the analysis."),
    "err_unreadable": (
        "เปิดคลิปนี้ไม่ได้ แปลงเป็น .mp4 (H.264) แล้วอัปโหลดใหม่",
        "This clip cannot be opened. Convert it to .mp4 (H.264) and upload it again.",
    ),
    "err_model": (
        "ดาวน์โหลดโมเดลตรวจจับท่าทางไม่สำเร็จ ตรวจอินเทอร์เน็ตแล้วลองใหม่ "
        "หรือดาวน์โหลดเองตามวิธีใน README",
        "The pose model could not be downloaded. Check the connection and try again, or "
        "download it manually as described in the README.",
    ),
    "err_encoder": (
        "เครื่องนี้ไม่มีตัวเข้ารหัสวิดีโอ ติดตั้ง ffmpeg แล้วลองใหม่",
        "This machine has no video encoder. Install ffmpeg and try again.",
    ),
    "err_no_joints": (
        "ไม่เห็นสะโพก เข่า และข้อเท้าชัดพอที่จะวัดได้ ถ่ายใหม่ให้เห็นขาครบทั้งตัวในที่ที่แสงพอ",
        "The hips, knees and ankles were not clear enough to measure. Film again with the whole "
        "leg in view and enough light.",
    ),
    # ---- ผลลัพธ์
    "new_analysis": ("วิเคราะห์คลิปใหม่", "Analyse another clip"),
    "level_Low": ("ความเสี่ยงต่ำ", "Low risk"),
    "level_Moderate": ("ความเสี่ยงปานกลาง", "Moderate risk"),
    "level_High": ("ความเสี่ยงสูง", "High risk"),
    "verdict_note": (
        "วัดที่เฟรมวิกฤต วินาทีที่ {time:.2f} (เฟรม {frame}) ซึ่งเข่างอลึกที่สุดที่ {theta:.1f}° "
        "ใช้ค่าของ{side}ซึ่งเสี่ยงกว่า",
        "Measured at the critical frame, {time:.2f} s (frame {frame}), where the knee is bent "
        "deepest at {theta:.1f}°. Taken from the {side}, the riskier one.",
    ),
    "verdict_other": ("{side}ในเฟรมเดียวกันได้ {risk}", "The {side} scored {risk} on the same frame."),
    "breakdown": ("คะแนนมาจากไหน", "Where the score comes from"),
    "breakdown_points": ("{points:.1f} จาก {maximum:.0f}", "{points:.1f} of {maximum:.0f}"),
    "critical_caption": ("เฟรมวิกฤต", "Critical frame"),
    "tab_charts": ("กราฟ", "Charts"),
    "tab_video": ("วิดีโอ", "Video"),
    "tab_summary": ("สรุปสองขา", "Leg comparison"),
    "tab_frames": ("ทุกเฟรม", "Every frame"),
    "chart_variable": ("ตัวแปรที่แสดง", "Variable shown"),
    "chart_note": (
        "เส้นตั้งคือเฟรมวิกฤต เส้นประแนวนอนคือเกณฑ์แบ่งระดับ ชี้ที่กราฟเพื่ออ่านค่า",
        "The vertical line is the critical frame. Dashed lines are the band thresholds. "
        "Point at the chart to read values.",
    ),
    "time_axis": ("เวลา (วินาที)", "Time (s)"),
    "leg": ("ขา", "Leg"),
    "video_size": ("ความละเอียดไฟล์", "File resolution"),
    "size_original": ("ขนาดเต็ม", "Full size"),
    "video_note": (
        "ค่าทุกตัวแปรฝังอยู่ในภาพ หยุดที่เฟรมไหนก็อ่านค่าของเฟรมนั้นได้",
        "Every value is burned into the picture, so you can pause on any frame and read it.",
    ),
    "resizing": ("กำลังเปลี่ยนความละเอียด", "Changing resolution"),
    "resize_failed": (
        "เปลี่ยนความละเอียดไม่สำเร็จ จึงแสดงขนาดเต็มแทน",
        "Resolution could not be changed, so the full-size video is shown.",
    ),
    "video_missing": (
        "บันทึกวิดีโอผลลัพธ์ไม่สำเร็จ แต่ตัวเลขและรายงานยังใช้ได้ครบ",
        "The result video could not be saved. The numbers and report are still complete.",
    ),
    "download_video": ("ดาวน์โหลดวิดีโอ", "Download video"),
    "download_csv": ("ดาวน์โหลด CSV", "Download CSV"),
    "download_html": ("ดาวน์โหลดรายงาน (HTML)", "Download report (HTML)"),
    "print_hint": (
        "เปิดไฟล์แล้วกด Ctrl+P หรือ ⌘P เพื่อบันทึกเป็น PDF",
        "Open the file and press Ctrl+P or ⌘P to save it as a PDF.",
    ),
    "build_pdf": ("สร้างรายงาน PDF", "Create PDF report"),
    "building_pdf": ("กำลังสร้างรายงาน", "Creating the report"),
    "download_pdf": ("ดาวน์โหลดรายงาน PDF", "Download PDF report"),
    "pdf_failed": (
        "สร้าง PDF ไม่สำเร็จ ดาวน์โหลดรายงาน HTML แล้วสั่งพิมพ์แทนได้",
        "The PDF could not be created. Download the HTML report and print it instead.",
    ),
}


def current() -> str:
    lang = st.session_state.get("lang")
    return lang if lang in LANGUAGES else "th"


def t(key: str, **values) -> str:
    text = TEXT[key][0 if current() == "th" else 1]
    return text.format(**values) if values else text


def level_name(level: str) -> str:
    return t(f"level_{level}")


def leg_name(side: str) -> str:
    """ชื่อขาสำหรับแทรกกลางประโยค"""
    name = t(f"{side}_leg")
    return name if current() == "th" else name.lower()
