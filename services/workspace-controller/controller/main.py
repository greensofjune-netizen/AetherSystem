from __future__ import annotations

from fastapi import FastAPI, HTTPException

app = FastAPI(title="Aether Workspace Controller")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "healthy"}


@app.post("/workspaces/{workspace_id}/suspend")
async def suspend(workspace_id: str) -> dict[str, str]:
    if not workspace_id.strip():
        raise HTTPException(status_code=422, detail="A workspace ID is required.")
    return {"workspaceId": workspace_id, "status": "suspended"}


@app.post("/workspaces/{workspace_id}/resume")
async def resume(workspace_id: str) -> dict[str, str]:
    if not workspace_id.strip():
        raise HTTPException(status_code=422, detail="A workspace ID is required.")
    return {"workspaceId": workspace_id, "status": "running"}


@app.delete("/workspaces/{workspace_id}")
async def delete(workspace_id: str) -> dict[str, object]:
    if not workspace_id.strip():
        raise HTTPException(status_code=422, detail="A workspace ID is required.")
    return {"workspaceId": workspace_id, "deleted": True}
