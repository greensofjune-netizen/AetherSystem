import asyncio
import json
from pathlib import Path

import pytest

from aether_engine.inscriptions import render_inscription
from quad_lang_engine import (
    JsonQuadEngine,
    QuadLexiconError,
    validate_lexicon,
)

ROOT = Path(__file__).resolve().parents[1]
LEXICON = ROOT / "quad_lang_lexicon.json"


def test_quad_engine_translates_mixed_languages_and_punctuation():
    result = JsonQuadEngine(LEXICON).translate_buffer(
        "life, equilíbrio? ra sky"
    )

    assert result.en == "life, equilíbrio? sun sky"
    assert result.la == "vita, equilíbrio? sol caelum"
    assert result.egy_translit == "ꜥnḫ, equilíbrio? rꜥ pt"
    assert result.egy_script == "𓋹, 𓀀? 𓇳 𓇯"
    assert result.akk_translit == "balāṭu, equilíbrio? šamšu šamû"
    assert result.akk_script == "𒋾, 𒀀? 𒀭𒌓 𒀭"
    assert result.unknown == ("equilíbrio",)


def test_quad_engine_hot_reloads_new_concept_without_recompile(tmp_path):
    path = tmp_path / "lexicon.json"
    payload = json.loads(LEXICON.read_text())
    path.write_text(json.dumps(payload, ensure_ascii=False))
    engine = JsonQuadEngine(path)
    assert "seed" in engine.translate_buffer("seed").unknown

    payload["lexicon"].append({
        "id": "concept_seed",
        "en": ["seed", "grain"],
        "la": {"word": "semen", "aliases": ["semen"]},
        "egy": {"translit": "pr.t", "aliases": ["pert"], "script": "𓇣"},
        "akk": {"translit": "zēru", "aliases": ["zeru"], "script": "𒍣"},
    })
    path.write_text(json.dumps(payload, ensure_ascii=False))

    result = engine.translate_buffer("seed")

    assert engine.reload() is False
    assert result.en == "seed"
    assert result.la == "semen"
    assert result.egy_translit == "pr.t"
    assert result.akk_translit == "zēru"
    assert result.unknown == ()


def test_quad_engine_keeps_last_valid_index_when_replacement_is_invalid(tmp_path):
    path = tmp_path / "lexicon.json"
    valid = LEXICON.read_text()
    path.write_text(valid)
    engine = JsonQuadEngine(path)
    expected = engine.translate_buffer("water")
    path.write_text('{"engine_multilingual_config": {}}')

    with pytest.raises(QuadLexiconError):
        engine.reload()

    assert engine.index
    assert expected.la == "aqua"


def test_quad_schema_rejects_duplicate_aliases_and_symlinks(tmp_path):
    payload = json.loads(LEXICON.read_text())
    payload["lexicon"][1]["egy"]["aliases"].append("peace")
    with pytest.raises(QuadLexiconError, match="multiple concepts"):
        validate_lexicon(payload)

    target = tmp_path / "lexicon.json"
    target.write_text(LEXICON.read_text())
    linked = tmp_path / "linked.json"
    linked.symlink_to(target)
    with pytest.raises(QuadLexiconError, match="non-symlink"):
        JsonQuadEngine(linked)


def test_dynamic_lexicon_integrates_with_inscription_preview_without_claiming_fluency():
    result = render_inscription("water, sky knowledge")

    assert result["status"] == "DYNAMIC_LEXICON_APPROXIMATION"
    assert result["modes"]["english"] == "water, sky knowledge"
    assert result["modes"]["latin"] == "aqua, caelum scientia"
    assert result["scripts"]["egyptian"] == "𓈗, 𓇯 𓂋𓐍"
    assert result["scripts"]["akkadian"] == "𒀀, 𒀭 𒉆𒆠"
    assert "not a fluent translation" in result["notice"]
    assert result["command_safe"] is False


def test_async_quad_translation_matches_sync_output():
    engine = JsonQuadEngine(LEXICON)
    sync = engine.translate_buffer("light heart truth")
    async_result = asyncio.run(engine.translate_live_buffer("light heart truth"))

    assert async_result == sync
    assert engine.debounce_sec == 0.15


def test_quad_rust_loader_and_json_are_packaged_and_non_networked():
    rust = (
        ROOT / "robotics" / "engine_kinematics_bridge" / "src" / "quad_lang.rs"
    ).read_text()
    pyproject = (ROOT / "pyproject.toml").read_text()

    assert "pub fn reload" in rust
    assert "fs::read_to_string" in rust
    assert "fn tokenize" in rust
    assert "fn join_tokens" in rust
    assert "UNKNOWN" not in rust
    assert "serialport" not in rust
    assert '"quad_lang_lexicon.json"' in pyproject
    assert "quad_lang_engine" in pyproject
