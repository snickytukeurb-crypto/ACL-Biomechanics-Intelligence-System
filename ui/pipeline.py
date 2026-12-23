"""ประมวลผลเฟรม ใช้ร่วมกันทั้งโหมดอัปโหลดคลิปและโหมดกล้องผ่านเบราว์เซอร์

ห้ามเรียก st.* ในไฟล์นี้ เพราะ LiveProcessor ทำงานบนเธรดของ streamlit-webrtc
"""

from __future__ import annotations

import math
import os
import tempfile
import threading
import time

import av
import cv2
from streamlit_webrtc import VideoProcessorBase

from acl import pose, video
from acl.session import LevelStabiliser, Session

from . import config


def new_video_path() -> str:
    handle = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4", prefix="acl_result_")
    handle.close()
    return handle.name


def usable_fps(value) -> float:
    """อัตราเฟรมที่เชื่อได้ ไฟล์บางตัวแจ้ง 0, NaN หรือค่าฐานเวลาอย่าง 90000 มาแทน"""
    if not value or math.isnan(value) or not 1.0 <= value <= config.FPS_MAX:
        return config.FPS_FALLBACK
    return float(value)


def resize_for_processing(frame):
    """ย่อเฟรมก่อนเข้า MediaPipe ถ้ากว้างเกิน PROCESS_MAX_WIDTH

    world landmark ที่ใช้คำนวณเป็นหน่วยเมตร ไม่ใช่พิกเซล และ MediaPipe ย่อภาพเองอยู่แล้ว
    การย่อก่อนจึงแทบไม่กระทบผล (ตัวเลขที่วัดได้อยู่ใน CLAUDE.md)
    """
    height, width = frame.shape[:2]
    limit = config.PROCESS_MAX_WIDTH
    if limit <= 0 or width <= limit:
        return frame
    size = (limit, max(1, int(round(height * limit / width))))
    return cv2.resize(frame, size, interpolation=cv2.INTER_AREA)


def _overlay_scale(frame) -> float:
    """ขนาดตัวอักษรบนภาพ อิงความกว้างเท่านั้น เพราะข้อความต้องไม่ล้นขอบขวา"""
    return frame.shape[1] / 960.0


def draw_risk_banner(frame, risk: float, level: str) -> None:
    """วาดแถบสีสัญญาณไฟจราจรบอกระดับความเสี่ยงลงบนเฟรม

    แถบนี้ติดไปกับภาพ ผู้ทดสอบที่ยืนห่างจากจอ 2-3 เมตรจึงอ่านผลได้เอง
    และติดไปกับวิดีโอที่บันทึกด้วย
    """
    scale = _overlay_scale(frame)
    cv2.rectangle(
        frame, (0, 0), (frame.shape[1], int(96 * scale)), config.LEVEL_BGR[level], -1
    )
    text = f"{level.upper()}   R {risk:.0f}"
    # วาดขอบดำก่อนแล้วทับด้วยตัวอักษรขาว ให้อ่านออกบนพื้นทั้งเขียว เหลือง และแดง
    for color, thickness in (((0, 0, 0), int(9 * scale)), ((255, 255, 255), int(4 * scale))):
        cv2.putText(
            frame, text, (int(24 * scale), int(66 * scale)), cv2.FONT_HERSHEY_SIMPLEX,
            1.8 * scale, color, max(2, thickness), cv2.LINE_AA,
        )


def draw_metric_strip(frame, record) -> None:
    """เขียนค่าทั้งสี่ตัวแปรของทั้งสองขาไว้ใต้แถบสัญญาณไฟ

    ไม่วางท้ายภาพ เพราะแถบควบคุมของเครื่องเล่นวิดีโอบังขอบล่าง และใช้ป้ายภาษาอังกฤษ
    เพราะ cv2.putText รองรับเฉพาะ ASCII อักษรกรีกและไทยจะกลายเป็นสี่เหลี่ยม
    """
    width = frame.shape[1]
    scale = _overlay_scale(frame)
    line_height = int(30 * scale)
    top = int(96 * scale)
    bottom = min(frame.shape[0], top + line_height * 2 + int(12 * scale))
    if bottom <= top:
        return

    # พื้นหลังทึบแสงบางส่วน ให้ตัวเลขอ่านออกไม่ว่าฉากหลังจะสว่างหรือมืด
    region = frame[top:bottom, 0:width]
    panel = region.copy()
    panel[:] = (20, 20, 20)
    cv2.addWeighted(panel, 0.55, region, 0.45, 0, region)

    def value(name, side):
        number = getattr(record, f"{side}_{name}")
        return "  --  " if number != number else f"{number:7.1f}"

    for index, (side, tag) in enumerate((("left", "L"), ("right", "R"))):
        text = (
            f"{tag}  KNEE {value('theta', side)}  VALGUS {value('valgus', side)}"
            f"  VEL {value('omega', side)}  ACC {value('alpha', side)}"
        )
        cv2.putText(
            frame, text, (int(16 * scale), top + line_height * (index + 1)),
            cv2.FONT_HERSHEY_SIMPLEX, 0.62 * scale, (255, 255, 255),
            max(1, int(2 * scale)), cv2.LINE_AA,
        )


class FramePipeline:
    """ตรวจท่าทาง อัปเดต Session วาดผลลงภาพ และเขียนวิดีโอผลลัพธ์ ทีละเฟรม"""

    def __init__(self, session: Session, video_path: str, video_fps: float):
        self.session = session
        self.video_path = video_path
        self.video_fps = video_fps
        self.critical_image = None
        self.frame_index = 0
        self.analysed = 0
        self._lowest_theta = float("inf")
        self._last_timestamp = -1
        self._writer = None
        self._written = 0
        self._closed = False
        # finish() อาจมาจากคนละเธรดกับ process() ในโหมดกล้อง ปิดตัวตรวจจับระหว่างที่มัน
        # ยังทำงานอยู่ทำให้โปรเซสล้มทั้งตัว
        self._lock = threading.Lock()
        self._stabiliser = LevelStabiliser(
            config.LEVEL_WINDOW_SECONDS, config.LEVEL_HOLD_SECONDS
        )
        self._detector = pose.create_pose(
            min_detection_confidence=config.MODEL_CONFIDENCE,
            min_tracking_confidence=config.MODEL_CONFIDENCE,
        )

    def process(self, frame, timestamp_ms: float, dt: float | None = None,
                realtime: bool = False):
        """คืน (record, R ที่แสดง, ระดับที่แสดง) เป็น None ทั้งหมดเมื่อไม่เห็นขาทั้งคู่

        วาดทับลงบน frame โดยตรง realtime=True ให้วิดีโอเดินตามเวลาจริง
        """
        with self._lock:
            if self._closed:
                return None, None, None
            # โหมด VIDEO ของ MediaPipe โยน error ถ้าเวลาไม่เพิ่มขึ้นอย่างน้อย 1 ms ต่อเฟรม
            self._last_timestamp = max(self._last_timestamp + 1, int(timestamp_ms))
            results = pose.detect(self._detector, frame, self._last_timestamp)
            legs = {
                side: pose.world_leg(results, side, config.MIN_VISIBILITY)
                for side in pose.SIDES
            }
            record = self.session.update(self.frame_index, legs["left"], legs["right"], dt)
            self.frame_index += 1

            height, width = frame.shape[:2]
            for side in pose.SIDES:
                pixels = pose.pixel_leg(results, side, width, height) if legs[side] else None
                if pixels is not None:
                    pose.draw_leg(frame, pixels, config.LEG_BGR[side])

            risk = level = None
            if record is not None:
                self.analysed += 1
                draw_metric_strip(frame, record)
                if record.min_theta < self._lowest_theta:
                    self._lowest_theta = record.min_theta
                    # รูปเฟรมวิกฤตต้องติดค่าจริงของเฟรมนั้น ไม่ใช่ค่ามัธยฐานที่ใช้กับป้ายวิดีโอ
                    # ไม่งั้นรูปอาจขึ้น MODERATE ข้างผลที่บอกว่า High
                    still = frame.copy()
                    draw_risk_banner(still, record.risk, record.level)
                    self.critical_image = cv2.cvtColor(still, cv2.COLOR_BGR2RGB)
                risk, level = self._stabiliser.update(record.risk, timestamp_ms / 1000.0)
                draw_risk_banner(frame, risk, level)

            self._write(frame, timestamp_ms if realtime else None)
            return record, risk, level

    def _write(self, frame, timestamp_ms: float | None) -> None:
        if self._writer is None:
            size = (frame.shape[1], frame.shape[0])
            self._writer = video.open_writer(
                self.video_path, self.video_fps, size, config.VIDEO_CRF
            )
        copies = 1
        if timestamp_ms is not None:
            # กล้องส่งเฟรมมาไม่สม่ำเสมอ แต่ไฟล์วิดีโอมีอัตราเฟรมคงที่ จึงซ้ำหรือข้ามเฟรม
            # ให้ความยาววิดีโอตรงกับเวลาจริง ไม่งั้นภาพจะเร็วหรือช้ากว่าแกนเวลาของกราฟ
            copies = int(timestamp_ms / 1000.0 * self.video_fps) + 1 - self._written
        for _ in range(copies):
            self._writer.write(frame)
            self._written += 1

    def finish(self) -> None:
        """ปิดไฟล์วิดีโอและตัวตรวจจับ เรียกซ้ำได้"""
        with self._lock:
            if self._closed:
                return
            self._closed = True
            try:
                if self._writer is not None:
                    self._writer.release()
            finally:
                self._detector.close()


class LiveProcessor(VideoProcessorBase):
    """รับเฟรมจากกล้องของผู้ใช้ผ่าน WebRTC

    streamlit-webrtc สร้างและเรียกอินสแตนซ์นี้บนเธรดของตัวเอง ค่าที่ต้องเห็นระหว่างเล่น
    จึงวาดลงบนภาพที่คืนกลับไป ส่วนผลสรุปฝั่งสคริปต์หลักอ่านจาก .pipeline หลังหยุดแล้ว
    """

    def __init__(self):
        session = Session(fps=config.LIVE_FPS, smoothing_window=config.SMOOTHING_WINDOW)
        self.pipeline = FramePipeline(session, new_video_path(), config.LIVE_FPS)
        self._started = None
        self._previous = None

    def recv(self, frame: av.VideoFrame) -> av.VideoFrame:
        image = resize_for_processing(frame.to_ndarray(format="bgr24"))
        # เวลาจริงจากนาฬิกาเสมอ ไม่ใช่ index/fps เพราะอัตราเฟรมของกล้องไม่คงที่
        now = time.perf_counter()
        if self._started is None:  # เริ่มนับที่เฟรมแรก ไม่ใช่ตอนโหลดโมเดลหรือรอสิทธิ์กล้อง
            self._started = now
            self._previous = now - 1.0 / config.LIVE_FPS
        dt = max(now - self._previous, 1e-3)
        self._previous = now
        self.pipeline.process(image, (now - self._started) * 1000.0, dt, realtime=True)
        return av.VideoFrame.from_ndarray(image, format="bgr24")

    def on_ended(self):
        self.pipeline.finish()


def remove_files(paths) -> None:
    """ลบไฟล์ชั่วคราวที่แอปสร้างไว้เอง ข้ามรายการที่ว่างหรือหายไปแล้ว"""
    for path in paths:
        if path and os.path.exists(path):
            os.unlink(path)
