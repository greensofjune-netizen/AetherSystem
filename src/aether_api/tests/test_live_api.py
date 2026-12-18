import base64
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from aether_api.api import live
from aether_api.db_models import Base, DeploymentApprovalRecord, PreviewJobRecord
from aether_engine.model_providers import ChatResult, ModelInfo, OllamaProviderError

app = live.app


def test_authentication_rate_limit_returns_retry_after(monkeypatch):
    class EmptyDatabase:
        def scalar(self, _query):
            return None

    def override_db():
        yield EmptyDatabase()

    monkeypatch.setattr(live, "_auth_attempts", {})
    monkeypatch.setattr(live, "AUTH_RATE_LIMIT", 2)
    live.app.dependency_overrides[live.get_db] = override_db
    client = TestClient(live.app)
    try:
        for forwarded_host in ("192.0.2.1", "192.0.2.2"):
            response = client.post("/api/auth/login", headers={"X-Forwarded-For": forwarded_host}, json={
                "email": "missing@example.test", "password": "incorrect",
            })
            assert response.status_code == 401
        limited = client.post("/api/auth/login", json={"email": "missing@example.test", "password": "incorrect"})
        assert limited.status_code == 429
        assert limited.json()["error"]["code"] == "RATE_LIMITED"
        assert int(limited.headers["retry-after"]) > 0
    finally:
        live.app.dependency_overrides.pop(live.get_db, None)


def test_authentication_rate_limit_is_per_client_and_expires(monkeypatch):
    class EmptyDatabase:
        def scalar(self, _query):
            return None

    def override_db():
        yield EmptyDatabase()

    monkeypatch.setattr(live, "_auth_attempts", {})
    monkeypatch.setattr(live, "AUTH_RATE_LIMIT", 1)
    live.app.dependency_overrides[live.get_db] = override_db
    first = TestClient(live.app, client=("192.0.2.1", 1))
    second = TestClient(live.app, client=("192.0.2.2", 2))
    login = {"email": "missing@example.test", "password": "incorrect"}
    try:
        assert first.post("/api/auth/login", json=login).status_code == 401
        assert second.post("/api/auth/login", json=login).status_code == 401
        assert first.post("/api/auth/register", json={
            "name": "Test", "email": "new@example.test", "password": "correct-horse-battery",
        }).status_code == 429
        live._auth_attempts["192.0.2.1"][0] -= live.AUTH_RATE_WINDOW_SECONDS
        assert first.post("/api/auth/login", json=login).status_code == 401
    finally:
        live.app.dependency_overrides.pop(live.get_db, None)


def test_authentication_rate_limit_is_atomic_under_concurrency(monkeypatch):
    class EmptyDatabase:
        def scalar(self, _query):
            return None

    def override_db():
        yield EmptyDatabase()

    monkeypatch.setattr(live, "_auth_attempts", {})
    monkeypatch.setattr(live, "AUTH_RATE_LIMIT", 2)
    live.app.dependency_overrides[live.get_db] = override_db
    client = TestClient(live.app)
    try:
        def attempt(_index):
            return client.post("/api/auth/login", json={
                "email": "missing@example.test", "password": "incorrect",
            }).status_code

        with ThreadPoolExecutor(max_workers=8) as executor:
            results = list(executor.map(attempt, range(8)))
        assert results.count(401) == 2
        assert results.count(429) == 6
    finally:
        live.app.dependency_overrides.pop(live.get_db, None)


def test_concurrent_file_saves_cannot_overwrite_the_same_revision(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'save-race.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_db():
        with sessions() as session:
            yield session

    live.app.dependency_overrides[live.get_db] = override_db
    client = TestClient(live.app)
    try:
        assert client.post('/api/auth/register', json={
            'name': 'Owner', 'email': 'race@example.test', 'password': 'correct-horse-battery',
        }).status_code == 201
        workspace_id = client.post('/api/workspaces', json={
            'repository': 'save-race', 'branch': 'main', 'runtime': 'Python 3.15',
        }).json()['workspaceId']
        assert client.put('/api/files/index.html', json={
            'workspaceId': workspace_id, 'content': 'original', 'expectedRevision': 0,
        }).status_code == 200
        barrier = Barrier(2, timeout=10)

        @event.listens_for(engine, 'before_cursor_execute')
        def synchronize_updates(_connection, _cursor, statement, _parameters, _context, _executemany):
            if statement.lstrip().upper().startswith('UPDATE WORKSPACE_FILES'):
                barrier.wait()

        def save(content):
            return client.put('/api/files/index.html', json={
                'workspaceId': workspace_id, 'content': content, 'expectedRevision': 1,
            }).status_code

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(save, ['first', 'second']))
        assert sorted(results) == [200, 409]
        files = client.get('/api/files', params={'workspaceId': workspace_id}).json()['entries']
        assert files[0]['revision'] == 2
        assert files[0]['content'] in {'first', 'second'}
    finally:
        live.app.dependency_overrides.clear()
        engine.dispose()


def test_concurrent_validation_requests_dispatch_only_one_run(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'validation-race.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_db():
        with sessions() as session:
            yield session

    dispatches = []
    monkeypatch.setattr(live, 'enqueue_validation_run', lambda run_id, token: dispatches.append(run_id))
    live.app.dependency_overrides[live.get_db] = override_db
    client = TestClient(live.app)
    try:
        assert client.post('/api/auth/register', json={
            'name': 'Owner', 'email': 'validation-race@example.test', 'password': 'correct-horse-battery',
        }).status_code == 201
        workspace_id = client.post('/api/workspaces', json={
            'repository': 'validation-race', 'branch': 'main', 'runtime': 'Python 3.15',
        }).json()['workspaceId']
        barrier = Barrier(2, timeout=10)

        @event.listens_for(engine, 'before_cursor_execute')
        def synchronize_locks(_connection, _cursor, statement, _parameters, _context, _executemany):
            if statement.lstrip().upper().startswith('UPDATE WORKSPACES'):
                barrier.wait()

        def run_validation(_index):
            return client.post('/api/validation-runs', json={
                'workspaceId': workspace_id, 'checks': ['test'],
            }).status_code

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(run_validation, range(2)))
        assert sorted(results) == [202, 409]
        assert len(dispatches) == 1
    finally:
        live.app.dependency_overrides.clear()
        engine.dispose()


def test_concurrent_preview_decisions_dispatch_only_once(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'approval-race.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_db():
        with sessions() as session:
            yield session

    dispatches = []
    monkeypatch.setattr(live, 'enqueue_preview_job', lambda job_id, token: dispatches.append(job_id))
    live.app.dependency_overrides[live.get_db] = override_db
    client = TestClient(live.app)
    try:
        assert client.post('/api/auth/register', json={
            'name': 'Owner', 'email': 'approval-race@example.test', 'password': 'correct-horse-battery',
        }).status_code == 201
        workspace_id = client.post('/api/workspaces', json={
            'repository': 'approval-race', 'branch': 'main', 'runtime': 'Python 3.15',
        }).json()['workspaceId']
        assert client.put('/api/files/index.html', json={
            'workspaceId': workspace_id, 'content': '<h1>Review</h1>', 'expectedRevision': 0,
        }).status_code == 200
        request_barrier = Barrier(2, timeout=10)

        def synchronize_requests(_connection, _cursor, statement, _parameters, _context, _executemany):
            if statement.lstrip().upper().startswith('UPDATE WORKSPACES'):
                request_barrier.wait()

        event.listen(engine, 'before_cursor_execute', synchronize_requests)
        with ThreadPoolExecutor(max_workers=2) as executor:
            requests = list(executor.map(
                lambda _index: client.post('/api/preview/jobs', json={'workspaceId': workspace_id}), range(2),
            ))
        event.remove(engine, 'before_cursor_execute', synchronize_requests)
        assert [response.status_code for response in requests] == [202, 202]
        assert requests[0].json()['approvalId'] == requests[1].json()['approvalId']
        approval_id = requests[0].json()['approvalId']
        barrier = Barrier(2, timeout=10)

        @event.listens_for(engine, 'before_cursor_execute')
        def synchronize_locks(_connection, _cursor, statement, _parameters, _context, _executemany):
            if 'SET STATUS=PREVIEW_APPROVAL_REQUESTS.STATUS' in statement.upper():
                barrier.wait()

        def decide(_index):
            return client.post(f'/api/preview/approvals/{approval_id}/decision', json={'decision': 'approve'}).status_code

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(decide, range(2)))
        assert sorted(results) == [200, 409]
        assert len(dispatches) == 1
    finally:
        live.app.dependency_overrides.clear()
        engine.dispose()


PLAN_ROUTES = {
    ("GET", "/api/health"),
    ("POST", "/api/workspaces"),
    ("GET", "/api/workspaces/{workspace_id}"),
    ("POST", "/api/workspaces/{workspace_id}/suspend"),
    ("DELETE", "/api/workspaces/{workspace_id}"),
    ("GET", "/api/files"),
    ("PUT", "/api/files/{path:path}"),
    ("POST", "/api/validation-runs"),
    ("POST", "/api/branches/{branch_name}/push"),
    ("POST", "/api/chat/messages"),
    ("POST", "/api/preview/jobs"),
    ("GET", "/api/preview/approvals"),
    ("POST", "/api/preview/approvals/{approval_id}/decision"),
    ("GET", "/api/internal/preview-jobs/{job_id}/snapshot"),
    ("POST", "/api/internal/preview-jobs/{job_id}/result"),
    ("GET", "/api/internal/validation-runs/{run_id}/claim"),
    ("POST", "/api/internal/validation-runs/{run_id}/result"),
    ("POST", "/api/deployments/approve"),
    ("POST", "/api/jobs/{job_id}/approve"),
    ("GET", "/api/autopilot/models"),
    ("POST", "/api/autopilot/verify"),
    ("POST", "/api/autopilot/authorize-action"),
}


def test_plan_route_inventory() -> None:
    registered = {
        (method, route.path)
        for route in app.routes
        for method in getattr(route, "methods", set())
        if route.path.startswith("/api/")
    }
    assert PLAN_ROUTES <= registered


def test_auth_and_error_shape() -> None:
    client = TestClient(app)
    health = client.get("/api/health")
    assert health.status_code == 200

    unauthorized = client.get("/api/workspaces")
    assert unauthorized.status_code == 401
    assert unauthorized.json()["error"]["code"] == "UNAUTHORIZED"
    assert client.get("/api/autopilot/models").status_code == 401
    assert client.get("/api/chat/status").status_code == 401
    assert client.post("/api/formulas/physics/projectile", json={
        "speed_mps": 50, "launch_angle_deg": 30,
    }).status_code == 404
    assert client.get("/api/rnd/experiments").status_code == 404
    assert client.post("/api/formulas/physics/pendulum", json={
        "length_m": 2, "initial_angle_deg": 10,
    }).status_code == 404


def test_routes_persist_and_return_clean_responses(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv(
        "AETHER_PREVIEW_LINK_SECRET",
        "local-preview-link-signing-secret-32-bytes",
    )
    engine = create_engine(
        f"sqlite:///{tmp_path / 'api-smoke.db'}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record) -> None:
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    test_sessions = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_db():
        with test_sessions() as session:
            yield session

    monkeypatch.setattr(live, "SessionLocal", test_sessions)
    live.app.dependency_overrides[live.get_db] = override_db
    client = TestClient(live.app)
    try:
        assert client.get("/api/health").status_code == 200
        registration = client.post("/api/auth/register", json={
            "name": "Workspace Owner",
            "email": "owner@example.test",
            "password": "correct-horse-battery",
        })
        assert registration.status_code == 201
        duplicate_registration = client.post("/api/auth/register", json={
            "name": "Workspace Owner",
            "email": "owner@example.test",
            "password": "correct-horse-battery",
        })
        assert duplicate_registration.status_code == 409
        assert client.get("/api/session").json()["email"] == "owner@example.test"
        assert client.get("/api/rnd/experiments").status_code == 404
        assert client.post("/api/formulas/physics/projectile", json={
            "speed_mps": 50, "launch_angle_deg": 30,
        }).status_code == 404
        assert client.get("/api/reference-data").status_code == 200
        assert client.get("/api/workspaces").json() == []

        monkeypatch.setattr(
            live.walkthrough_autopilot,
            "models",
            lambda: (ModelInfo("text-only", ("chat",)),),
        )
        model_status = client.get("/api/autopilot/models")
        assert model_status.status_code == 200
        assert model_status.json()["visionModel"] is None
        assert model_status.json()["engineCapabilities"] == [
            "autopilot.walkthrough.verify"
        ]
        walkthrough = client.post("/api/autopilot/verify", json={
            "workflowId": "workspace-list",
            "origin": "http://localhost:5174",
            "path": "/",
            "title": "Aether System",
            "visibleText": "Workspaces All workspaces",
            "controls": ["Create workspace", "Refresh workspace list"],
        })
        assert walkthrough.status_code == 200
        assert walkthrough.json()["status"] == "VERIFIED"
        assert walkthrough.json()["actionsExecuted"] is False
        assert walkthrough.json()["voiceNoteReceived"] is False

        screenshot_request = {
            "workflowId": "workspace-list",
            "origin": "http://localhost:5174",
            "path": "/",
            "title": "Aether System",
            "visibleText": "Workspaces All workspaces",
            "controls": ["Create workspace", "Refresh workspace list"],
            "screenshotBase64": base64.b64encode(b"jpeg-frame").decode("ascii"),
            "analyzeScreenshot": True,
        }
        no_vision = client.post("/api/autopilot/verify", json=screenshot_request)
        assert no_vision.json()["status"] == "VERIFIED"
        assert no_vision.json()["vision"]["status"] == "no_vision_model"
        assert no_vision.json()["actionsExecuted"] is False

        monkeypatch.setattr(
            live.walkthrough_autopilot,
            "models",
            lambda: (ModelInfo("vision-local", ("vision",)),),
        )
        monkeypatch.setattr(
            live.walkthrough_autopilot,
            "analyze_screenshot",
            lambda _observation: {
                "model": "vision-local",
                "commentary": "A local workspace list is visible.",
            },
        )
        with_vision = client.post("/api/autopilot/verify", json=screenshot_request)
        assert with_vision.json()["status"] == "VERIFIED"
        assert with_vision.json()["vision"] == {
            "status": "analyzed",
            "model": "vision-local",
            "commentary": "A local workspace list is visible.",
        }

        gated_action = client.post("/api/autopilot/authorize-action", json={
            "action": "create_workspace",
        })
        assert gated_action.status_code == 200
        assert gated_action.json()["status"] == "REQUIRES_HUMAN_APPROVAL"
        assert gated_action.json()["executed"] is False
        forged_approval = client.post("/api/autopilot/authorize-action", json={
            "action": "create_workspace",
            "humanApproved": True,
        })
        assert forged_approval.status_code == 422

        created = client.post("/api/workspaces", json={
            "repository": "integration-check",
            "branch": "main",
            "runtime": "Python 3.15",
        })
        assert created.status_code == 201
        workspace_id = created.json()["workspaceId"]
        assert client.get(f"/api/workspaces/{workspace_id}").status_code == 200
        editor_walkthrough = client.post("/api/autopilot/verify", json={
            "workflowId": "workspace-editor",
            "origin": "http://localhost:5174",
            "path": f"/workspace/{workspace_id}/editor",
            "title": "Aether System",
            "visibleText": "Workspace editor Open files Private preview",
            "controls": ["Run validation"],
        })
        assert editor_walkthrough.status_code == 200
        assert editor_walkthrough.json()["status"] == "VERIFIED"
        assert client.post(f"/api/workspaces/{workspace_id}/suspend").status_code == 200
        assert client.post(f"/api/workspaces/{workspace_id}/resume").status_code == 200

        brief = client.get(f"/api/workspaces/{workspace_id}/operator/brief")
        assert brief.status_code == 200
        assert brief.json()["workspaceStatus"] == "running"
        assert brief.json()["completionReady"] is True

        recorded = client.post(f"/api/workspaces/{workspace_id}/operator/ledger", json={
            "kind": "behavior",
            "title": "Voice interaction observed",
            "details": {"transcript": "verify the workspace"},
            "severity": "info",
            "status": "observed",
            "source": "browser_voice",
        })
        assert recorded.status_code == 201
        ledger = client.get(f"/api/workspaces/{workspace_id}/operator/ledger")
        assert ledger.status_code == 200
        assert ledger.json()["entries"][0]["kind"] == "behavior"
        assert client.get(
            f"/api/workspaces/{workspace_id}/operator/ledger?kind=unknown"
        ).status_code == 422

        files_url = f"/api/files?workspaceId={workspace_id}"
        assert client.get(files_url).json()["entries"] == []
        saved = client.put(
            "/api/files/src%2Fmain.py",
            params={"workspaceId": workspace_id},
            json={"workspaceId": workspace_id, "content": "print('live')", "expectedRevision": 0},
        )
        assert saved.status_code == 200
        assert saved.json()["revision"] == 1
        assert client.get(files_url).json()["entries"][0]["content"] == "print('live')"
        stale_create = client.put(
            "/api/files/src%2Fmain.py",
            params={"workspaceId": workspace_id},
            json={"workspaceId": workspace_id, "content": "stale", "expectedRevision": 0},
        )
        assert stale_create.status_code == 409

        index_file = client.put(
            "/api/files/index.html",
            params={"workspaceId": workspace_id},
            json={
                "workspaceId": workspace_id,
                "content": "<!doctype html><title>Preflight</title><h1>Safe</h1>",
                "expectedRevision": 0,
            },
        )
        assert index_file.status_code == 200, index_file.text

        validation_dispatches = []
        monkeypatch.setattr(
            live,
            "enqueue_validation_run",
            lambda run_id, token: validation_dispatches.append((run_id, token)),
        )
        validation = client.post("/api/validation-runs", json={
            "workspaceId": workspace_id,
            "commit": "working-tree",
            "checks": ["test"],
        })
        assert validation.status_code == 202
        assert validation_dispatches[0][0] == validation.json()["runId"]
        assert validation_dispatches[0][1]
        run_id, worker_token = validation_dispatches[0]
        wrong_claim = client.get(
            f"/api/internal/validation-runs/{run_id}/claim",
            headers={"X-Aether-Preview-Token": "wrong-token"},
        )
        assert wrong_claim.status_code == 404
        worker_headers = {"X-Aether-Preview-Token": worker_token}
        claimed = client.get(
            f"/api/internal/validation-runs/{run_id}/claim",
            headers=worker_headers,
        )
        assert claimed.status_code == 200
        assert claimed.json() == {
            "runId": run_id,
            "status": "running",
            "checks": ["test"],
            "runtime": "Python 3.15",
            "files": {
                "index.html": "<!doctype html><title>Preflight</title><h1>Safe</h1>",
                "src/main.py": "print('live')",
            },
        }
        validation_result = {
            "success": False,
            "summary": "No sandboxed lint/test runner is configured; no project code was executed.",
        }
        completed_validation = client.post(
            f"/api/internal/validation-runs/{run_id}/result",
            headers=worker_headers,
            json=validation_result,
        )
        assert completed_validation.status_code == 200
        assert completed_validation.json()["status"] == "failed"
        assert client.get("/api/jobs").json()[0]["resultSummary"] == validation_result["summary"]
        repeated_result = client.post(
            f"/api/internal/validation-runs/{run_id}/result",
            headers=worker_headers,
            json={"success": True, "summary": "Do not overwrite a terminal result."},
        )
        assert repeated_result.json()["status"] == "failed"
        assert repeated_result.json()["summary"] == validation_result["summary"]
        assert client.get("/api/validation-runs", params={"workspaceId": workspace_id}).status_code == 200
        assert client.post("/api/branches/main/push", json={
            "workspaceId": workspace_id,
            "commit": "working-tree",
            "protectedBranch": True,
        }).status_code == 403
        provider_requests = []

        def fake_chat(request):
            provider_requests.append(request)
            return ChatResult(request.model, "The workspace is ready for review.")

        monkeypatch.setattr(live.chat_provider, "chat", fake_chat)
        monkeypatch.setattr(
            live.chat_provider,
            "list_models",
            lambda: (ModelInfo(live.CHAT_MODEL, ("chat",)),),
        )
        chat_status = client.get("/api/chat/status")
        assert chat_status.status_code == 200
        assert chat_status.json() == {
            "provider": "local Ollama",
            "model": live.CHAT_MODEL,
            "available": True,
            "capabilities": ["chat"],
        }
        english_chat = client.post("/api/chat/messages", json={
            "workspaceId": workspace_id,
            "message": "Check the workspace",
            "languageMode": "English",
        })
        assert english_chat.status_code == 200
        assert english_chat.json()["response"] == "The workspace is ready for review."
        assert provider_requests[0].model == live.CHAT_MODEL
        assert provider_requests[0].tools == ()

        latin_phrase = client.post("/api/chat/messages", json={
            "workspaceId": workspace_id,
            "message": "truth",
            "languageMode": "Latin",
        })
        assert latin_phrase.status_code == 200
        assert latin_phrase.json()["response"].startswith("veritas")
        assert latin_phrase.json()["responseState"] == "Reviewed phrasebook"

        unsupported_phrase = client.post("/api/chat/messages", json={
            "workspaceId": workspace_id,
            "message": "a brand new sentence",
            "languageMode": "Egyptian transliteration",
        })
        assert unsupported_phrase.status_code == 200
        assert unsupported_phrase.json()["responseState"] == "Unsupported generated form"
        assert "No reviewed historical rendering is available" in unsupported_phrase.json()["response"]
        assert len(provider_requests) == 1
        saved_chat = client.get("/api/chat/messages", params={"workspaceId": workspace_id})
        assert saved_chat.status_code == 200
        assert len(saved_chat.json()) == 3

        def unavailable_chat(_request):
            raise OllamaProviderError("Ollama is unavailable.")

        monkeypatch.setattr(live.chat_provider, "chat", unavailable_chat)
        unavailable = client.post("/api/chat/messages", json={
            "workspaceId": workspace_id,
            "message": "This should not be persisted.",
            "languageMode": "English",
        })
        assert unavailable.status_code == 503
        assert unavailable.json()["error"]["message"].startswith(
            "The configured local chat model is unavailable"
        )
        assert len(client.get("/api/chat/messages", params={"workspaceId": workspace_id}).json()) == 3
        invalid_preview = client.post("/api/preview/jobs", json={
            "workspaceId": workspace_id,
            "commit": "working-tree",
        })
        assert invalid_preview.status_code == 202
        first_approval_id = invalid_preview.json()["approvalId"]
        assert invalid_preview.json()["status"] == "pending"
        duplicate_preview = client.post("/api/preview/jobs", json={
            "workspaceId": workspace_id,
            "commit": "working-tree",
        })
        assert duplicate_preview.status_code == 202
        assert duplicate_preview.json()["approvalId"] == first_approval_id
        pending_approvals = client.get("/api/preview/approvals")
        assert pending_approvals.status_code == 200
        assert len(pending_approvals.json()) == 1
        assert pending_approvals.json()[0]["approvalId"] == first_approval_id
        rejected = client.post(
            f"/api/preview/approvals/{first_approval_id}/decision",
            json={"decision": "reject"},
        )
        assert rejected.json()["status"] == "rejected"

        second_request = client.post("/api/preview/jobs", json={
            "workspaceId": workspace_id,
            "commit": "working-tree",
        })
        second_approval_id = second_request.json()["approvalId"]
        dispatched = []
        monkeypatch.setattr(
            live,
            "enqueue_preview_job",
            lambda job_id, token: dispatched.append((job_id, token)),
        )
        approved = client.post(
            f"/api/preview/approvals/{second_approval_id}/decision",
            json={"decision": "approve"},
        )
        assert approved.status_code == 200
        assert approved.json()["status"] == "approved"
        assert len(dispatched) == 1
        job_id, worker_token = dispatched[0]
        worker_headers = {"X-Aether-Preview-Token": worker_token}
        wrong_worker = client.get(
            f"/api/internal/preview-jobs/{job_id}/snapshot",
            headers={"X-Aether-Preview-Token": "wrong-token"},
        )
        assert wrong_worker.status_code == 404
        claimed_snapshot = client.get(
            f"/api/internal/preview-jobs/{job_id}/snapshot",
            headers=worker_headers,
        )
        assert claimed_snapshot.status_code == 200
        assert claimed_snapshot.json()["status"] == "running"
        assert claimed_snapshot.json()["snapshot"]["index.html"].startswith("<!doctype html>")
        worker_result = {
            "success": True,
            "summary": "Static HTML checks passed.",
        }
        completed = client.post(
            f"/api/internal/preview-jobs/{job_id}/result",
            headers=worker_headers,
            json=worker_result,
        )
        assert completed.status_code == 200
        assert completed.json()["status"] == "completed"
        preview_link = client.get(f"/api/workspaces/{workspace_id}/preview")
        assert preview_link.status_code == 200
        preview_url = preview_link.json()["url"]
        assert f"{job_id}.localhost:8091" in preview_url
        approval_list = client.get("/api/preview/approvals").json()
        approval_payload = next(item for item in approval_list if item["approvalId"] == second_approval_id)
        assert approval_payload["previewUrl"] == preview_url
        monkeypatch.setattr(
            live.chat_provider,
            "chat",
            lambda _request: ChatResult(
                live.CHAT_MODEL,
                "The static HTML check passed, and the isolated preview is available until expiry.",
            ),
        )
        darma_summary = client.post(
            f"/api/preview/approvals/{second_approval_id}/darma-summary"
        )
        assert darma_summary.status_code == 200
        assert darma_summary.json()["verifiedResult"] == "Static HTML checks passed."
        assert "static HTML check passed" in darma_summary.json()["summary"]
        assert darma_summary.json()["previewUrl"] == preview_url
        assert darma_summary.json()["expiresAt"]
        assert client.post(
            f"/api/internal/preview-jobs/{job_id}/result",
            headers=worker_headers,
            json=worker_result,
        ).json()["status"] == "completed"
        assert client.get(f"/api/workspaces/{workspace_id}/preview").json()["url"] == preview_url
        assert client.post("/api/deployments/approve", json={
            "deploymentId": "deployment-check",
            "environment": "development",
        }).status_code == 200
        production_approval = client.post("/api/deployments/approve", json={
            "deploymentId": "production-approval-check",
            "environment": "production",
        })
        assert production_approval.status_code == 403
        with test_sessions() as session:
            assert session.get(
                DeploymentApprovalRecord, "production-approval-check"
            ) is None

        db_preview = PreviewJobRecord(
            id="preview-approval-check",
            workspace_id=workspace_id,
            commit_sha="test",
            url="http://localhost:5174/",
            status="running",
            expires_at=live.datetime.now(live.timezone.utc) + live.timedelta(hours=1),
        )
        with test_sessions() as session:
            session.add(db_preview)
            session.commit()
        preview_approval = client.post("/api/jobs/preview-approval-check/approve")
        assert preview_approval.status_code == 503
        assert "preview worker is not configured" in preview_approval.json()["error"]["message"]
        assert client.get("/api/settings").status_code == 200
        settings = client.get("/api/settings").json()
        assert client.put("/api/settings", json=settings).status_code == 200

        assert client.delete(f"/api/workspaces/{workspace_id}").status_code == 200
        assert client.get(f"/api/workspaces/{workspace_id}").status_code == 404
        assert client.post("/api/auth/logout").status_code == 204
        assert client.get("/api/session").json() is None
    finally:
        live.app.dependency_overrides.pop(live.get_db, None)
        engine.dispose()
