from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .models.models import (
    ChatRequest,
    ChatResponse,
    DeploymentApprovalRequest,
    DeploymentApprovalResponse,
    FileEntry,
    PreviewRequest,
    PreviewResponse,
    PushRequest,
    PushResponse,
    SaveFileRequest,
    ValidationRun,
    ValidationRunRequest,
    Workspace,
    WorkspaceCreated,
    WorkspaceCreateRequest,
    WorkspaceDeleteResponse,
)
from .models.models import (
    ErrorBody as ErrorBody,
)
from .services import get_services

app = FastAPI(title="Aether System API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

workspaces: dict[str, Workspace] = {}


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"error": {"code": "VALIDATION_ERROR", "message": "Request validation failed.", "details": {"errors": exc.errors()}}},
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    code = "NOT_FOUND" if exc.status_code == 404 else "FORBIDDEN" if exc.status_code == 403 else "HTTP_ERROR"
    return JSONResponse(status_code=exc.status_code, content={"error": {"code": code, "message": str(exc.detail)}})


@app.get("/api/health")
async def health() -> dict[str, object]:
    services = get_services()
    service_health = await services.workspace_store.health()
    status = 200 if service_health else 503
    from starlette.responses import JSONResponse as StarletteJSONResponse
    return StarletteJSONResponse(status_code=status, content={"status": "ok" if service_health else "degraded", "services": {"workspaceStore": service_health}})


@app.post("/api/workspaces", status_code=201, response_model=WorkspaceCreated)
async def create_workspace(payload: WorkspaceCreateRequest) -> WorkspaceCreated:
    workspace_id = str(uuid4())
    workspaces[workspace_id] = Workspace(workspaceId=workspace_id, status="Running", resources={"repository": payload.repository, "branch": payload.branch, "runtime": payload.runtime}, retention="24 hours")
    return WorkspaceCreated(workspaceId=workspace_id)


@app.get("/api/workspaces/{workspace_id}", response_model=Workspace)
async def get_workspace(workspace_id: str) -> Workspace:
    workspace = workspaces.get(workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found.")
    return workspace


@app.post("/api/workspaces/{workspace_id}/suspend", response_model=Workspace)
async def suspend_workspace(workspace_id: str) -> Workspace:
    workspace = workspaces.get(workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found.")
    workspace.status = "Suspended"
    return workspace


@app.delete("/api/workspaces/{workspace_id}", response_model=WorkspaceDeleteResponse)
async def delete_workspace(workspace_id: str) -> WorkspaceDeleteResponse:
    workspace = workspaces.pop(workspace_id, None)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found.")
    return WorkspaceDeleteResponse(workspaceId=workspace_id, deleted=True)


@app.get("/api/files", response_model=FileEntry)
async def list_files(workspaceId: str) -> FileEntry:
    if workspaceId not in workspaces:
        raise HTTPException(status_code=404, detail="Workspace not found.")
    return FileEntry(path="/", entries=[{"path": "src/aether_engine/master_desktop.py", "type": "file"}, {"path": "frontend/aether_client.js", "type": "file"}])


@app.put("/api/files/{path:path}")
async def save_file(path: str, payload: SaveFileRequest) -> dict[str, object]:
    if not payload.content:
        raise HTTPException(status_code=422, detail="File content is required.")
    return {"path": path, "revision": str(uuid4())}


@app.post("/api/validation-runs", status_code=202, response_model=ValidationRun)
async def start_validation(payload: ValidationRunRequest) -> ValidationRun:
    if payload.workspaceId not in workspaces:
        raise HTTPException(status_code=404, detail="Workspace not found.")
    return ValidationRun(runId=str(uuid4()), status="Queued")


@app.post("/api/branches/{branch_name}/push", status_code=202, response_model=PushResponse)
async def push_branch(branch_name: str, payload: PushRequest) -> PushResponse:
    if payload.protectedBranch:
        raise HTTPException(status_code=403, detail="Protected branches require explicit policy approval.")
    return PushResponse(pushId=str(uuid4()), status="Queued")


@app.post("/api/chat/messages", response_model=ChatResponse)
async def chat(payload: ChatRequest) -> ChatResponse:
    if payload.workspaceId not in workspaces:
        raise HTTPException(status_code=404, detail="Workspace not found.")
    content = f"Aether {payload.languageMode} response prepared for: {payload.message}"
    return ChatResponse(streamId=str(uuid4()), content=content)


@app.post("/api/preview/jobs", status_code=202, response_model=PreviewResponse)
async def preview(payload: PreviewRequest) -> PreviewResponse:
    if payload.workspaceId not in workspaces:
        raise HTTPException(status_code=404, detail="Workspace not found.")
    preview_id = str(uuid4())
    expires = datetime.now(timezone.utc) + timedelta(minutes=30)
    return PreviewResponse(previewId=preview_id, url=f"http://localhost:4280/previews/{preview_id}", expiresAt=expires.isoformat())


@app.post("/api/deployments/approve", response_model=DeploymentApprovalResponse)
async def approve_deployment(payload: DeploymentApprovalRequest) -> DeploymentApprovalResponse:
    if payload.environment == "production":
        raise HTTPException(status_code=403, detail="Production deployments require a protected-environment approval workflow.")
    return DeploymentApprovalResponse(deploymentId=payload.deploymentId, status="Approved")
