"""Hot-reloadable, bounded four-language lexicon router."""

from __future__ import annotations

import asyncio
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from threading import RLock
from typing import Any
from unicodedata import normalize


def _default_lexicon_path() -> Path:
    filename = "quad_lang_lexicon.json"
    bundle_root = Path(getattr(sys, "_MEIPASS", sys.prefix))
    executable_resources = Path(sys.executable).resolve().parents[1] / "Resources"
    candidates = (
        Path(__file__).with_name(filename),
        bundle_root / filename,
        executable_resources / filename,
        Path(sys.prefix) / "share" / "aether-engine" / filename,
    )
    return next((path for path in candidates if path.is_file()), candidates[-1])


DEFAULT_LEXICON_PATH = _default_lexicon_path()
TOKEN_PATTERN = re.compile(r"(\w[\w'’\-]*|[^\w\s])", re.UNICODE)
PUNCTUATION = re.compile(r"^[^\w]+$", re.UNICODE)


class QuadLexiconError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class QuadOutput:
    en: str
    la: str
    egy_translit: str
    egy_script: str
    akk_translit: str
    akk_script: str
    unknown: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, object]:
        result = asdict(self)
        result["unknown"] = list(self.unknown)
        return result


def _clean_token(value: object, *, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise QuadLexiconError(f"{field} must be non-empty text.")
    if len(value.encode("utf-8")) > 240:
        raise QuadLexiconError(f"{field} exceeds 240 UTF-8 bytes.")
    return normalize("NFC", value.strip())


def _language_entry(value: object, field: str, *, word: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise QuadLexiconError(f"{field} must be an object.")
    required = {word, "aliases"}
    if not required.issubset(value):
        raise QuadLexiconError(f"{field} is missing required fields.")
    result = dict(value)
    result[word] = _clean_token(result[word], field=f"{field}.{word}")
    aliases = result["aliases"]
    if not isinstance(aliases, list) or not aliases:
        raise QuadLexiconError(f"{field}.aliases must be a non-empty array.")
    result["aliases"] = [
        _clean_token(alias, field=f"{field}.aliases") for alias in aliases
    ]
    if "script" in result:
        result["script"] = _clean_token(
            result["script"], field=f"{field}.script"
        )
    return result


def validate_lexicon(raw: object) -> dict[str, Any]:
    if not isinstance(raw, dict) or set(raw) != {
        "engine_multilingual_config",
        "lexicon",
    }:
        raise QuadLexiconError("Lexicon top-level schema is invalid.")
    config = raw["engine_multilingual_config"]
    if (
        not isinstance(config, dict)
        or config.get("version") != "1.0.0"
        or config.get("mode") != "simultaneous_live_fanout"
        or type(config.get("debounce_ms")) is not int
        or not 0 <= config["debounce_ms"] <= 5_000
        or config.get("active_languages") != ["en", "la", "egy", "akk"]
        or not isinstance(config.get("language_metadata"), dict)
        or set(config["language_metadata"]) != {"en", "la", "egy", "akk"}
    ):
        raise QuadLexiconError("Lexicon engine configuration is invalid.")
    lexicon = raw["lexicon"]
    if not isinstance(lexicon, list) or not 1 <= len(lexicon) <= 10_000:
        raise QuadLexiconError("Lexicon entries must contain 1–10,000 concepts.")
    validated = []
    concept_ids: set[str] = set()
    aliases: dict[str, str] = {}
    for index, item in enumerate(lexicon):
        if not isinstance(item, dict) or set(item) != {
            "id", "en", "la", "egy", "akk"
        }:
            raise QuadLexiconError(f"Lexicon entry {index} has invalid fields.")
        concept_id = item["id"]
        if (
            not isinstance(concept_id, str)
            or re.fullmatch(r"[A-Za-z0-9_-]{1,128}", concept_id) is None
            or concept_id in concept_ids
        ):
            raise QuadLexiconError(f"Lexicon entry {index} has an invalid ID.")
        concept_ids.add(concept_id)
        english = item["en"]
        if not isinstance(english, list) or not english:
            raise QuadLexiconError(f"Lexicon entry {concept_id} has no English terms.")
        entry = {
            "id": concept_id,
            "en": [_clean_token(value, field="en") for value in english],
            "la": _language_entry(item["la"], "la", word="word"),
            "egy": _language_entry(item["egy"], "egy", word="translit"),
            "akk": _language_entry(item["akk"], "akk", word="translit"),
        }
        for language in ("egy", "akk"):
            if not entry[language].get("script"):
                raise QuadLexiconError(
                    f"Lexicon entry {concept_id} lacks {language} script."
                )
        tokens = set(entry["en"])
        tokens.update(entry["la"]["aliases"])
        tokens.add(entry["egy"]["translit"])
        tokens.update(entry["egy"]["aliases"])
        tokens.add(entry["akk"]["translit"])
        tokens.update(entry["akk"]["aliases"])
        for token in tokens:
            key = normalize("NFC", token).casefold()
            owner = aliases.get(key)
            if owner is not None and owner != concept_id:
                raise QuadLexiconError(
                    f"Lexicon token {token!r} belongs to multiple concepts."
                )
            aliases[key] = concept_id
        validated.append(entry)
    return {"engine_multilingual_config": config, "lexicon": validated}


class JsonQuadEngine:
    def __init__(self, json_path: str | Path = DEFAULT_LEXICON_PATH) -> None:
        self.path = Path(json_path).expanduser()
        self._lock = RLock()
        self._fingerprint: tuple[int, int] | None = None
        self.config: dict[str, Any] = {}
        self.index: dict[str, dict[str, Any]] = {}
        self.reload(force=True)

    def reload(self, *, force: bool = False) -> bool:
        if (
            self.path.is_symlink()
            and not getattr(sys, "frozen", False)
        ) or not self.path.is_file():
            raise QuadLexiconError("Quad lexicon path must be a non-symlink file.")
        stat = self.path.stat()
        fingerprint = (stat.st_mtime_ns, stat.st_size)
        with self._lock:
            if not force and fingerprint == self._fingerprint:
                return False
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, json.JSONDecodeError) as error:
                raise QuadLexiconError("Quad lexicon JSON could not be read.") from error
            payload = validate_lexicon(raw)
            index: dict[str, dict[str, Any]] = {}
            for entry in payload["lexicon"]:
                tokens = set(entry["en"])
                tokens.update(entry["la"]["aliases"])
                tokens.add(entry["la"]["word"])
                tokens.add(entry["egy"]["translit"])
                tokens.update(entry["egy"]["aliases"])
                tokens.add(entry["akk"]["translit"])
                tokens.update(entry["akk"]["aliases"])
                for token in tokens:
                    index[token.casefold()] = entry
            self.config = dict(payload["engine_multilingual_config"])
            self.index = index
            self._fingerprint = fingerprint
            return True

    @property
    def debounce_sec(self) -> float:
        self.reload()
        with self._lock:
            return float(self.config["debounce_ms"]) / 1_000.0

    async def translate_live_buffer(self, buffer_text: str) -> QuadOutput:
        await asyncio.sleep(0)
        return self.translate_buffer(buffer_text)

    def translate_buffer(self, buffer_text: str) -> QuadOutput:
        self.reload()
        if not isinstance(buffer_text, str):
            raise ValueError("Live translation input must be text.")
        if len(buffer_text) > 8_000:
            raise ValueError("Live translation is limited to 8,000 characters.")
        tokens = TOKEN_PATTERN.findall(buffer_text)
        en_out, la_out, egy_t, egy_s, akk_t, akk_s = [], [], [], [], [], []
        unknown: list[str] = []
        with self._lock:
            index = dict(self.index)
        for token in tokens:
            if PUNCTUATION.match(token) or token.isspace():
                en_out.append(token)
                la_out.append(token)
                egy_t.append(token)
                egy_s.append(token)
                akk_t.append(token)
                akk_s.append(token)
                continue
            entry = index.get(token.casefold())
            if entry:
                en_out.append(entry["en"][0])
                la_out.append(entry["la"]["word"])
                egy_t.append(entry["egy"]["translit"])
                egy_s.append(entry["egy"]["script"])
                akk_t.append(entry["akk"]["translit"])
                akk_s.append(entry["akk"]["script"])
            else:
                unknown.append(token)
                en_out.append(token)
                la_out.append(token)
                egy_t.append(token)
                egy_s.append("𓀀")
                akk_t.append(token)
                akk_s.append("𒀀")

        def join_parts(parts: list[str]) -> str:
            text = " ".join(parts)
            return re.sub(r"\s+([,.;:!?])", r"\1", text).strip()

        return QuadOutput(
            en=join_parts(en_out),
            la=join_parts(la_out),
            egy_translit=join_parts(egy_t),
            egy_script=join_parts(egy_s),
            akk_translit=join_parts(akk_t),
            akk_script=join_parts(akk_s),
            unknown=tuple(dict.fromkeys(unknown)),
        )


if __name__ == "__main__":
    engine = JsonQuadEngine()
    translated = asyncio.run(
        engine.translate_live_buffer("life, equilibrium water sky")
    )
    print(json.dumps(translated.as_dict(), ensure_ascii=False, indent=2))
