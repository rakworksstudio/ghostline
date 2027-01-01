"""Regression guards for text rendered by the GHOSTLINE web UI.

The pipeline emits ``confidence.patch.patches`` as rows of
``{patch, n, hits, share}``.  The first web build typed it as ``string[]`` and
rendered ``patch.patches.join(', ')``, so the PATCH DRIFT cell of every
confidence panel printed ``[object Object], ...`` (it also made it into the
public demo video).  These tests pin the contract between the shipped packs
and the React renderer so the same mismatch cannot come back silently.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "web"
PACKS = WEB / "public" / "packs"


def _cards():
    return sorted((PACKS / "scout_cards").glob("*/*.json"))


def test_shipped_cards_emit_patch_rows_as_objects():
    files = _cards()
    assert len(files) >= 200
    rows = 0
    for f in files:
        card = json.loads(f.read_text(encoding="utf-8"))
        for setup in card["top_setups"]:
            patch = setup["confidence"]["patch"]
            assert isinstance(patch["patches"], list), f
            for row in patch["patches"]:
                assert isinstance(row, dict), f
                assert {"patch", "n", "hits", "share"} <= set(row), f
                assert isinstance(row["patch"], str) and row["patch"], f
                assert row["n"] >= row["hits"] >= 0, f
                assert 0.0 <= row["share"] <= 1.0, f
            rows += len(patch["patches"])
    assert rows > 500


def test_patch_drift_cell_never_joins_row_objects():
    src = (WEB / "src" / "components" / "Bits.tsx").read_text(encoding="utf-8")
    # the bug: joining the row objects straight into a string
    assert not re.search(r"patch\.patches\.join\(", src)
    assert "patchList(patch.patches)" in src
    fmt = (WEB / "src" / "lib" / "format.ts").read_text(encoding="utf-8")
    m = re.search(
        r"export function patchList\(patches: PatchRow\[\] \| null \| undefined\): string \{([^}]*)\}",
        fmt,
    )
    assert m, "patchList helper missing from format.ts"
    assert ".map((p) => p.patch).join(', ')" in m.group(1)


def test_patch_info_type_matches_pipeline_rows():
    types = (WEB / "src" / "lib" / "types.ts").read_text(encoding="utf-8")
    assert re.search(r"export interface PatchRow \{[^}]*patch: string;", types)
    m = re.search(r"export interface PatchInfo \{.*?\n\}", types, re.S)
    assert m
    body = m.group(0)
    assert re.search(r"patches:\s*PatchRow\[\]", body)
    # a card whose patches never reach the drift threshold has null latest values
    assert "latest_patch: string | null" in body
    assert "latest_share: number | null" in body
