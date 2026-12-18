from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ErrorBody(BaseModel):
    code: str
    message: str
    details: dict[str, object] | None = None


class ErrorResponse(BaseModel):
    error: ErrorBody


class WorkspaceCreateRequest(BaseModel):
    repository: str = Field(min_length=1, max_length=500)
    branch: str = Field(min_length=1, max_length=200)
    runtime: Literal["TypeScript 24", "Python 3.15"]


class Workspace(BaseModel):
    workspaceId: str
    status: Literal["Running", "Suspended", "Deleting"]
    resources: dict[str, object] | None = None
    retention: str | None = None


class WorkspaceCreated(BaseModel):
    workspaceId: str
    status: Literal["Running"] = "Running"


class WorkspaceDeleteResponse(BaseModel):
    workspaceId: str
    deleted: bool


class FileEntry(BaseModel):
    path: str
    entries: list[dict[str, object]]


class SaveFileRequest(BaseModel):
    content: str
    expectedRevision: str


class ValidationRunRequest(BaseModel):
    workspaceId: str
    commit: str
    checks: list[str] = Field(default_factory=list, max_length=20)


class ValidationRun(BaseModel):
    runId: str
    status: Literal["Queued", "Running", "Completed", "Failed"]


class PushRequest(BaseModel):
    workspaceId: str
    commit: str
    protectedBranch: bool


class PushResponse(BaseModel):
    pushId: str
    status: Literal["Queued", "Approved", "Rejected"]


class ChatRequest(BaseModel):
    workspaceId: str
    message: str = Field(min_length=1, max_length=12000)
    languageMode: Literal["English", "Latin", "Egyptian transliteration"]


class ChatResponse(BaseModel):
    streamId: str
    status: Literal["Streaming"] = "Streaming"
    content: str


class PreviewRequest(BaseModel):
    workspaceId: str
    commit: str


class PreviewResponse(BaseModel):
    previewId: str
    url: str
    expiresAt: str


class DeploymentApprovalRequest(BaseModel):
    deploymentId: str
    environment: Literal["development", "staging", "production"]


class DeploymentApprovalResponse(BaseModel):
    deploymentId: str
    status: Literal["Approved", "Rejected"]
