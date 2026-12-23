"""เขียนวิดีโอผลการวิเคราะห์ และย่อขนาดด้วย ffmpeg

ใช้ตัวเข้ารหัส H.264 (avc1) เพราะเป็นรูปแบบเดียวที่เบราว์เซอร์เล่นได้แน่นอน
ตัวเลือกอย่าง mp4v เปิดไฟล์ได้ก็จริงแต่เบราว์เซอร์ส่วนใหญ่เล่นไม่ออก
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import cv2
import numpy as np

FFMPEG_CANDIDATES = (
    "/opt/homebrew/bin/ffmpeg",
    "/usr/local/bin/ffmpeg",
    "ffmpeg",
)

# ป้ายที่ใช้บนหน้าเว็บ -> ความกว้างเป็นพิกเซล (None คือคงขนาดเดิมของคลิป)
SIZE_CHOICES: dict[str, int | None] = {
    "640px": 640,
    "960px": 960,
    "ต้นฉบับ": None,
}
DEFAULT_SIZE = "960px"

# ค่ามาตรฐานเมื่อผู้เรียกไม่ระบุ CRF เอง (เช่นชุดทดสอบ) ตัวเลขจริงที่ใช้งานจริงมาจาก
# VIDEO_CRF ใน app.py ซึ่งตั้งต่ำกว่านี้เพื่อบีบไฟล์ให้เล็กลง
DEFAULT_CRF = 23


class EncoderNotAvailable(RuntimeError):
    """เครื่องนี้ไม่มีตัวเข้ารหัสที่จำเป็น"""


def find_ffmpeg() -> str | None:
    """หา ffmpeg ในเครื่อง ถ้าไม่มีจึงใช้ไบนารีที่มากับแพ็กเกจ imageio-ffmpeg

    ลำดับนี้สำคัญ: เครื่องที่ลง ffmpeg เองไว้แล้วต้องได้ตัวนั้น เพราะมันมี ffprobe
    อยู่ข้าง ๆ ให้ชุดทดสอบเรียกใช้ ส่วนไบนารีของ imageio-ffmpeg มีแต่ ffmpeg อย่างเดียว
    """
    for candidate in FFMPEG_CANDIDATES:
        if Path(candidate).exists():
            return candidate
        found = shutil.which(candidate)
        if found:
            return found
    return bundled_ffmpeg()


def bundled_ffmpeg() -> str | None:
    """ไบนารี ffmpeg ที่มากับแพ็กเกจ imageio-ffmpeg คืน None เมื่อไม่มีให้ใช้"""
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:  # ไม่ได้ติดตั้งไว้ หรือแพลตฟอร์มนี้ไม่มีไบนารีให้
        return None


class FfmpegWriter:
    """เขียนวิดีโอ H.264 โดยส่งเฟรมดิบเข้า ffmpeg ทางไปป์

    เป็นทางหลักทุกแพลตฟอร์ม เพราะ cv2.VideoWriter คุมอัตราบีบอัด (CRF) ไม่ได้เลย
    ไฟล์ที่ได้จึงใหญ่เกินจำเป็นเสมอ ต่างจากการส่งพารามิเตอร์ตรงเข้า libx264 แบบนี้
    (เดิมใช้ทางนี้เฉพาะ Linux เพราะ OpenCV wheel ของ Linux ไม่มีตัวเข้ารหัส H.264 มาให้
    ติดเรื่องสิทธิบัตร แต่เหตุผลเรื่องขนาดไฟล์ใช้ได้กับทุกแพลตฟอร์มเหมือนกัน)

    รับ-ส่งหน้าตาเหมือน cv2.VideoWriter เท่าที่หน้าเว็บใช้จริง คือ write() กับ release()
    """

    def __init__(
        self, ffmpeg: str, path, fps: float, size: tuple[int, int], crf: int = DEFAULT_CRF
    ):
        width, height = size
        self._size = size
        self._process = subprocess.Popen(
            [
                ffmpeg, "-y", "-v", "error",
                "-f", "rawvideo", "-pix_fmt", "bgr24",
                "-s", f"{width}x{height}", "-r", f"{max(fps, 1.0):.6f}",
                "-i", "-",
                # yuv420p รับเฉพาะด้านที่เป็นเลขคู่ คลิปที่สูงหรือกว้างเป็นเลขคี่จะเข้ารหัสไม่ได้เลย
                # สักเฟรมเดียว จึงเติมขอบหนึ่งพิกเซลแทนการปล่อยให้ได้ไฟล์เปล่า
                "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(path),
            ],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )

    def write(self, frame) -> None:
        # ffmpeg ที่ตายกลางคันทำให้ไปป์ขาด ปล่อยผ่านไปเงียบ ๆ ดีกว่าล้มการวิเคราะห์ทั้งรอบ
        # ทิ้ง เพราะผลตัวเลขยังใช้ได้ ต่อให้ไฟล์วิดีโอไม่สมบูรณ์
        frame = fit_frame(frame, self._size)
        try:
            self._process.stdin.write(frame.tobytes())
        except (BrokenPipeError, ValueError):
            pass

    def release(self) -> None:
        if self._process.stdin and not self._process.stdin.closed:
            try:
                self._process.stdin.close()
            except BrokenPipeError:
                pass
        self._process.wait(timeout=120)


def fit_frame(frame, size: tuple[int, int]):
    """จัดเฟรมให้พอดีกับ size โดยคงสัดส่วนและเติมขอบดำ คืนเฟรมเดิมเมื่อขนาดตรงอยู่แล้ว

    WebRTC ปรับความละเอียดกลางสตรีมได้เองเมื่อเน็ตช้าหรือผู้ใช้หมุนมือถือ แต่ ffmpeg
    รับเฟรมดิบตามขนาดที่แจ้งไว้ตอนเปิด ถ้าส่งขนาดอื่นเข้าไป ภาพหลังจากนั้นเลื่อนเพี้ยนทั้งหมด
    """
    width, height = size
    if frame.shape[1] == width and frame.shape[0] == height:
        return frame
    scale = min(width / frame.shape[1], height / frame.shape[0])
    inner = (max(1, int(frame.shape[1] * scale)), max(1, int(frame.shape[0] * scale)))
    canvas = np.zeros((height, width, 3), dtype=np.uint8)
    left, top = (width - inner[0]) // 2, (height - inner[1]) // 2
    canvas[top:top + inner[1], left:left + inner[0]] = cv2.resize(
        frame, inner, interpolation=cv2.INTER_AREA
    )
    return canvas


def open_writer(path, fps: float, size: tuple[int, int], crf: int = DEFAULT_CRF):
    """เปิดไฟล์วิดีโอ H.264 สำหรับเขียนเฟรมที่วาดผลแล้ว

    size คือ (กว้าง, สูง) ตามที่ OpenCV ต้องการ ใช้ ffmpeg เป็นทางหลักเสมอเมื่อหาเจอ
    (เจอแน่นอน เพราะ imageio-ffmpeg แถมไบนารีมาให้) เหลือ cv2.VideoWriter (VideoToolbox
    บน macOS) ไว้เป็นทางสำรองสุดท้าย เผื่อเครื่องไหนหา ffmpeg ไม่เจอจริง ๆ
    """
    ffmpeg = find_ffmpeg()
    if ffmpeg is not None:
        return FfmpegWriter(ffmpeg, path, fps, size, crf)

    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"avc1"), fps, size)
    if not writer.isOpened():
        raise EncoderNotAvailable(
            "ไม่พบ ffmpeg และเปิดตัวเข้ารหัส H.264 (avc1) ของ OpenCV ไม่ได้ "
            "จึงบันทึกวิดีโอผลลัพธ์ไม่ได้"
        )
    return writer


def rescale(source, target, width: int, timeout: float = 300.0,
            crf: int = DEFAULT_CRF) -> None:
    """ย่อวิดีโอให้กว้างตามที่กำหนด โดยคงอัตราส่วนเดิม

    ใช้ -2 กับความสูงเพื่อให้ ffmpeg เลือกค่าที่หารด้วยสองลงตัว
    ซึ่ง H.264 แบบ yuv420p บังคับไว้ คลิปที่แคบกว่า width อยู่แล้วจะไม่ถูกขยาย
    เพราะการขยายทำให้ไฟล์ใหญ่ขึ้นโดยไม่ได้รายละเอียดเพิ่ม
    """
    ffmpeg = find_ffmpeg()
    if ffmpeg is None:
        raise EncoderNotAvailable(
            "ไม่พบ ffmpeg ในเครื่อง จึงย่อขนาดวิดีโอไม่ได้ เลือก 'ต้นฉบับ' แทนได้"
        )
    subprocess.run(
        [
            ffmpeg, "-y", "-v", "error", "-i", str(source),
            "-vf", f"scale='trunc(min({width},iw)/2)*2':-2",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
            "-crf", str(crf), "-movflags", "+faststart",
            str(target),
        ],
        check=True, capture_output=True, timeout=timeout,
    )
