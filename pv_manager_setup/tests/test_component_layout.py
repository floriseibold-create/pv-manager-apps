import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from component_layout import component_source


def write_component(path, domain="huawei_solar", root_layout=False):
    path.mkdir(parents=True, exist_ok=True)
    (path / "manifest.json").write_text(json.dumps({"domain": domain}))
    if root_layout:
        (path / "hacs.json").write_text('{"content_in_root": true}')
    return path


def test_huawei_root_layout(tmp_path):
    component = write_component(tmp_path / "huawei_solar-main", root_layout=True)
    assert component_source(tmp_path, "huawei_solar") == component


def test_standard_layout(tmp_path):
    component = write_component(tmp_path / "repo-main/custom_components/huawei_solar")
    assert component_source(tmp_path, "huawei_solar") == component


@pytest.mark.parametrize("root_layout", [True, False])
def test_wrong_domain(tmp_path, root_layout):
    path = tmp_path / "repo-main"
    if not root_layout:
        path /= "custom_components/huawei_solar"
    write_component(path, domain="other", root_layout=root_layout)
    with pytest.raises(RuntimeError, match="domain does not match"):
        component_source(tmp_path, "huawei_solar")


def test_root_requires_hacs_flag(tmp_path):
    write_component(tmp_path / "repo-main")
    with pytest.raises(RuntimeError, match="found 0"):
        component_source(tmp_path, "huawei_solar")


def test_ambiguous_root(tmp_path):
    for name in ("a", "b"):
        write_component(tmp_path / name, root_layout=True)
    with pytest.raises(RuntimeError, match="found 2"):
        component_source(tmp_path, "huawei_solar")


def test_invalid_domain(tmp_path):
    with pytest.raises(RuntimeError, match="Invalid integration domain"):
        component_source(tmp_path, "../other")
