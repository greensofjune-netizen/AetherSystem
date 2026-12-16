# Integration Plan

## Backend API
- Project: `src/aether_api`
- Root launcher: `src/aether_api/api/live.py`
- Run: `python -m uvicorn src.aether_api.api.live:app --host 0.0.0.0 --port 8000`
- Health: `GET /api/health`
- Build/check: `python -m compileall -q src/aether_api services/workspace-controller workers/pipeline-worker`
- Focused API tests: `src/aether_api/tests/test_live_api.py` (2 passing in the scaffold checkpoint)
- Framework: FastAPI
- Pydantic models: `src/aether_api/models/`
- Config and Azure boundaries: `src/aether_api/config.py`, `src/aether_api/azure.py`
- Service registries: `src/aether_api/services.py`, `src/aether_api/registry.py`
- English chat uses the local Ollama provider (`AETHER_CHAT_MODEL`, default `qwen3.5:4b`). Preview requests require explicit approval; approved snapshots pass through Azurite, Functions, and the isolated static checker before being served on a signed per-job `*.localhost` URL for one hour. Public-domain hosting remains unconfigured pending Cloudflare Access verification and a cost/security review.

## Workspace Controller
- Project: `services/workspace-controller`
- Integrate agent should add the controller entry and isolate workspace lifecycle operations behind interfaces.
- Health: `GET /health`

## Pipeline Worker
- Project: `workers/pipeline-worker`
- Host: Azure Functions Python v2
- Entry: `function_app.py`
- Local settings: `local.settings.json`

## Frontend
- Primary existing project: `services/web`
- Dev: `npm --prefix services/web run dev`
- Build: `npm --prefix services/web run build` (passing at the scaffold checkpoint)
- Duplicate scaffold: `frontend/aether-web`
- Reconcile `frontend/aether-web` with `services/web/`; preserve the existing primary workspace app and the plan-approved five-page information architecture.
- API seam target: `src/api/index.ts`, backed by a typed `ApiClient`; replace the mock implementation without rewriting page call sites.
- Mock implementation: `src/api/mockClient.ts`
- Mock state switcher: `src/api/previewState.ts`
- Remove mock-only imports outside `src/api/` and delete preview mock state after live wiring.
- Existing pages: Workspaces, Editor, Chat, Jobs and Previews, Settings

## API Routes
- `GET /api/health`
- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/session`
- `POST /api/auth/logout`
- `GET /api/reference-data`
- `GET /api/workspaces`
- `POST /api/workspaces`
- `GET /api/workspaces/{workspace_id}`
- `POST /api/workspaces/{workspace_id}/suspend`
- `POST /api/workspaces/{workspace_id}/resume`
- `DELETE /api/workspaces/{workspace_id}`
- `GET /api/files`
- `PUT /api/files/{path:path}`
- `POST /api/validation-runs`
- `GET /api/validation-runs`
- `GET /api/jobs`
- `POST /api/jobs/{job_id}/approve`
- `POST /api/branches/{branch_name}/push`
- `GET /api/chat/messages`
- `POST /api/chat/messages`
- `POST /api/operator/repair/plan`
- `POST /api/operator/repair/execute`
- `POST /api/operator/repair/patch`
- `POST /api/preview/jobs`
- `GET /api/workspaces/{workspace_id}/preview`
- `POST /api/deployments/approve`
- `GET /api/settings`
- `PUT /api/settings`

## Database
- Type: PostgreSQL
- Migration tool: Alembic
- Migration directory: `src/aether_api/migrations`
- Connection env: `DATABASE_URL`
- Explicit requirement: NO seed data.

## Shared Types
- Frontend types: `frontend/aether-web/src/api/types.ts`
- Backend Pydantic models: `src/aether_api/models/models.py`

## Services
- Essential: PostgreSQL, Blob Storage, Queue Storage, Azure Container Apps Jobs, Azure Functions, Azure Container Registry, Azure Key Vault
- Enhancement: Redis, Azure Monitor
- Enhancement implementations must catch failures and provide fallback behavior without throwing constructors.

## Integration Results
- PostgreSQL schema re-verification (2026-12-13): the existing Alembic graph has one head, `0009_merge_operator_validation`; offline PostgreSQL DDL generation succeeded through that head, and the repository's Compose-local migration task completed without reported errors. The existing revisions provide the schema, so no duplicate migration was added and no seed data was created.
- Alembic revision `0004_api_domain_constraints` adds runtime, environment, file-revision, and settings range checks. Revisions `0001` through `0004` applied cleanly to a fresh temporary SQLite database; PostgreSQL DDL generation includes the expected tables and checks. A PostgreSQL apply was not possible because Docker is unavailable and port 5432 has no listener.
- Backend compile gate and focused API tests passed (`3 passed`). All 26 documented routes were exercised through the running Uvicorn host in 31 HTTP probes against revision `0004`. Expected policy `403`/`404` and provider-unconfigured `503` responses were clean; no `500` responses occurred.
- `services/web` uses a typed live API client with cookie-backed auth, Vite proxying (configurable with `VITE_API_PROXY_TARGET`), and live workspace, file, validation, chat-history, and settings requests. Production mock clients, mock data, and preview-state controls are absent from the active frontend source.
- The primary frontend production build passed. Oxlint completed with three non-blocking React effect warnings. Browser verification through Vite registered a fresh account (`POST /api/auth/register` -> `201`), created a workspace (`POST /api/workspaces` -> `201`), and rendered the live workspace row and quota (`GET /api/workspaces` -> `200`). The editor then fetched workspace files and preview state through the proxy (`200`).
- Local provider/hosting verification (2026-12-10): Ollama reported `qwen3.5:4b` available and an authenticated chat response persisted. A fresh approved preview completed with `Static HTML checks passed`, was served at a signed per-job `*.localhost:8091` URL, and rendered both HTML and CSS in Chromium. Darma's on-demand Ollama summary reported the worker result separately and included the actual host expiry. Deleting the workspace made the URL return 404; expired snapshots are cleared by the local host sweeper. Local signing settings are ignored in `.env.preview`; runner secrets remain in ignored `.env.validation-runner` and `workers/pipeline-worker/local.settings.json`. The `services/web` and `frontend/aether-web` clients reflect the approval flow; both frontend builds/tests passed. No cloud domain or Azure resource was changed.
- Local repair diagnostics (2026-12-10): Darma's repair plan dispatched Python AST and pytest checks to the network-disabled Docker sandbox and a Node build to the refreshed Node sandbox image. All checks passed in live disposable workspaces; results were recorded in the operator ledger and returned `mutationsExecuted: false`. Host execution is limited to Git status/diff and Docker status; Azure, browser, and all mutation tools are not executed through this local endpoint. The sandbox image is rebuilt when its source fingerprint changes.

## Follow-up Status (2026-12-10)

- [x] Recheck local preview host/links, validation sandbox, research API, repair orchestration, and vault access: 35 tests and 5 subtests passed. Two dependency deprecation warnings remain. These regression tests do not constitute a new live sandbox or browser end-to-end run.
- [x] Recheck companion frontend: 16 API-client tests and production build passed. Vite reports a non-blocking JavaScript chunk-size warning.
- [x] Recheck primary frontend: production build passed.
- [x] Recheck running API, controller, Functions worker, and both frontends: all five HTTP health/page probes returned 200. Health responses do not prove debugger attachment, authorization, or complete workflow behavior.
- [x] Update the companion charter with user-reported EIN receipt without opening the notice or recording identifiers. Organization formation and tax-exempt status remain unverified.
- [ ] Exercise actual VS Code debugger attachment and breakpoint stops. No debugger-control tool is available in this assistant session; listener or HTTP checks are not a substitute.
- [x] Define and test vault key persistence across independently initialized instances using `AETHER_JESTER_VAULT_KEY`; missing configuration fails closed. Tests use only an in-memory fixture key; no persistent key was generated or stored.
- [x] Implement `aether-vault-key` to generate and store both the Fernet encryption key and access token in the OS credential store, with passphrase-encrypted backup, restore, and verification. Unit tests cover both-secret recovery and mocked keyring behavior; this Windows host resolves to Credential Manager.
- [x] Operator live drill on Windows: initialize generated credentials and encrypted backup in ignored `.private-keys/jester-vault-drill.json`, verify the backup, restore with explicit replacement, then verify both restored credentials match. This was a same-profile test on C:, not separate-media recovery.
- [ ] Before storing important data, copy the encrypted backup to separate protected media with the passphrase stored separately, then restore and verify in a second test profile/device.
- [ ] Scope any digital-forensics/recovery capability before implementation: approved sources, preserved originals, read-only analysis, resource limits, and evidence provenance. No disk recovery, trap execution, or access-control bypass was performed.
- [ ] Resolve the deployment plan's origin-access, wildcard Access/DNS, persistent database, backup/restore, worker/runner, and cost-approval gates before requesting deployment approval. No cloud writes or public-access changes were made.
