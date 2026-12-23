"""โมเดลสามมิติต้องคำนวณตรงกับระบบจริง ไม่งั้นหน้าอธิบายจะสอนสูตรคนละชุดกับที่ใช้"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from acl.session import Session
from ui.page_principles import THEORY, scene_config, scene_html

PARAMS = [
    {"depth": 88, "inward": 45, "absorb": 0.24},
    {"depth": 60, "inward": 85, "absorb": 0.10},
    {"depth": 150, "inward": 0, "absorb": 0.50},
]


@pytest.mark.skipif(shutil.which("node") is None, reason="ต้องมี node จึงจะรัน model.js ได้")
@pytest.mark.parametrize("params", PARAMS)
def test_javascript_model_matches_python(params):
    config = scene_config("th")
    script = (
        Path(THEORY / "model.js").read_text(encoding="utf-8")
        + f"\nconsole.log(JSON.stringify(ACLModel.simulate({json.dumps(params)}, {json.dumps(config)})))"
    )
    output = subprocess.run(["node", "-"], input=script, check=True, capture_output=True, text=True)
    simulation = json.loads(output.stdout)

    session = Session(fps=1 / simulation["dt"], smoothing_window=config["window"])
    for index, frame in enumerate(simulation["frames"]):
        points = (frame["main"]["hip"], frame["main"]["knee"], frame["main"]["ankle"])
        record = session.update(index, points, None)
        assert record.left_theta == pytest.approx(frame["theta"], abs=1e-6)
        assert record.left_valgus == pytest.approx(frame["gamma"], abs=1e-6)
        assert record.left_omega == pytest.approx(frame["omega"], abs=1e-4)
        assert record.left_alpha == pytest.approx(frame["alpha"], abs=1e-2)
        assert record.left_risk == pytest.approx(frame["risk"], abs=1e-4)
    assert session.critical_frame.frame_index == simulation["critical"]


@pytest.mark.parametrize("lang", ["th", "en"])
def test_scene_is_self_contained(lang):
    page = scene_html(lang)
    for placeholder in ("__CSS__", "__MODEL__", "__SCENE__", "__CONFIG__", "__ANUPHAN__"):
        assert placeholder not in page
    assert "<script src" not in page and "<link" not in page
