"""Pydantic request and response DTOs for 3D mesh generation endpoints."""

from typing import Literal

from pydantic import BaseModel, Field


class GenerateMeshRequest(BaseModel):
    job_id: str = Field(min_length=1, max_length=128)
    mode: Literal["hf_space"] = "hf_space"
    model_name: Literal["triposr", "trellis"] = "triposr"
    hf_token: str | None = None


class GenerateMeshResponse(BaseModel):
    job_id: str
    mode: str
    model_name: str
    raw_mesh_url: str
    raw_mesh_format: str
    file_size_bytes: int
