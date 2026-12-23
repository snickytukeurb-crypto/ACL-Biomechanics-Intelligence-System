"""สไตล์ที่ .streamlit/config.toml ตั้งให้ไม่ได้ ใช้ร่วมกันทุกหน้า"""

from .config import COLORS

CSS = f"""
<style>
.stMainBlockContainer {{ max-width: 1240px; padding-top: 5rem; padding-bottom: 4rem; }}
h1 {{ letter-spacing: -0.01em; line-height: 1.18 !important; text-wrap: balance; }}
[data-testid="stMarkdownContainer"] p {{ max-width: 72ch; }}
button[kind="primary"], button[kind="primaryFormSubmit"] {{
    color: {COLORS["film"]} !important; font-weight: 600;
}}
button[kind="primary"] p, button[kind="primaryFormSubmit"] p {{ font-weight: 600; }}

/* ตัวเลือกภาษาอยู่ในแถบบนสุด เห็นได้ทุกหน้าโดยไม่กินที่ของเนื้อหา */
.st-key-lang_bar {{ position: fixed; top: 0.85rem; right: 11rem; z-index: 1000000; width: auto; }}
/* ปุ่ม Stop ของ Streamlit เองซ้ำกับปุ่มหยุดในหน้า และหยุดแล้วไม่พาไปหน้าผลลัพธ์ */
[data-testid="stStatusWidget"] {{ display: none; }}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{ color: {COLORS["muted"]}; opacity: 1; }}
@media (max-width: 760px) {{
    .st-key-lang_bar {{ right: 7.5rem; }}
    .st-key-lang_bar button {{ padding: 0 0.5rem; }}
}}

/* การ์ดผล */
.verdict {{ background: {COLORS["panel"]}; border-radius: 10px; padding: 1.5rem 1.75rem; }}
.verdict-top {{ display: flex; align-items: baseline; gap: 1rem; flex-wrap: wrap; }}
.verdict-score {{ font: 600 4.75rem/1 "Chakra Petch", sans-serif; font-variant-numeric: tabular-nums; }}
.verdict-level {{ font: 600 1.6rem/1.2 "Chakra Petch", Anuphan, sans-serif; }}
.verdict p {{ color: {COLORS["muted"]}; margin: 1rem 0 0; max-width: 62ch; }}
.scale {{ position: relative; margin: 1.5rem 0 0; }}
.scale-track {{ display: flex; gap: 2px; height: 10px; }}
.scale-track i {{ display: block; height: 100%; }}
.scale-track i:first-child {{ border-radius: 5px 0 0 5px; }}
.scale-track i:last-child {{ border-radius: 0 5px 5px 0; }}
.scale-pin {{ position: absolute; top: -5px; width: 4px; height: 20px; margin-left: -2px;
    background: #fff; border-radius: 2px; box-shadow: 0 0 0 2px {COLORS["panel"]}; }}
.scale-ticks {{ position: relative; height: 1.4rem; margin-top: 6px; font-size: 0.85rem;
    color: {COLORS["muted"]}; font-variant-numeric: tabular-nums; }}
.scale-ticks span {{ position: absolute; transform: translateX(-50%); }}
.scale-ticks span:first-child {{ transform: none; }}
.scale-ticks span:last-child {{ transform: translateX(-100%); }}

/* ที่มาของคะแนน: ความยาวรางคือคะแนนเต็มของตัวแปรนั้น จึงเทียบน้ำหนักกันได้ด้วยตา */
.parts {{ display: grid; grid-template-columns: max-content 1fr max-content; gap: 0.7rem 1rem;
    align-items: center; margin-top: 0.6rem; }}
.parts .name b {{ font-weight: 600; }}
.parts .name span {{ color: {COLORS["muted"]}; margin-left: 0.5rem; font-variant-numeric: tabular-nums; }}
.parts .rail {{ height: 10px; background: {COLORS["line"]}; border-radius: 0 4px 4px 0; }}
.parts .rail i {{ display: block; height: 100%; background: {COLORS["text"]}; border-radius: 0 4px 4px 0; }}
.parts .points {{ font-variant-numeric: tabular-nums; text-align: right; }}
@media (max-width: 640px) {{
    .parts {{ grid-template-columns: 1fr max-content; }}
    .parts .rail-cell {{ grid-column: 1 / -1; grid-row: auto; order: 3; }}
    .verdict {{ padding: 1.1rem; }}
}}

/* แผงตัวเลขระหว่างวิเคราะห์ */
.live {{ background: {COLORS["panel"]}; border-radius: 10px; border-top: 8px solid var(--level);
    padding: 1.1rem 1.4rem 1.2rem; }}
.live-level {{ display: flex; justify-content: space-between; align-items: baseline; gap: 1rem;
    font: 600 2.3rem/1.2 "Chakra Petch", Anuphan, sans-serif; color: var(--level); }}
.live small {{ color: {COLORS["muted"]}; font-size: 0.9rem; }}
.live table {{ width: 100%; border-collapse: collapse; margin-top: 0.9rem; }}
.live th, .live td {{ border: 0; border-top: 1px solid {COLORS["line"]}; padding: 0.55rem 0; text-align: right;
    font-variant-numeric: tabular-nums; }}
.live thead th {{ border-top: 0; font-weight: 600; }}
.live th:first-child {{ text-align: left; font-weight: 400; }}
.live tbody td {{ font-size: 1.25rem; font-weight: 600; width: 26%; }}
.leg-dot {{ display: inline-block; width: 0.7em; height: 0.7em; border-radius: 50%; margin-right: 0.4em; }}
</style>
"""
