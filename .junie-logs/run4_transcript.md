# Session transcript

### Read skill grid-valorant

```text
grid-valorant
```

### Read pipeline/playbook.py

### Read pipeline/confidence.py

### Read pipeline/tests/test_timeline.py

### Read AGENTS.md

### Searched ^def (round_key|round_order|nearest_site|load_index|load_casts)

```text
pipeline/dataset.py [16—20]
pipeline/dataset.py [40—44]
pipeline/dataset.py [56—60]
pipeline/dataset.py [120—124]
pipeline/dataset.py [153—157]
```

### Edited pipeline/tests/test_playbook.py +155

#### pipeline/tests/test_playbook.py

```diff
--- a/pipeline/tests/test_playbook.py
+++ b/pipeline/tests/test_playbook.py
@@ -1,0 +1,155 @@
+"""Tests for defensive setup signatures and playbooks."""
+import pathlib
+import sys
+
+import pytest
+
+ROOT = pathlib.Path(__file__).resolve().parents[2]
+if str(ROOT) not in sys.path:
+    sys.path.insert(0, str(ROOT))
+
+from pipeline import common, dataset, playbook  # noqa: E402
+
+
+@pytest.fixture
+def calibration():
+    return {"maps": {"test": {
+        "uv": {"x_multiplier": 0.0001, "y_multiplier": -0.0002,
+               "x_scalar_to_add": 0.4, "y_scalar_to_add": 0.6},
+        "anchors": {"sites": {"A": {"uv": [0.4, 0.6]},
+                              "B": {"uv": [0.9, 0.1]}}},
+    }}}
+
+
+def item(ability="trapwire", role="sentinel", u=0.4, v=0.6):
+    return {"ability": ability, "kind": "placed", "role": role, "u": u, "v": v}
+
+
+def cast(team_id="a", character="Cypher", ability="trapwire", x=100, y=200,
+         t=1, precision="low-1hz", player_id="p"):
+    return {"team_id": team_id, "character": character, "ability": ability,
+            "kind": "placed", "x": x, "y": y, "t": t,
+            "precision": precision, "player_id": player_id}
+
+
+@pytest.mark.parametrize("character,role", [
+    ("cypher", "sentinel"), ("omen", "controller"), ("sova", "initiator"),
+    ("jett", "duelist"), ("unknown", "unknown"), (None, "unknown"),
+])
+def test_character_role(character, role):
+    assert playbook.character_role(character) == role
+
+
+def test_uv_tolerance(calibration):
+    assert playbook.uv_tolerance(calibration["maps"]["test"]) == pytest.approx((0.025, 0.05))
+    assert playbook.uv_tolerance({}) == (0.02, 0.02)
+    assert playbook.uv_tolerance({"uv": {}}) == (0.02, 0.02)
+    assert playbook.uv_tolerance({"uv": {"x_multiplier": 0.1}}) == (0.02, 0.02)
+
+
+def test_items_from_casts(calibration):
+    casts = [cast(t=5), cast(team_id="b", t=0),
+             cast(character="Omen", ability="dark-cover", x=300, y=400, t=1)]
+    result = playbook.items_from_casts(casts, "a", calibration["maps"]["test"])
+    assert [i["t"] for i in result] == [1, 5]
+    assert [(i["character"], i["role"]) for i in result] == [
+        ("omen", "controller"), ("cypher", "sentinel")]
+    assert (result[0]["u"], result[0]["v"]) == pytest.approx((0.44, 0.54))
+    assert (result[1]["u"], result[1]["v"]) == pytest.approx((0.42, 0.58))
+    assert playbook.items_from_casts(casts, "a", {}) == []
+
+
+def test_similarity():
+    a = [item(), item("spycam", u=0.5)]
+    identical = playbook.similarity(a, a, 0.02, 0.02)
+    assert identical["similarity"] == 1.0
+    assert identical["matched"] == len(a)
+    moved = playbook.similarity(a, [item(u=0.45), a[1]], 0.02, 0.02)
+    assert moved["matched"] == 1
+    assert moved["similarity"] < identical["similarity"]
+    different = playbook.similarity([item()], [item("dark-cover", "controller")], 0.02, 0.02)
+    assert different["similarity"] == 0.0
+    roles = playbook.similarity([item()], [item(role="controller")], 0.02, 0.02)
+    assert roles["utility_jaccard"] == 1.0
+    assert roles["role_jaccard"] == 0.0
+    assert roles["similarity"] == 0.85
+    assert playbook.similarity([], [], 0.02, 0.02)["similarity"] == 0.0
+
+
+def test_cluster_signatures():
+    signatures = [[item()], [item()], [item()], [item("dark-cover", "controller")]]
+    result = playbook.cluster_signatures(signatures, 0.02, 0.02)
+    assert result == [[0, 1, 2], [3]]
+    assert playbook.cluster_signatures(signatures, 0.02, 0.02) == result
+
+    # One matching piece within tolerance is insufficient when the rest differ.
+    a = [item(), item("spycam"), item("cyber-cage")]
+    b = [item(u=0.41), item("dark-cover", "controller"), item("haunt", "initiator")]
+    score = playbook.similarity(a, b, 0.02, 0.02)
+    assert score["matched"] == 1
+    assert score["similarity"] < playbook.SIM_THRESHOLD
+    assert playbook.cluster_signatures([a, b], 0.02, 0.02) == [[0], [1]]
+
+
+@pytest.fixture
+def group(calibration):
+    rounds = [{"series_id": str(i), "game_id": f"g{i}", "game_number": 1,
+               "round": 1, "started_ts": i, "started_at": f"2025-01-0{i}T00:00:00Z",
+               "teams": {"a": {"name": "Alpha", "side": "defender"}}}
+              for i in range(1, 5)]
+    casts = {
+        dataset.round_key(rounds[0]): [cast()],
+        dataset.round_key(rounds[1]): [cast(x=110, y=210, precision="high-5hz")],
+        dataset.round_key(rounds[2]): [cast(character="Omen", ability="dark-cover")],
+    }
+    meta = {r["game_id"]: {"event": "Test event", "patch": "10.00"} for r in rounds}
+    return playbook.build_group("a", "Alpha", "test", rounds, casts, calibration, meta)
+
+
+def test_build_group(group):
+    assert group["defense_rounds"] == 4
+    assert group["rounds_with_setup"] == 3
+    assert group["no_setup_rounds"] == 1
+    assert group["precision_mix"] == {"low-1hz": 2, "high-5hz": 1}
+    assert group["named_rounds"] == 2
+    assert group["unclustered"]["n"] == 1
+    assert [c["name"] for c in group["clusters"]] == ["Setup A"]
+    cluster = group["clusters"][0]
+    assert cluster["n"] == 2
+    assert cluster["frequency"] == round(2 / 3, 4)
+    assert cluster["series_spread"] == 2
+    assert {s["series_id"] for s in cluster["series"]} == {"1", "2"}
+    assert cluster["items"]
+    assert cluster["confidence"]["verdict"]
+    assert len(cluster["confidence"]["wilson95"]) == 2
+
+
+def test_get_group(group):
+    book = {"teams": {"a": {"name": "Alpha", "maps": {"test": group}}}}
+    assert playbook.get_group(book, "a", "test") is group
+    assert playbook.get_group(book, "Alpha", "test") is group
+    assert playbook.get_group(book, "a", "missing") is None
+    assert playbook.get_group(book, "missing", "test") is None
+
+
+@pytest.mark.skipif(
+    not (common.derive_dir() / "rounds.jsonl.gz").exists()
+    or not (common.derive_dir() / "calibration.json").exists(),
+    reason="derived rounds or calibration unavailable",
+)
+@pytest.mark.parametrize("team_id,team_name", [("79", "Cloud9"), ("3429", "Cloud9 GC")])
+def test_derived_playbook(team_id, team_name):
+    result = playbook.build_playbook(team_ids=[team_id], maps=["lotus"])
+    assert result["teams"][team_id]["name"] == team_name
+    group = playbook.get_group(result, team_id, "lotus")
+    assert group is not None
+    assert group["defense_rounds"] > 0
+    clusters = group["clusters"]
+    assert clusters
+    assert [c["name"] for c in clusters] == [
+        f"Setup {chr(ord('A') + i)}" if i < 26 else f"Setup #{i + 1}"
+        for i in range(len(clusters))]
+    assert all(c["n"] >= 2 for c in clusters)
+    assert sum(c["n"] for c in clusters) == group["named_rounds"]
+    assert group["named_share_of_setup_rounds"] <= 1.0
+    assert playbook.build_playbook(team_ids=[team_id], maps=["lotus"])["teams"] == result["teams"]
```

### Ran bash scripts/check_no_data_leak.sh && git status --short

```text
 M pipeline/casts.py
?? .junie-logs/run3_confidence_tests.json
?? .junie-logs/run3_junie_diff.patch
?? .junie-logs/run3_prompt_usage.log
?? .junie-logs/run3_stdout.log
?? .junie-logs/run3_transcript.md
?? .junie-logs/run4_stdout.log
?? .junie-logs/task_confidence_tests_prompt.md
?? .junie-logs/task_playbook_tests_prompt.md
?? pipeline/build_attack_casts.py
?? pipeline/build_pack.py
?? pipeline/confidence.py
?? pipeline/counter.py
?? pipeline/dataset.py
?? pipeline/emit.py
?? pipeline/playbook.py
?? pipeline/tests/test_confidence.py
?? pipeline/tests/test_playbook.py
?? web/public/
```

```text
The data-leak check completed successfully. Git status showed a modified pipeline file and several untracked log and test-related files.
```

### Ran STL_DATA_DIR=../stl-hackathon-2026-grid-starter PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider pipeline/tests

```text
......................................................                   [100%]
54 passed in 6.92s
```

```text
The pipeline test suite passed, with all 54 tests successful.
```
