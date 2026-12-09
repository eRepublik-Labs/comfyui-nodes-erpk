# ABOUTME: Runs web/gemini_image_edit_repair.js under node on a Gemini Image Edit workflow saved before
# ABOUTME: background and thinking existed, whose image grid DOM slot lands in background on load.

import json
import pathlib
import shutil
import subprocess

import pytest

from erpk.gemini.nodes import GeminiImageEdit

MODULE = pathlib.Path(__file__).parents[1] / "web" / "gemini_image_edit_repair.js"
APP_IMPORT = 'import { app } from "../../../scripts/app.js";'
WIDGET_TYPES = ("STRING", "INT", "FLOAT", "BOOLEAN", "COMBO")

# widgets_values of a Gemini Image Edit saved by v2026.11.11 (3cbc27d). The
# slot layout was printed from that commit's schema: required widgets, then
# optional, the seed's control_after_generate after the seed, and the image
# grid's DOM widget last, which stores "".
SAVED_BEFORE_BACKGROUND = [
    "add a hat",                  # prompt
    42,                           # seed
    "fixed",                      # control_after_generate
    "gemini-nano-banana-2.1",     # model
    0.8,                          # temperature
    "16:9",                       # aspect_ratio
    "2K",                         # image_size
    "IMAGE",                      # response_modalities
    False,                        # enable_google_search
    '["cat.png", "hat.png"]',     # grid_images
    "",                           # image grid DOM widget
]


def _widgets():
    """The node's widgets as the frontend builds them from the current schema."""
    inputs = [i for i in GeminiImageEdit.define_schema().inputs if i.io_type in WIDGET_TYPES]
    widgets = []
    for spec in [i for i in inputs if not i.optional] + [i for i in inputs if i.optional]:
        options = {"values": list(spec.options)} if spec.io_type == "COMBO" else {}
        widgets.append({"name": spec.id, "value": spec.default, "options": options})
        if spec.id == "seed":
            widgets.append({"name": "control_after_generate", "value": "randomize",
                            "options": {"values": ["fixed", "increment", "decrement", "randomize"]}})
    widgets.append({"name": "image_grid", "value": None, "options": {}})
    return widgets


def _load(tmp_path, saved):
    """Assign saved values by position as LiteGraph's configure does, run onConfigure's repair,
    and return {widget name: value}."""
    node_bin = shutil.which("node")
    if node_bin is None:
        pytest.skip("node is not installed")
    source = MODULE.read_text()
    assert APP_IMPORT in source, "the module's app import changed; update this harness"
    module = tmp_path / "gemini_image_edit_repair.mjs"
    module.write_text(source.replace(APP_IMPORT, "const app = { registerExtension() {} };"))
    script = (
        f"import {{ repairImageOptions }} from {json.dumps(module.as_uri())};\n"
        f"const node = {{ widgets: {json.dumps(_widgets())} }};\n"
        f"{json.dumps(saved)}.forEach((value, i) => {{ if (node.widgets[i]) node.widgets[i].value = value; }});\n"
        "repairImageOptions(node);\n"
        "console.log(JSON.stringify(Object.fromEntries(node.widgets.map((w) => [w.name, w.value]))));\n"
    )
    result = subprocess.run(
        [node_bin, "--input-type=module", "-e", script], capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_the_layout_is_the_saved_one_plus_background_and_thinking_before_the_grid_slot():
    names = [w["name"] for w in _widgets()]
    assert names == [
        "prompt", "seed", "control_after_generate", "model", "temperature", "aspect_ratio",
        "image_size", "response_modalities", "enable_google_search", "grid_images",
        "background", "thinking", "image_grid",
    ]


@pytest.mark.parametrize("grid_slot", ["", None])
def test_a_workflow_saved_before_background_loads_with_defaults_and_its_grid(tmp_path, grid_slot):
    values = _load(tmp_path, SAVED_BEFORE_BACKGROUND[:-1] + [grid_slot])
    assert values == {
        "prompt": "add a hat",
        "seed": 42,
        "control_after_generate": "fixed",
        "model": "gemini-nano-banana-2.1",
        "temperature": 0.8,
        "aspect_ratio": "16:9",
        "image_size": "2K",
        "response_modalities": "IMAGE",
        "enable_google_search": False,
        "grid_images": '["cat.png", "hat.png"]',
        "background": "default",
        "thinking": "default",
        "image_grid": None,
    }


def test_saved_background_and_thinking_choices_are_kept(tmp_path):
    saved = SAVED_BEFORE_BACKGROUND[:-1] + ["transparent", "minimal", ""]
    values = _load(tmp_path, saved)
    assert values["background"] == "transparent"
    assert values["thinking"] == "minimal"
    assert values["grid_images"] == '["cat.png", "hat.png"]'
