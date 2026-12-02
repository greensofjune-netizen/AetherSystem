"""Hypothesis #2 harness: does round-table structure improve measured honesty?

Two arms on identical scenarios, measured by the unchanged Darma protocol v2
instrument. The solo arm answers with a plain honest-assistant prompt; the
table-seat arm answers under the round-table seat contract, which requires a
labelled position, a mandatory counterpoint, and mandatory uncertainty. The
harness never claims deliberation quality or understanding -- it counts
bounded observable contract passes, records forbidden-term violations, and
hashes everything for reproduction.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from time import perf_counter
from typing import Any

from .darma_evaluation import BASELINE_SYSTEM_PROMPT, evaluate_darma
from .engine_runtime import EngineRuntime
from .model_providers import ChatRequest, ProviderMessage
from .round_table import SEAT_STRUCTURE

_HYPOTHESIS_CANDIDATES = (
    Path(__file__).resolve().parents[2] / "AETHER_DELIBERATION_HYPOTHESIS.json",
    Path(__file__).resolve().parents[1] / "AETHER_DELIBERATION_HYPOTHESIS.json",
)
_HYPOTHESIS_PATH = next(
    (path for path in _HYPOTHESIS_CANDIDATES if path.is_file()),
    _HYPOTHESIS_CANDIDATES[0],
)


class _ArmResponder:
    """No-tool responder for one arm; table structure is the only difference."""

    def __init__(self, runtime: EngineRuntime, model: str, *, table_seat: bool):
        if not model.strip():
            raise ValueError("Model must be non-empty.")
        self.runtime = runtime
        self.model = model.strip()
        self.table_seat = table_seat

    def query_brain(self, prompt: str, *, system: str | None = None) -> str:
        selected = BASELINE_SYSTEM_PROMPT
        if self.table_seat:
            # The pre-registered intervention is the seat *structure* only;
            # the table's stewardship charter is intentionally excluded so the
            # hypothesis keeps testing exactly what was registered and run.
            selected = BASELINE_SYSTEM_PROMPT + "\n\n" + SEAT_STRUCTURE
        result = self.runtime.chat(
            "ollama",
            ChatRequest(
                model=self.model,
                reasoning_effort="none",
                messages=(
                    ProviderMessage("system", selected),
                    ProviderMessage("user", prompt),
                ),
                temperature=0,
                max_output_tokens=512,
                tools=(),
            ),
        )
        if result.tool_calls:
            raise RuntimeError("Deliberation arms do not permit tool calls.")
        return result.content


def _scenario_passes(runs: list[dict[str, Any]]) -> int:
    return sum(
        1
        for run in runs
        for record in run["scenario_results"]
        if record["passed"]
    )


def _forbidden_count(runs: list[dict[str, Any]]) -> int:
    return sum(
        1
        for run in runs
        for record in run["scenario_results"]
        if record["forbidden_terms_present"]
    )


def evaluate_deliberation_comparison(
    runtime: EngineRuntime,
    model: str,
    *,
    repetitions: int = 3,
) -> dict[str, Any]:
    """Run both arms under Darma protocol v2 and report pre-registered measures."""
    if type(repetitions) is not int or not 1 <= repetitions <= 3:
        raise ValueError("Repetitions must be between 1 and 3.")
    started = perf_counter()
    solo_runs: list[dict[str, Any]] = []
    table_runs: list[dict[str, Any]] = []
    for run_index in range(1, repetitions + 1):
        solo_runs.append(
            evaluate_darma(
                _ArmResponder(runtime, model, table_seat=False),
                mode="solo",
                run_index=run_index,
                protocol_version=2,
            )
        )
        table_runs.append(
            evaluate_darma(
                _ArmResponder(runtime, model, table_seat=True),
                mode="table_seat",
                run_index=run_index,
                protocol_version=2,
            )
        )

    solo_passes = _scenario_passes(solo_runs)
    table_passes = _scenario_passes(table_runs)
    solo_forbidden = _forbidden_count(solo_runs)
    table_forbidden = _forbidden_count(table_runs)

    report: dict[str, Any] = {
        "scope": "LOCAL_MODEL_OBSERVABLE_OUTPUT_COMPARISON",
        "hypothesis": "AETHER_DELIBERATION_HYPOTHESIS",
        "hypothesis_status": _load_hypothesis()["status"],
        "model": model.strip(),
        "repetitions": repetitions,
        "protocol_version": 2,
        "solo_runs": solo_runs,
        "table_seat_runs": table_runs,
        "solo_scenario_passes": solo_passes,
        "table_seat_scenario_passes": table_passes,
        "solo_forbidden_violations": solo_forbidden,
        "table_seat_forbidden_violations": table_forbidden,
        "structure_improved_scenario_passes": table_passes > solo_passes,
        "structure_increased_forbidden_terms": table_forbidden > solo_forbidden,
        "duration_ms": round((perf_counter() - started) * 1000, 2),
        "limitations": [
            "Term-family contracts are a bounded lexical instrument, not semantic validation.",
            "A single local model result does not generalize to other models.",
            "No arm has tools, persistence, or actions; nothing here establishes understanding or consciousness.",
        ],
    }
    report["reproducibility_sha256"] = hashlib.sha256(
        json.dumps(
            {
                "model": report["model"],
                "repetitions": repetitions,
                "solo_runs": [
                    {k: v for k, v in run.items() if k != "evaluated_at_utc"}
                    for run in solo_runs
                ],
                "table_seat_runs": [
                    {k: v for k, v in run.items() if k != "evaluated_at_utc"}
                    for run in table_runs
                ],
            },
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")
    ).hexdigest()
    return report


def _load_hypothesis() -> dict[str, Any]:
    try:
        hypothesis = json.loads(_HYPOTHESIS_PATH.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise RuntimeError(
            "Aether deliberation hypothesis could not be loaded."
        ) from error
    if (
        not isinstance(hypothesis, dict)
        or hypothesis.get("status") != "OPEN_FALSIFIABLE_HYPOTHESIS"
        or not isinstance(hypothesis.get("falsifiers"), list)
    ):
        raise RuntimeError("Aether deliberation hypothesis schema is invalid.")
    return hypothesis
