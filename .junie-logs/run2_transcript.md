# Session transcript

### Read skill grid-valorant

```text
grid-valorant
```

### Read AGENTS.md

### Read pipeline/common.py

### Read pipeline/tests/test_pipeline.py

### Read pipeline/mapcal.py

### Edited pipeline/tests/test_mapcal.py +107

#### pipeline/tests/test_mapcal.py

```diff
--- a/pipeline/tests/test_mapcal.py
+++ b/pipeline/tests/test_mapcal.py
@@ -1,0 +1,107 @@
+"""Tests for map calibration using synthetic anchors and optional aggregates."""
+from __future__ import annotations
+
+import json
+import pathlib
+import sys
+
+import numpy as np
+import pytest
+
+ROOT = pathlib.Path(__file__).resolve().parents[2]
+if str(ROOT) not in sys.path:
+    sys.path.insert(0, str(ROOT))
+
+from pipeline import common, mapcal  # noqa: E402
+
+
+@pytest.fixture
+def meta():
+    return {
+        "display_name": "Mini", "uuid": "mini", "icon_url": "https://example.com/mini.png",
+        "x_multiplier": 0.001, "y_multiplier": -0.001,
+        "x_scalar_to_add": 0.5, "y_scalar_to_add": 0.5,
+        "callouts": [
+            {"super": "Defender Side", "region": "Spawn", "x": -300, "y": -200},
+            {"super": "Attacker Side", "region": "Spawn", "x": 300, "y": 200},
+            {"super": "A", "region": "Site", "x": -200, "y": 300},
+            {"super": "B", "region": "Site", "x": 200, "y": -300},
+        ],
+    }
+
+
+def test_uv_axis_order(meta):
+    assert mapcal.uv_swapped(meta, 100, 200) == pytest.approx((0.7, 0.4))
+    assert mapcal.uv_unswapped(meta, 100, 200) == pytest.approx((0.6, 0.3))
+
+
+def test_kmeans_separates_clusters():
+    points = np.array([[0, 0], [2, 0], [100, 100], [102, 100]])
+    centers = mapcal._kmeans(points, 2)
+    assert centers is not None
+    np.testing.assert_allclose(centers[np.argsort(centers[:, 0])], [[1, 0], [101, 100]])
+    assert mapcal._kmeans(points, 5) is None
+    assert mapcal._kmeans(points, 0) is None
+
+
+@pytest.fixture
+def mini_rounds():
+    return [
+        {
+            "players": {
+                "defender": {"side": "defender", "x": -300 + delta, "y": -200},
+                "attacker": {"side": "attacker", "x": 300, "y": 200 + delta},
+            },
+            "plant": {"x": x + delta, "y": y},
+        }
+        for x, y, delta in [(-200, 300, -10), (-200, 300, 10),
+                            (200, -300, -10), (200, -300, 10)]
+    ]
+
+
+def test_calibrate_synthetic_map(meta, mini_rounds):
+    result = mapcal.calibrate_map("mini", mini_rounds, [{"x": 10, "y": -10}], meta)
+    assert result["method"] == "api-swapped"
+    assert result["status"] == "ok"
+    assert result["candidates"]["api-swapped"]["in_bounds_fraction"] == 1.0
+    assert result["candidates"]["api-xy"]["accepted"] is False
+    assert set(result["anchors"]["spawns"]) == {"defender", "attacker"}
+    assert set(result["anchors"]["sites"]) == {"A", "B"}
+    for anchors in result["anchors"].values():
+        assert all(anchor["residual_cm"] < 500 for anchor in anchors.values())
+    assert result["in_bounds"]["plants"] == 1.0
+    assert result["in_bounds"]["setup_casts"] == 1.0
+
+
+def test_calibrate_without_metadata_falls_back(mini_rounds):
+    result = mapcal.calibrate_map("mini", mini_rounds, [], None)
+    assert result["method"] == "schematic-bounds"
+    assert result["status"] == "fallback"
+
+
+def test_affine_fit_requires_three_anchors(meta):
+    anchors = {"spawns": {
+        "defender": {"grid": [0, 0], "uv": [0.5, 0.5]},
+        "attacker": {"grid": [100, 0], "uv": [0.5, 0.4]},
+    }, "sites": {}}
+    assert mapcal._affine_fit(anchors, meta)["available"] is False
+    anchors["sites"]["A"] = {"grid": [0, 100], "uv": [0.6, 0.5]}
+    result = mapcal._affine_fit(anchors, meta)
+    assert result["available"] is True
+    np.testing.assert_allclose(result["matrix"], [[0, 0.001], [-0.001, 0]])
+    assert result["offset"] == pytest.approx([0.5, 0.5])
+
+
+def test_integration_calibration_aggregates():
+    path = common.derive_dir() / "calibration.json"
+    if not path.exists():
+        pytest.skip("calibration aggregates not available")
+    maps = json.loads(path.read_text(encoding="utf-8"))["maps"]
+    assert maps
+    for name, calibration in maps.items():
+        assert calibration["method"] == "api-swapped", name
+        assert calibration["candidates"]["api-swapped"]["in_bounds_fraction"] >= 0.99, name
+    ascent = maps["ascent"]
+    assert mapcal.uv_swapped(ascent["uv"], 1234, -5678) == pytest.approx(
+        mapcal.to_uv(ascent, 1234, -5678)
+    )
```

### Ran bash scripts/check_no_data_leak.sh

```text
The data leak check completed successfully with no output.
```

### Ran git status --short

```text
 M pipeline/mapcal.py
?? .junie-logs/run2_mapcal_tests.json
?? .junie-logs/task_mapcal_tests_prompt.md
?? pipeline/tests/test_mapcal.py
```

```text
Git status shows one modified file and three untracked files; the test process is still running.
```

### Ran PYTHONDONTWRITEBYTECODE=1 PYTEST_ADDOPTS='-p no:cacheprovider' STL_DATA_DIR=../stl-hackathon-2026-grid-starter python3 -m pytest -q pipeline/tests

```text
............................                                             [100%]
28 passed in 5.54s
```

```text
All 28 pipeline tests passed.
```
