"""Pydantic request and response DTOs for 3D mesh generation endpoints."""

from typing import Literal

from pydantic import BaseModel, Field


class GenerateMeshRequest(BaseModel):
    job_id: str = Field(min_length=1, max_length=128)
    mode: Literal["colab", "hf_space"] = "colab"
    model_name: Literal["triposr", "trellis"] = "triposr"
    custom_url: str | None = None
    hf_token: str | None = None
    mc_resolution: int = Field(default=256, ge=128, le=384)
    foreground_ratio: float = Field(default=0.85, ge=0.5, le=1.0)


class GenerateMeshResponse(BaseModel):
    job_id: str
    mode: str
    model_name: str
    raw_mesh_url: str
    raw_mesh_format: str
    file_size_bytes: int
