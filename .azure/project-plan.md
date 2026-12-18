# Project Plan

**Status**: Integrated
**Created**: 2026-12-03
**Mode**: AUGMENT
**Execution Mode**: auto

---

## 1. Project Overview

**Goal**: Extend Aether System into an authenticated, bounded online IDE and chat platform with Git integration, isolated cloud workspaces, CI/preview jobs, and a cross-platform Camelot desktop companion. The project is designed so that every module is independently testable.

**App Type**: SPA + API

**API Login**: Yes

**Mode**: AUGMENT

**Deployment Plan**: No deployment plan found

---

## 2. Frontend - React

| Component | Technology |
|-----------|------------|
| **Language** | TypeScript |
| **Framework** | React + Vite |
| **Package Manager** | npm |
| **Test Runner** | vitest |
| **Mocking Library** | vi.mock |
| **Test Command** | npm test |

---

## 3. Backend - FastAPI

| Component | Technology |
|-----------|------------|
| **Language** | Python |
| **Runtime** | CPython |
| **Framework** | FastAPI |
| **Package Manager** | pip |
| **Test Runner** | pytest |
| **Mocking Library** | unittest.mock |
| **Test Command** | python -m pytest |
| **Orchestration** | docker-compose |

---

## 4. Workspace Controller - Custom controller on Azure Container Apps Jobs

| Component | Technology |
|-----------|------------|
| **Language** | Python |
| **Runtime** | CPython |
| **Framework** | Custom controller on Azure Container Apps Jobs |
| **Package Manager** | pip |
| **Test Runner** | pytest |
| **Mocking Library** | unittest.mock |
| **Test Command** | python -m pytest |
| **Orchestration** | docker-compose |

---

## 5. Pipeline Worker - Azure Functions

| Component | Technology |
|-----------|------------|
| **Language** | Python |
| **Runtime** | CPython |
| **Framework** | Azure Functions |
| **Package Manager** | pip |
| **Test Runner** | pytest |
| **Mocking Library** | unittest.mock |
| **Test Command** | python -m pytest |
| **Orchestration** | docker-compose |

---

## 6. Camelot Desktop - pywebview with a shared web UI

| Component | Technology |
|-----------|------------|
| **Language** | Python |
| **Runtime** | CPython |
| **Framework** | pywebview with a shared web UI |
| **Package Manager** | pip |
| **Test Runner** | pytest |
| **Mocking Library** | unittest.mock |
| **Test Command** | python -m pytest |

---

## 7. Services Required

| Azure Service | Role in App | Environment Variable | Default Value (Local) | Classification |
|---------------|------------|---------------------|----------------------|----------------|
| Azure Database for PostgreSQL | Persist users, workspaces, tasks, events, jobs, policy metadata, and audit records | DATABASE_URL | postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@localhost:5432/aether | Essential |
| Blob Storage | Store workspace snapshots, uploaded files, build artifacts, and private previews | STORAGE_CONNECTION_STRING | UseDevelopmentStorage=true | Essential |
| Queue Storage | Dispatch workspace lifecycle, CI/CD, cleanup, and preview jobs | STORAGE_CONNECTION_STRING | UseDevelopmentStorage=true | Essential |
| Azure Cache for Redis | Cache routing state, terminal and preview presence, throttling, and short-lived session state | REDIS_URL | redis://localhost:6379 | Enhancement |
| Azure Container Apps Jobs | Host isolated, quota-bounded, unprivileged workspace containers | CONTAINER_APP_JOB_ENDPOINT | http://localhost:4280 | Essential |
| Azure Functions | Run bounded queue-triggered validation and preview jobs | STORAGE_CONNECTION_STRING | UseDevelopmentStorage=true | Essential |
| Azure Container Registry | Store reviewed workspace, validation, and preview images | ACR_LOGIN_SERVER | localhost:5000 | Essential |
| Azure Key Vault | Hold secret references and policy-controlled deployment credentials | AZURE_KEY_VAULT_URL | http://localhost:8200 | Essential |
| Azure Monitor | Collect metrics, audit events, logs, alerts, recovery signals, and cost telemetry | AZURE_MONITOR_CONNECTION_STRING | UseLocalTelemetry=true | Enhancement |

---

## 8. Prerequisites

### Run

| Tool | Service(s) | Installed | Version |
|------|-----------|-----------|---------|
| Python | aether-api, workspace-controller, pipeline-worker, camelot-desktop | ✅ | 3.15.2 (target CPython >=3.11) |
| pip | aether-api, workspace-controller, pipeline-worker, camelot-desktop | ✅ | 26.2.2 |
| Node.js | aether-web | ✅ | v24.22.3 |
| npm | aether-web | ✅ | 11.19.1 |
| Azure Functions Core Tools | pipeline-worker | ❓ | Unconfirmed |

### Debug

| Tool | Service(s) | Installed | Version |
|------|-----------|-----------|---------|
| Docker | aether-api, workspace-controller, pipeline-worker | ❓ | Unconfirmed; Docker Desktop/engine reachability should be rechecked |
| Docker Compose | aether-api, workspace-controller, pipeline-worker | ❓ | Unconfirmed |
| Chrome | aether-web | ✅ | Installed; version unconfirmed |
| ms-azuretools.vscode-azurefunctions | pipeline-worker | ❓ | Unconfirmed |
| ms-python.python | aether-api, workspace-controller, pipeline-worker, camelot-desktop | ✅ | 2026.10.0-win32-x64 |
| ms-python.debugpy | aether-api, workspace-controller, pipeline-worker, camelot-desktop | ✅ | 2026.6.0-win32-x64 |

---

## 9. Design System & UI

**Component Library**: Fluent UI v9

**Style Direction**: A focused, technical IDE console with a quiet neutral workspace, precise cobalt accents, restrained status color, dense scannable panels, and compact 6–8px radii.

**Typography**: Segoe UI Variable

### Color Palette

| Token | Hex | Usage |
|-------|-----|-------|
| `primary` | `#2563EB` | Primary workspace actions, active IDE tabs, links, and selected repository controls |
| `accent` | `#0891B2` | Preview, terminal, language, and sync accents |
| `surface` | `#F4F7FB` | Application canvas and unobtrusive panel backgrounds |
| `text` | `#172033` | Editor labels, project names, chat text, and terminal metadata |
| `muted` | `#64748B` | Branch names, timestamps, inactive tabs, and secondary metadata |
| `border` | `#CBD5E1` | Panel dividers, input borders, code-editor rails, and table rules |

### Pages

| Page | Route | Purpose | Layout |
|------|-------|---------|--------|
| Workspaces | `/` | Create, resume, and govern isolated development workspaces | header, nav, sidebar, table, actions |
| Editor | `/workspace/:id/editor` | Browse files, edit code, run validation, and open previews | header, nav, sidebar, split(main|preview), actions |
| Chat | `/chat` | Stream grounded project chat and choose reviewed language modes | header, nav, sidebar, split(main|chat), form, actions |
| Jobs and Previews | `/jobs` | Review validation jobs, ephemeral previews, and approval gates | header, nav, table, card-list, actions |
| Settings | `/settings` | Manage Git integration, secrets, workspace quotas, and sync | header, nav, sidebar, form, actions |

### Sample Content

Workspaces — workspace:
| Workspace | Branch | Runtime | Activity | Status |
| Aether Website | main | TypeScript 24 | Edited 8 minutes ago | Running |
| Quantum Core | experiments/spike-grid | Python 3.15 | Validation passed 1 hour ago | Suspended |
| Language Bridge | review/dialect | Python 3.15 | 3 files changed | Running |

Editor — open file:
| File | Language | Diagnostic | State |
| src/aether_engine/master_desktop.py | Python | No diagnostics | Saved |
| frontend/aether_client.js | JavaScript | 1 accessibility warning | Modified |
| tests/test_master_matrix.py | Python | 12 tests passing | Ready |

Chat — conversation:
| Language Mode | Prompt | Response State | Review |
| English | Explain the Master Matrix event flow | Streaming | Not required |
| Latin | Summarize the ecology research notes | Reviewed phrasebook | Display safe |
| Egyptian transliteration | Format the historical phrase | Unsupported generated form | Fail closed |

Jobs and Previews — job:
| Job | Commit | Check | Preview | State |
| 8f2a1c | Build website | vitest, pytest | Preview 24 min remaining | Running |
| c31dd9 | Quantum bridge | browser smoke | Approval required | Blocked |
| 5aa82b | Language bridge | lint, unit | Preview expired | Completed |

Settings — field: GitHub OAuth — Status: Connected · Review policy — Destructive actions require approval · Workspace quota — 2 of 3 running · Retention — 24 hours

---

## 10. Project Structure

```
AetherSystem/
├── .azure/
│   └── project-plan.md
├── frontend/
│   └── aether-web/
│       ├── src/
│       ├── tests/
│       └── package.json
├── src/
│   ├── aether_engine/
│   └── aether_api/
│       ├── api/
│       ├── services/
│       ├── models/
│       └── tests/
├── workers/
│   └── pipeline-worker/
│       ├── function_app.py
│       └── tests/
├── services/
│   └── workspace-controller/
│       ├── controller/
│       ├── models/
│       └── tests/
├── desktop/
│   └── camelot/
│       ├── app/
│       └── tests/
├── docker-compose.yml
├── pyproject.toml
└── package.json
```

---

## 11. Route Definitions

| # | Method | Path | Description | Request Body | Response Body | Status Codes |
|---|--------|------|-------------|-------------|--------------|-------------|
| 1 | GET | `/api/health` | Health check for API and dependency status | — | `{ status, services }` | 200, 503 |
| 2 | POST | `/api/workspaces` | Create a quota-bounded workspace | `{ repository, branch, runtime }` | `{ workspaceId, status }` | 201, 422, 429 |
| 3 | GET | `/api/workspaces/{id}` | Get workspace status and audit metadata | — | `{ workspaceId, status, resources, retention }` | 200, 404 |
| 4 | POST | `/api/workspaces/{id}/suspend` | Suspend a running workspace | — | `{ workspaceId, status }` | 200, 403, 404 |
| 5 | DELETE | `/api/workspaces/{id}` | Delete workspace after confirmation | — | `{ workspaceId, deleted }` | 200, 403, 404 |
| 6 | GET | `/api/files` | List repository files in a workspace | — | `{ path, entries }` | 200, 403, 404 |
| 7 | PUT | `/api/files/{path}` | Save a bounded text-file edit | `{ content, expectedRevision }` | `{ path, revision }` | 200, 409, 422 |
| 8 | POST | `/api/validation-runs` | Start requested lint, test, or browser validation | `{ workspaceId, commit, checks }` | `{ runId, status }` | 202, 422, 429 |
| 9 | POST | `/api/branches/{name}/push` | Push only after explicit confirmation and policy checks | `{ workspaceId, commit, protectedBranch }` | `{ pushId, status }` | 202, 403, 422 |
| 10 | POST | `/api/chat/messages` | Stream a project chat response | `{ workspaceId, message, languageMode }` | `{ streamId, status, content }` | 200, 422, 503 |
| 11 | POST | `/api/preview/jobs` | Request an ephemeral private preview | `{ workspaceId, commit }` | `{ previewId, url, expiresAt }` | 202, 403, 429 |
| 12 | POST | `/api/deployments/approve` | Approve a protected-environment deployment | `{ deploymentId, environment }` | `{ deploymentId, status }` | 200, 403, 404 |

---

## 12. Next Steps

1. Run **azure-project-scaffold** to execute this plan
2. Run **azure-project-integrate** to wire the frontend to live data, smoke-test the backend, and create the migrations
3. Run **azure-debug-plan** → **azure-debug-generate** for Docker emulators and VS Code debugging
4. Run the **azure-deploy** agent when ready; it uses **azure-app-onboard** for architecture, cost estimation, IaC generation, provisioning, and health verification
