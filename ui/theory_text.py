"""เนื้อหาของหน้าหลักการคำนวณ สองภาษา

แยกจาก i18n.py เพราะเป็นบทความ ไม่ใช่ป้ายบนปุ่ม ค่าคงที่ทุกตัวแทรกจาก acl/risk.py
"""

from __future__ import annotations

from acl import risk

from . import config

SCENE_TEXT = {
    "th": {
        "steps": [
            {"tab": "หาข้อต่อ", "title": "เริ่มจากจุดสามจุด",
             "body": "MediaPipe หาตำแหน่งสะโพก เข่า และข้อเท้าจากภาพ แล้วให้พิกัดสามมิติเป็นเมตร การคำนวณทั้งหมดหลังจากนี้ใช้แค่สามจุดนี้กับเวลา"},
            {"tab": "มุมข้อเข่า θ", "title": "เข่างอแค่ไหน",
             "body": "ลากเวกเตอร์จากเข่าไปสะโพก (u) และจากเข่าไปข้อเท้า (v) ผลคูณเชิงจุดบอกมุมระหว่างสองเวกเตอร์ ขาเหยียดตรงได้ 180°"},
            {"tab": "Valgus γ", "title": "เข่าบิดเข้าด้านในแค่ไหน",
             "body": "ฉายขาลงบนระนาบด้านหน้าเหมือนเงาบนผนัง แล้ววัดว่าเข่าห่างจากเส้นตรงสะโพกถึงข้อเท้าเท่าไร เข่าอยู่บนเส้นพอดีได้ 0°"},
            {"tab": "ความเร็ว ω", "title": "เข่างอเร็วแค่ไหน",
             "body": "เทียบมุมของเฟรมนี้กับเฟรมก่อนหน้า แล้วหารด้วยเวลาที่ผ่านไป เส้นสีเหลืองคือท่าของเฟรมก่อน ๆ ยิ่งห่างกันยิ่งเร็ว"},
            {"tab": "ความเร่ง α", "title": "ความเร็วเปลี่ยนกะทันหันแค่ไหน",
             "body": "ทำแบบเดิมอีกครั้งกับความเร็ว ค่าสูงแปลว่าเข่าถูกเร่งหรือเบรกอย่างฉับพลัน เช่นตอนเท้าแตะพื้น"},
            {"tab": "ดัชนี R", "title": "รวมเป็นคะแนนเดียว",
             "body": "ปรับทั้งสี่ค่าให้อยู่ในช่วง 0 ถึง 1 คูณน้ำหนัก แล้วบวกกัน เส้นที่เปลี่ยนสีกลางข้อเข่าคือเอ็นไขว้หน้า สีบอกระดับความเสี่ยงของเฟรมนี้"},
        ],
        "hip": "สะโพก", "knee": "เข่า", "ankle": "ข้อเท้า", "thigh_vector": "u ต้นขา", "shank_vector": "v หน้าแข้ง",
        "offset": "ระยะเบี่ยง", "span": "สะโพกถึงข้อเท้า", "cm": "ซม.", "m": "ม.", "sec": "วินาที",
        "note_theta": "ยิ่งน้อยยิ่งงอลึก", "note_gamma": "ยิ่งมากยิ่งเสี่ยงต่อ ACL",
        "averaged": f"หลังเฉลี่ย {config.SMOOTHING_WINDOW} เฟรมล่าสุด", "bending": "ค่าลบ: เข่ากำลังงอ", "straightening": "ค่าบวก: เข่ากำลังเหยียด", "still": "เข่าแทบไม่ขยับ",
        "note_alpha": "ดัชนีใช้ขนาดของค่านี้ ไม่สนเครื่องหมาย",
        "level_Low": "ความเสี่ยงต่ำ", "level_Moderate": "ความเสี่ยงปานกลาง", "level_High": "ความเสี่ยงสูง",
        "play": "เล่น", "pause": "หยุด", "go_critical": "ไปที่เฟรมวิกฤต", "contact": "แตะพื้น", "critical": "วิกฤต",
        "p_depth": "มุมเข่าตอนงอลึกสุด", "p_inward": "เข่าบิดเข้าใน", "p_absorb": "เวลาที่ใช้ยุบตัวรับแรง",
        "hint": "ลากเพื่อหมุนดูรอบขา", "reset": "มุมกล้องเดิม", "chart_hint": "ลากกราฟเพื่อเลื่อนเวลา",
        "view_label": "โมเดลสามมิติของขาขณะลงสู่พื้น", "chart_label": "เลื่อนเวลา",
        "no_webgl": "เบราว์เซอร์นี้แสดงภาพสามมิติไม่ได้ สูตรและกราฟด้านล่างยังใช้งานได้ตามปกติ",
    },
    "en": {
        "steps": [
            {"tab": "Find the joints", "title": "It starts with three points",
             "body": "MediaPipe finds the hip, knee and ankle in the picture and returns 3D coordinates in metres. Everything after this uses only these three points and time."},
            {"tab": "Knee angle θ", "title": "How far is the knee bent?",
             "body": "Draw one vector from knee to hip (u) and one from knee to ankle (v). Their dot product gives the angle between them. A straight leg reads 180°."},
            {"tab": "Valgus γ", "title": "How far has the knee caved in?",
             "body": "Project the leg onto the frontal plane, like a shadow on a wall. Then measure how far the knee sits from the straight hip-to-ankle line. On the line, the result is 0°."},
            {"tab": "Velocity ω", "title": "How fast is it bending?",
             "body": "Compare this frame's angle with the previous one and divide by the time between them. The yellow lines are earlier poses: the wider the gaps, the faster the knee."},
            {"tab": "Acceleration α", "title": "How abruptly does the speed change?",
             "body": "Do the same again, this time with velocity. A large value means the knee was suddenly sped up or braked, as it is when the foot hits the floor."},
            {"tab": "Risk index R", "title": "Combine them into one score",
             "body": "Scale all four values to between 0 and 1, multiply by their weights and add them up. The coloured band inside the knee is the ACL. Its colour shows this frame's risk level."},
        ],
        "hip": "Hip", "knee": "Knee", "ankle": "Ankle", "thigh_vector": "u thigh", "shank_vector": "v shank",
        "offset": "offset", "span": "hip to ankle", "cm": "cm", "m": "m", "sec": "s",
        "note_theta": "Smaller means a deeper bend", "note_gamma": "Larger means more risk to the ACL",
        "averaged": f"After averaging the last {config.SMOOTHING_WINDOW} frames.", "bending": "Negative: the knee is bending", "straightening": "Positive: the knee is straightening", "still": "The knee is almost still",
        "note_alpha": "The index uses its size and ignores the sign",
        "level_Low": "Low risk", "level_Moderate": "Moderate risk", "level_High": "High risk",
        "play": "Play", "pause": "Pause", "go_critical": "Go to critical frame", "contact": "contact", "critical": "critical",
        "p_depth": "Knee angle at deepest bend", "p_inward": "Knee rotated inward", "p_absorb": "Time spent absorbing the landing",
        "hint": "Drag to look around the leg", "reset": "Reset view", "chart_hint": "drag the chart to move through time",
        "view_label": "3D model of a leg during landing", "chart_label": "Move through time",
        "no_webgl": "This browser cannot show 3D graphics. The formulas and chart still work as normal.",
    },
}


def _weights_table(lang: str) -> str:
    names = {
        "th": ("ตัวแปร", "ปรับให้อยู่ในช่วง 0–1", "น้ำหนัก"),
        "en": ("Variable", "Scaled to 0–1", "Weight"),
    }[lang]
    labels = {
        "th": ("θ มุมข้อเข่า", "γ Knee valgus", "ω ความเร็วเชิงมุม", "α ความเร่งเชิงมุม"),
        "en": ("θ Knee angle", "γ Knee valgus", "ω Angular velocity", "α Angular acceleration"),
    }[lang]
    ref = risk.THETA_REF
    scaled = (f"({ref:.0f} − θ) / {ref:.0f}", f"γ / {risk.VALGUS_REF:.0f}",
              f"\\|ω\\| / {risk.OMEGA_REF:.0f}", f"\\|α\\| / {risk.ALPHA_REF:.0f}")
    rows = "".join(f"| {a} | {b} | {w:.2f} |\n" for a, b, w in zip(labels, scaled, risk.WEIGHTS))
    return f"| {names[0]} | {names[1]} | {names[2]} |\n|---|---|---|\n{rows}"


def page_text(lang: str) -> dict:
    low, high, window = risk.BAND_LOW, risk.BAND_HIGH, config.SMOOTHING_WINDOW
    w = [f"{value:.2f}" for value in risk.WEIGHTS]
    index_formula = (
        rf"R = 100\,\bigl({w[0]}f_\theta + {w[1]}f_\gamma + {w[2]}f_\omega + {w[3]}f_\alpha\bigr)"
    )
    maths = {
        "theta": [r"\vec{u} = H - K, \qquad \vec{v} = A - K",
                  r"\theta = \arccos\!\left(\frac{\vec{u}\cdot\vec{v}}{\lVert\vec{u}\rVert\,\lVert\vec{v}\rVert}\right)"],
        "gamma": [r"d = \frac{\lvert (A-H)_x (K-H)_y - (A-H)_y (K-H)_x \rvert}{\lVert A-H \rVert_{xy}}",
                  r"\gamma = \arctan\!\left(\frac{d}{\lVert A-H \rVert_{xy}}\right)"],
        "rates": [rf"\bar{{\theta}}_t = \frac{{1}}{{{window}}}\sum_{{i=0}}^{{{window - 1}}}\theta_{{t-i}}",
                  r"\omega_t = \frac{\bar{\theta}_t - \bar{\theta}_{t-1}}{\Delta t}, \qquad"
                  r"\alpha_t = \frac{\bar{\omega}_t - \bar{\omega}_{t-1}}{\Delta t}"],
        "index": [index_formula, r"f = \min\bigl(1, \max(0, \cdot)\bigr)"],
        "critical": [r"t^{*} = \arg\min_t \; \min\bigl(\theta_{t}^{\text{L}},\, \theta_{t}^{\text{R}}\bigr)",
                     r"R_{\text{test}} = \max\bigl(R_{t^{*}}^{\text{L}},\, R_{t^{*}}^{\text{R}}\bigr)"],
    }
    if lang == "th":
        return {
            "title": "จากภาพขาสามจุด สู่คะแนนความเสี่ยง",
            "intro": "ไล่ดูทีละขั้นบนโมเดลสามมิติ ปรับท่าลงพื้นด้วยแถบเลื่อนข้างโมเดล แล้วดูตัวเลขในสูตรเปลี่ยนตาม",
            "scene_note": "การเคลื่อนไหวในโมเดลเป็นท่าจำลอง ไม่ใช่ข้อมูลของผู้ทดสอบ แต่ใช้สมการและค่าคงที่ชุดเดียวกับหน้าวิเคราะห์ทุกประการ",
            "sections": [
                {"title": "มุมข้อเข่ามาจากผลคูณเชิงจุด", "maths": maths["theta"], "body":
                 "ผลคูณเชิงจุดของสองเวกเตอร์เท่ากับผลคูณของความยาวกับโคไซน์ของมุมระหว่างกัน เมื่อหารความยาวออกจึงเหลือแค่โคไซน์ แล้วใช้ arccos แปลงกลับเป็นมุม\n\n"
                 "เพราะหารความยาวออกไปแล้ว ผลจึงไม่ขึ้นกับความสูงของผู้ทดสอบหรือระยะห่างจากกล้อง"},
                {"title": "Valgus วัดจากระยะตั้งฉาก ไม่ใช่มุมระหว่างกระดูก", "maths": maths["gamma"], "body":
                 "มองจากด้านหน้า ผลคูณเชิงเวกเตอร์ให้พื้นที่สี่เหลี่ยมด้านขนาน หารด้วยความยาวฐานจะได้ความสูง ซึ่งก็คือระยะที่เข่าหลุดจากแนวสะโพกถึงข้อเท้า\n\n"
                 "ถ้าวัดมุมระหว่างต้นขากับหน้าแข้งตรง ๆ ค่าจะปนกับการงอเข่า ในคลิปจริงวิธีนั้นให้ค่าถึง 165° ทั้งที่แบบจำลองคาดไว้ไม่เกิน "
                 f"{risk.VALGUS_REF:.0f}°\n\nสูตรนี้วัดขนาดการเบี่ยง จึงไม่แยกว่าเข่าเบี่ยงเข้าในหรือออกนอก"},
                {"title": "ความเร็วและความเร่งต้องกรองก่อน", "maths": maths["rates"], "body":
                 "วิดีโอให้ค่าเป็นเฟรม ๆ จึงประมาณอนุพันธ์ด้วยผลต่างของสองเฟรมที่ติดกัน การหารด้วย Δt ที่เล็กมากขยายความคลาดเคลื่อนของการตรวจจับ และทำสองรอบก็ขยายสองรอบ\n\n"
                 f"ระบบจึงเฉลี่ยมุมและความเร็ว {window} เฟรมล่าสุดก่อนหาผลต่าง ขณะยืนนิ่งซึ่ง α ควรเป็นศูนย์ การกรองลดค่ารบกวนจากราว 1,100 เหลือราว 100°/s²"},
                {"title": "ดัชนีความเสี่ยงคือผลรวมถ่วงน้ำหนัก", "maths": maths["index"], "body":
                 "ตัวแปรทั้งสี่มีหน่วยต่างกัน จึงต้องหารด้วยค่าอ้างอิงให้อยู่ในช่วง 0 ถึง 1 ก่อน แล้วค่อยคูณน้ำหนัก น้ำหนักรวมกันได้ 1 พอดี คะแนนจึงอยู่ระหว่าง 0 ถึง 100\n\n"
                 + _weights_table(lang) +
                 f"\nต่ำกว่า {low:.0f} คือความเสี่ยงต่ำ ตั้งแต่ {low:.0f} ถึงต่ำกว่า {high:.0f} คือปานกลาง และตั้งแต่ {high:.0f} ขึ้นไปคือสูง"},
                {"title": "ผลของการทดสอบอ่านที่เฟรมวิกฤต", "maths": maths["critical"], "body":
                 "คลิปหนึ่งมีหลายร้อยเฟรม ระบบเลือกเฟรมที่เข่างอลึกที่สุดเป็นตัวแทน เพราะแบบจำลองถือว่าเป็นจังหวะที่ข้อเข่ารับแรงมากที่สุด แล้วรายงานค่าของขาข้างที่เสี่ยงกว่า\n\n"
                 "คะแนนสูงสุดของทั้งคลิปอาจเกิดที่เฟรมอื่นได้ ดูได้จากตารางสรุปสองขาในหน้าวิเคราะห์"},
            ],
            "example_title": "ลองคำนวณหนึ่งเฟรม",
            "example_intro": "สมมติพิกัดเป็นเมตร สะโพก ({}, {}, {}) เข่า ({}, {}, {}) ข้อเท้า ({}, {}, {}) และเข่ากำลังงอด้วยความเร็ว {omega}°/s ความเร่ง {alpha}°/s²",
            "example_columns": ["ตัวแปร", "ค่าที่วัดได้", "ค่าอ้างอิง", "หลังปรับสเกล", "น้ำหนัก", "คะแนน"],
            "example_result": "ได้ดัชนี **{risk:.1f}** จัดเป็น**{level}**",
            "limits_title": "สิ่งที่คะแนนนี้บอกไม่ได้",
            "limits":
                "- ดัชนีเป็นคะแนนถ่วงน้ำหนัก ไม่ใช่ความน่าจะเป็น คะแนน 60 ไม่ได้แปลว่ามีโอกาสบาดเจ็บ 60%\n"
                "- กล้องตัวเดียวประมาณความลึกได้ไม่แม่นเท่าภาพด้านหน้า มุมกล้องจึงมีผลต่อค่า θ และ γ\n"
                "- ระบบไม่ได้วัดแรงที่พื้น กำลังกล้ามเนื้อ หรือประวัติการบาดเจ็บ\n"
                "- ใช้เพื่อการศึกษาและคัดกรองเบื้องต้น หากมีอาการปวดหรือเข่าไม่มั่นคงควรพบแพทย์",
        }
    return {
        "title": "From three points on a leg to a risk score",
        "intro": "Walk through each step on the 3D model. Change the landing with the sliders beside it and watch the numbers in the formula follow.",
        "scene_note": "The motion in the model is simulated, not a participant's data. It uses exactly the same equations and constants as the analysis page.",
        "sections": [
            {"title": "The knee angle comes from a dot product", "maths": maths["theta"], "body":
             "The dot product of two vectors equals their lengths multiplied by the cosine of the angle between them. Divide the lengths out and only the cosine is left, which arccos turns back into an angle.\n\n"
             "Because the lengths cancel, the result does not depend on how tall the participant is or how far they stand from the camera."},
            {"title": "Valgus is a perpendicular distance, not an angle between bones", "maths": maths["gamma"], "body":
             "Seen from the front, the cross product gives the area of a parallelogram. Divide by the base and you get its height: how far the knee has left the hip-to-ankle line.\n\n"
             "Measuring the angle between thigh and shank directly mixes in knee bend. On real clips that method reached 165°, while the model expects no more than "
             f"{risk.VALGUS_REF:.0f}°.\n\nThis formula measures the size of the deviation, so it does not tell inward from outward."},
            {"title": "Velocity and acceleration need filtering first", "maths": maths["rates"], "body":
             "Video arrives frame by frame, so derivatives are estimated from the difference between neighbouring frames. Dividing by a very small Δt magnifies tracking error, and doing it twice magnifies it twice.\n\n"
             f"The system therefore averages the last {window} frames of angle and velocity before taking differences. While standing still, when α should be zero, this cuts the noise from about 1,100 to about 100°/s²."},
            {"title": "The risk index is a weighted sum", "maths": maths["index"], "body":
             "The four variables have different units, so each is divided by a reference value to bring it between 0 and 1 before weighting. The weights add up to exactly 1, which keeps the score between 0 and 100.\n\n"
             + _weights_table(lang) +
             f"\nBelow {low:.0f} is low risk, from {low:.0f} to below {high:.0f} is moderate, and {high:.0f} or more is high."},
            {"title": "A test is read at its critical frame", "maths": maths["critical"], "body":
             "A clip has hundreds of frames. The system picks the one where the knee is bent deepest, which the model treats as the moment of greatest load, and reports the riskier leg.\n\n"
             "The highest score in the clip can fall on a different frame. The leg comparison table on the analysis page shows it."},
        ],
        "example_title": "Work through one frame",
        "example_intro": "Take coordinates in metres: hip ({}, {}, {}), knee ({}, {}, {}), ankle ({}, {}, {}). The knee is bending at {omega}°/s with an acceleration of {alpha}°/s².",
        "example_columns": ["Variable", "Measured", "Reference", "Scaled", "Weight", "Points"],
        "example_result": "The index is **{risk:.1f}**, which is **{level}**.",
        "limits_title": "What this score cannot tell you",
        "limits":
            "- The index is a weighted score, not a probability. A score of 60 does not mean a 60% chance of injury.\n"
            "- A single camera estimates depth less accurately than the frontal view, so camera angle affects θ and γ.\n"
            "- The system does not measure ground force, muscle strength or injury history.\n"
            "- Use it for education and early screening. See a doctor about pain or an unstable knee.",
    }
