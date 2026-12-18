from aether_engine.model_providers import (
    ChatRequest,
    ChatTool,
    LocalEngineProvider,
    ModelInfo,
    OllamaProvider,
    ProviderMessage,
    ToolCall,
)
from aether_engine.model_providers.ollama import OllamaProviderError


def test_ollama_chat_uses_typed_request_and_returns_usage(monkeypatch):
    provider = OllamaProvider()
    captured = {}

    def request(path, payload=None):
        captured["path"] = path
        captured["payload"] = payload
        return {
            "model": "qwen-local",
            "message": {"content": "  A local response.  "},
            "prompt_eval_count": 8,
            "eval_count": 4,
        }

    monkeypatch.setattr(provider, "request", request)
    response = provider.chat(
        ChatRequest(
            "qwen-local",
            (
                ProviderMessage("system", "Be concise."),
                ProviderMessage("user", "Describe the image.", ("aW1hZ2U=",)),
            ),
            temperature=0.4,
            max_output_tokens=128,
        )
    )

    assert captured["path"] == "/api/chat"
    assert captured["payload"] == {
        "model": "qwen-local",
        "stream": False,
        "messages": [
            {"role": "system", "content": "Be concise."},
            {
                "role": "user",
                "content": "Describe the image.",
                "images": ["aW1hZ2U="],
            },
        ],
        "options": {"temperature": 0.4, "num_predict": 128},
    }
    assert response.content == "  A local response.  "
    assert response.model == "qwen-local"
    assert response.prompt_tokens == 8
    assert response.completion_tokens == 4


def test_ollama_chat_parses_tool_calls_without_executing_them(monkeypatch):
    provider = OllamaProvider()
    captured = {}
    tool = ChatTool(
        "propose_matrix_test_drive",
        "Propose a confirmed simulation.",
        {"type": "object", "properties": {}, "additionalProperties": False},
    )

    def request(path, payload=None):
        captured["payload"] = payload
        return {
            "model": "qwen-local",
            "message": {
                "content": "",
                "tool_calls": [
                    {
                        "function": {
                            "name": tool.name,
                            "arguments": {},
                        }
                    }
                ],
            },
        }

    monkeypatch.setattr(provider, "request", request)
    response = provider.chat(
        ChatRequest(
            "qwen-local",
            (ProviderMessage("user", "Run a simulated test drive."),),
            tools=(tool,),
        )
    )

    assert captured["payload"]["tools"] == [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters,
            },
        }
    ]
    assert response.content == ""
    assert response.tool_calls == (ToolCall(tool.name, {}),)


def test_ollama_chat_distinguishes_reasoning_only_from_empty_response(monkeypatch):
    provider = OllamaProvider()
    monkeypatch.setattr(
        provider,
        "request",
        lambda path, payload=None: {
            "model": "qwen-local",
            "message": {
                "content": "",
                "thinking": "private reasoning must not be surfaced",
            },
        },
    )

    try:
        provider.chat(
            ChatRequest("qwen-local", (ProviderMessage("user", "Answer"),))
        )
    except OllamaProviderError as error:
        assert "reasoning without a final answer" in str(error)
        assert "private reasoning" not in str(error)
    else:
        raise AssertionError("Expected reasoning-only output to be rejected.")


def test_ollama_request_reports_timeout_separately(monkeypatch):
    provider = OllamaProvider(timeout=0.1)

    class TimedOutConnection:
        sock = None

        def request(self, *args, **kwargs):
            raise TimeoutError("socket timed out")

        def close(self):
            pass

    monkeypatch.setattr(
        provider,
        "connection_factory",
        lambda *args, **kwargs: TimedOutConnection(),
    )

    try:
        provider.request("/api/chat", {"model": "qwen-local"})
    except OllamaProviderError as error:
        assert "timed out after 0.1s" in str(error)
        assert isinstance(error.__cause__, TimeoutError)
    else:
        raise AssertionError("Expected Ollama timeout to be surfaced.")


def test_ollama_list_models_returns_typed_capabilities_and_health(monkeypatch):
    provider = OllamaProvider()
    monkeypatch.setattr(
        provider,
        "request",
        lambda path: {
            "models": [
                {"name": "qwen-local", "capabilities": ["vision", "tools"]},
                {"name": "text-local"},
            ]
        },
    )

    assert provider.list_models() == (
        ModelInfo("qwen-local", ("vision", "tools")),
        ModelInfo("text-local", ()),
    )
    assert provider.health().available is True
    assert provider.health().model_count == 2


def test_local_engine_provider_maps_chat_and_reasoning_effort(tmp_path):
    class LocalEngine:
        model_path = tmp_path / "local.gguf"

        def execute_local_inference(
            self, *, prompt, reasoning_effort, max_output_tokens=None
        ):
            assert prompt == "Explain this."
            assert reasoning_effort == "high"
            assert max_output_tokens == 2048
            return {"status": "SUCCESS", "model": "local.gguf", "output": "Answer"}

        def preload(self):
            return None

    provider = LocalEngineProvider(LocalEngine)
    result = provider.chat(
        ChatRequest(
            "local.gguf",
            (ProviderMessage("user", "Explain this."),),
            reasoning_effort="high",
        )
    )
    assert result.model == "local.gguf"
    assert result.content == "Answer"


def test_local_engine_provider_preserves_unavailable_status(tmp_path):
    class LocalEngine:
        model_path = tmp_path / "missing.gguf"

        def execute_local_inference(
            self, *, prompt, reasoning_effort, max_output_tokens=None
        ):
            return {
                "status": "OFFLINE_FALLBACK",
                "output": "Local model weights are missing.",
            }

        def preload(self):
            return None

    from aether_engine.model_providers import LocalInferenceProviderError

    provider = LocalEngineProvider(LocalEngine)
    try:
        provider.chat(
            ChatRequest("missing.gguf", (ProviderMessage("user", "Hello"),))
        )
    except LocalInferenceProviderError as error:
        assert error.status == "OFFLINE_FALLBACK"
        assert error.http_status == 503
        assert str(error) == "Local model weights are missing."
    else:
        raise AssertionError("Expected the unavailable local model to fail.")
