# Azure Debug Plan

> This plan is the source of truth for generating the
> VS Code debug setup in this workspace.
>
> **Status:** Implemented
> **Execution Mode:** Auto
> **Created:** 2026-12-03
> **Last Updated:** 2026-12-13

## Prerequisites

| Tool / Extension | Category | Service(s) | Installed | Version |
|------------------|----------|------------|-----------|---------|
| Python | Runtime | aether-api, workspace-controller, validation-runner | ✅ | 3.15.2 (`.venv`; project requires CPython >=3.11) |
| Python | Runtime | pipeline-worker | ✅ | 3.14.10 (`workers/pipeline-worker/.venv`; GA for Azure Functions v4) |
| pip | Package manager | aether-api, workspace-controller, validation-runner | ✅ | 26.3 (`.venv`, Python 3.15) |
| pip | Package manager | pipeline-worker | ✅ | 26.2.2 (`workers/pipeline-worker/.venv`, Python 3.14) |
| Node.js | Runtime | aether-web, web | ✅ | v24.22.3 |
| npm | Package manager | aether-web, web | ✅ | 11.19.1 |
| Azure Functions Core Tools | Runtime | pipeline-worker | ✅ | 4.17.0 |
| Docker | Container runtime | aether-api, pipeline-worker | ✅ | 29.10.1; engine responds |
| Docker Compose | Compose provider | aether-api, pipeline-worker | ✅ | v5.8.1 |
| Chrome | Browser | aether-web, web | ✅ | 158.0.8127.109 |
| ms-azuretools.vscode-azurefunctions | VS Code extension | pipeline-worker | ✅ | 1.23.0 |
| ms-python.python | VS Code extension | aether-api, workspace-controller, pipeline-worker, validation-runner | ✅ | 2026.14.0-win32-x64 |
| ms-python.debugpy | VS Code extension | aether-api, workspace-controller, pipeline-worker, validation-runner | ✅ | 2026.6.0-win32-x64 |

> ℹ️ The project plan mentions Camelot Desktop, but no runnable desktop service root exists in the workspace. The isolated validation runner is a separate FastAPI service and uses the workspace `.venv`.

> ℹ️ The project plan also lists a Camelot Desktop service, but no desktop/camelot service root exists in this workspace scan; no debug configuration is planned for it.

## Debug Configurations

| Generate | Debug Config Name | Service Label | Service Root | Project Type | Runtime | Version | Azure Dependencies |
|----------|--------------------|---------------|--------------|--------------|---------|---------|--------------------|
| [x] | Aether API (debug) | Aether API | ./src/aether_api | app-service | python | 3.15.2 | PostgreSQL, Azure Storage, Azure Cache for Redis (configured; no client use detected) |
| [x] | Workspace Controller (debug) | Workspace Controller | ./services/workspace-controller | app-service | python | 3.15.2 | — |
| [x] | Pipeline Worker (debug) | Pipeline Worker | ./workers/pipeline-worker | functions | python | 3.14.10 | Azure Storage |
| [x] | Validation Runner (debug) | Validation Runner | ./workers/isolated_validation_runner | app-service | python | 3.15.2 | — |
| [x] | Aether Web (debug) | Aether Web | ./frontend/aether-web | frontend-spa | node-ts | 24.22.3 | — |
| [x] | Web (debug) | Web | ./services/web | frontend-spa | node-ts | 24.22.3 | — |
| [x] | Debug All Services | Debug All Services | | *Compound Config* | | | |

<details>
<summary>Project Type Descriptions</summary>

| Project Type | Description |
|-------------|-------------|
| app-service | Python FastAPI HTTP application launched with Uvicorn |
| functions | Python v2 Azure Functions app with HTTP and queue triggers |
| frontend-spa | React single-page application served by Vite |

</details>

> ℹ️ **Proxy detected:** Web (`./services/web`) proxies `/api` to `127.0.0.1:8000` by default, which is the Aether API. Start the API before Web; `VITE_API_PROXY_TARGET` can override the target.
>
> ℹ️ **Proxy detected:** Aether Web (`./frontend/aether-web`) also proxies `/api` to `localhost:8000` by default; start the API first. The integration plan identifies `services/web` as primary and `frontend/aether-web` as a duplicate scaffold; both are included because both are independently runnable and can be unchecked if not needed.
>
> ℹ️ `.vscode/launch.json` and `.vscode/tasks.json` already contain user changes. Preserve and merge them; do not overwrite or replace existing entries. Existing launch configurations cover five services and the compound; the validation runner has a start task but no dedicated launch configuration. Its task is already a dependency of the Functions host, so avoid starting duplicate runner processes.

## Orchestrator

| Orchestrator | Container Runtime | Compose Command | Description |
|-------------|-------------------|-----------------|-------------|
| Docker Compose | Docker | `docker compose` | Docker engine and Compose v5.8.1 are available. Preserve and merge the existing `docker-compose.yml`; do not replace it. |

## Emulators

| Dependent Service | Emulator | Purpose |
|-------------------|----------|---------|
| Azure Storage | Azurite Container | API queue client and Functions host storage/triggers, including `preview-jobs` and `validation-runs`; existing Compose file exposes Blob/Queue/Table endpoints. |
| PostgreSQL | PostgreSQL Container | API database and Alembic migration target at `localhost:5432`; already declared in the existing Compose file. |
| Azure Cache for Redis | Redis Container | Optional configured `REDIS_URL` endpoint at `localhost:6379`; already declared in Compose, but no Redis client dependency/use was found. |

## Architecture Diagram

The Vite frontends proxy to the Aether API; the API uses PostgreSQL and Azure Queue Storage, while the Functions worker dispatches queue work through Azurite to the local validation runner.

```mermaid
graph LR
    WEB["Web SPA<br/>Vite"] -->|"/api proxy :8000"| API["Aether API<br/>FastAPI :8000"]
    AWEB["Aether Web SPA<br/>Vite"] -->|"/api proxy :8000"| API["Aether API<br/>FastAPI :8000"]
    CTRL["Workspace Controller<br/>FastAPI :8001"]
    API -->|"DATABASE_URL / psycopg"| PG[("PostgreSQL<br/>:5432")]
    API -->|"azure-storage-queue"| AZ["Azurite<br/>Blob :10000 / Queue :10001"]
    WORKER["Pipeline Worker<br/>Functions :7071"] -->|"queue triggers / host storage"| AZ
    WORKER -->|"local HTTP callbacks"| RUNNER["Validation Runner<br/>FastAPI :8090"]
    API -->|"optional configuration; no client detected"| REDIS["Redis<br/>:6379"]
```

## Migrations

Alembic is detected in `alembic.ini`, `src/aether_api/migrations/`, and the API requirements. The migration graph has head `0009_merge_operator_validation`; the existing `docker compose run --rm db-migrate` task completed successfully on 2026-12-13. No seed data is specified.

| Generate | Service | Migration Tool |
|----------|---------|---------------|
| [x] | Aether API | Alembic (`python -m alembic upgrade head`) |

## API Test Collections

| Generate | Service | Description |
|----------|---------|-------------|
| [x] | Aether API | <details><summary>HTTP Endpoints (70)</summary><br>GET /api/health<br>POST /api/auth/register<br>POST /api/auth/login<br>GET /api/session<br>POST /api/auth/logout<br>GET /api/reference-data<br>GET /api/workspaces<br>POST /api/workspaces<br>GET /api/workspaces/{workspace_id}<br>POST /api/workspaces/{workspace_id}/suspend<br>POST /api/workspaces/{workspace_id}/resume<br>DELETE /api/workspaces/{workspace_id}<br>GET /api/files<br>PUT /api/files/{path:path}<br>POST /api/validation-runs<br>GET /api/internal/validation-runs/{run_id}/claim<br>POST /api/internal/validation-runs/{run_id}/result<br>GET /api/validation-runs<br>GET /api/jobs<br>POST /api/jobs/{job_id}/approve<br>POST /api/branches/{branch_name}/push<br>GET /api/chat/messages<br>GET /api/chat/status<br>POST /api/chat/messages<br>POST /api/preview/jobs<br>GET /api/preview/approvals<br>POST /api/preview/approvals/{approval_id}/decision<br>POST /api/preview/approvals/{approval_id}/darma-summary<br>GET /api/internal/preview-jobs/{job_id}/snapshot<br>POST /api/internal/preview-jobs/{job_id}/result<br>GET /api/workspaces/{workspace_id}/preview<br>POST /api/deployments/approve<br>GET /api/settings<br>PUT /api/settings<br>GET /api/autopilot/models<br>POST /api/autopilot/verify<br>GET /api/workspaces/{workspace_id}/operator/brief<br>GET /api/workspaces/{workspace_id}/operator/ledger<br>POST /api/workspaces/{workspace_id}/operator/ledger<br>GET /api/operator/capabilities<br>POST /api/operator/command<br>POST /api/operator/tasks<br>POST /api/operator/problem-solving<br>GET /api/operator/root-cause<br>GET /api/operator/daily-review<br>GET /api/operator/proof<br>GET /api/operator/timeline<br>GET /api/operator/cross-workspace<br>POST /api/operator/corrections<br>GET /api/foundation/demo-security<br>GET /api/foundation/readiness<br>GET /api/local/device-inventory<br>GET /api/local/security-snapshot<br>GET /api/local/cleanup-preview<br>GET /api/wifi/status<br>POST /api/wifi/action-policy<br>GET /api/bluetooth/status<br>POST /api/bluetooth/action-policy<br>POST /api/operator/scout<br>POST /api/operator/observe<br>POST /api/operator/report<br>GET /api/operator/approval-matrix<br>POST /api/foundation/human-review<br>GET /api/foundation/status<br>GET /api/foundation/release<br>POST /api/foundation/consent<br>POST /api/operator/repair/plan<br>POST /api/operator/repair/execute<br>POST /api/operator/repair/patch<br>POST /api/autopilot/authorize-action</details> |
| [x] | Workspace Controller | <details><summary>HTTP Endpoints (4)</summary><br>GET /health<br>POST /workspaces/{workspace_id}/suspend<br>POST /workspaces/{workspace_id}/resume<br>DELETE /workspaces/{workspace_id}</details> |
| [x] | Pipeline Worker | <details><summary>HTTP Endpoints (1) and Triggers (2)</summary><br>GET /api/health<br>Queue trigger: `preview-jobs` (connection setting `STORAGE_CONNECTION_STRING`)<br>Queue trigger: `validation-runs` (connection setting `STORAGE_CONNECTION_STRING`)</details> |
| [x] | Validation Runner | <details><summary>HTTP Endpoints (3)</summary><br>GET /health<br>POST /validation<br>POST /preview</details> |

## Convenience Scripts

No existing registered convenience scripts for starting/stopping emulators were detected. Do not add scripts that are not already registered in a project script runner.

| Generate | Script | Registered In | Description |
|----------|--------|---------------|-------------|

⚠️ LIMITED SUPPORT: App Service Python project-type reference (`references/project-types/app-service.md`) is absent. Existing FastAPI startup/task configuration was preserved and completed with best-effort merging; no app-service-specific reference validation was available.

## Debug Configuration Checklist

Debug Configuration Checklist:
✅ Aether API (debug) — Uvicorn ready on 127.0.0.1:8000; GET /api/health returned 200
✅ Workspace Controller (debug) — Uvicorn ready on 127.0.0.1:8001; GET /health returned 200
✅ Pipeline Worker (debug) — Functions worker initialized after activating workers/pipeline-worker/.venv; GET /api/health returned 200
✅ Validation Runner (debug) — Uvicorn ready with debugpy on 127.0.0.1:8090; GET /health returned 200
✅ Aether Web (debug) — Vite ready on 127.0.0.1:5174; HTTP GET returned 200
✅ Web (debug) — Vite ready on 127.0.0.1:5173; HTTP GET returned 200
❌ Debug All Services — Terminal sequence reached all service HTTP endpoints, but the native VS Code compound task was not exposed to the task runner API, so provider-native duplicate-suppression and compound orchestration remain unverified

> ✅ Docker artifact validation — Docker Compose configuration parsed; Dockerfile.aether-api built successfully on python:3.15-slim; Alembic migration completed; containerized Aether API returned 200 on /api/health and workspace-controller returned 200 on /health.

> ✅ Final teardown — spawned API, controller, runner, Functions host, and Vite processes stopped; application/debug ports 8000, 8001, 8090, 7071, 5173, 5174, 9090, 9091, 9092, and 9093 released. Pre-existing Docker Compose PostgreSQL, Redis, and Azurite containers were left running and healthy.
