"""ตรวจตัวประมวลผลเฟรมโดยแทน MediaPipe ด้วยพิกัดที่กำหนดเอง"""

import cv2
import numpy as np
import pytest

from ui import config, pipeline


class _Detector:
    closed = 0

    def close(self):
        self.closed += 1


@pytest.fixture
def fake_pose(monkeypatch):
    seen = {"stamps": [], "detector": _Detector()}
    leg = tuple(np.array(p) for p in ((0, -0.4, 0), (0.05, 0, 0.2), (0, 0.4, 0)))
    monkeypatch.setattr(pipeline.pose, "create_pose", lambda **_: seen["detector"])
    monkeypatch.setattr(pipeline.pose, "detect", lambda _d, _f, stamp: seen["stamps"].append(stamp))
    monkeypatch.setattr(pipeline.pose, "world_leg", lambda *_: leg)
    monkeypatch.setattr(pipeline.pose, "pixel_leg", lambda *_: None)
    return seen


def _pipeline(tmp_path, fps=15.0):
    session = pipeline.Session(fps=fps)
    return pipeline.FramePipeline(session, str(tmp_path / "out.mp4"), fps)


def _blank():
    return np.zeros((240, 320, 3), np.uint8)


def test_timestamps_always_increase(fake_pose, tmp_path):
    """MediaPipe โยน error ถ้าสองเฟรมได้มิลลิวินาทีเดียวกัน ซึ่งเกิดได้เมื่อกล้องส่งเฟรมมาติดกัน"""
    line = _pipeline(tmp_path)
    for stamp in (0.0, 0.2, 0.4, 5.0, 5.1):
        line.process(_blank(), stamp, 0.001)
    line.finish()
    assert all(b > a for a, b in zip(fake_pose["stamps"], fake_pose["stamps"][1:]))


def test_live_video_lasts_as_long_as_the_recording(fake_pose, tmp_path):
    """กล้องที่ช้ากว่าอัตราเฟรมที่ขอเคยได้วิดีโอเร็วกว่าความจริง"""
    line = _pipeline(tmp_path)
    for index in range(21):  # 4 วินาทีที่ 5 fps
        line.process(_blank(), index * 200.0, 0.2, realtime=True)
    line.finish()
    capture = cv2.VideoCapture(line.video_path)
    seconds = capture.get(cv2.CAP_PROP_FRAME_COUNT) / capture.get(cv2.CAP_PROP_FPS)
    assert seconds == pytest.approx(4.0, abs=0.2)


def test_critical_picture_shows_its_own_level(fake_pose, tmp_path):
    line = _pipeline(tmp_path)
    record, _, _ = line.process(_blank(), 0.0)
    line.finish()
    corner = tuple(int(v) for v in line.critical_image[2, 2][::-1])
    assert corner == config.LEVEL_BGR[record.level]


def test_finish_is_repeatable_and_ignores_late_frames(fake_pose, tmp_path):
    line = _pipeline(tmp_path)
    line.process(_blank(), 0.0)
    line.finish()
    line.finish()
    assert fake_pose["detector"].closed == 1
    assert line.process(_blank(), 100.0) == (None, None, None)
