"""Modelos de entrada/salida de la API."""
from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class Angle(str, Enum):
    panas = "panas"
    cotidiano = "cotidiano"
    absurdo = "absurdo"
    negro = "negro"
    shitpost = "shitpost"


class Tone(str, Enum):
    mixto = "mixto"          # 2 de panas, cotidiano y absurdo
    panas = "panas"
    cotidiano = "cotidiano"
    absurdo = "absurdo"
    negro = "negro"
    shitpost = "shitpost"
    caotico = "caotico"      # 2 de absurdo, negro y shitpost


class VideoUploaded(BaseModel):
    video_id: str
    video_url: str
    duration_s: float
    frame_urls: list[str]


class CaptionRequest(BaseModel):
    tone: Tone = Tone.mixto
    extra_context: str | None = Field(
        default=None, max_length=300, description="Pista opcional del usuario (ej. 'es mi perro')."
    )


class Caption(BaseModel):
    id: int
    angle: Angle
    text: str


class CaptionResponse(BaseModel):
    video_id: str
    tone: Tone
    model: str  # modelo que generó las captions (puede ser el de respaldo)
    scene_summary: str
    captions: list[Caption]


class ToneInfo(BaseModel):
    id: Tone
    label: str
    description: str


# ---------- Render (editor "Usar en video") ----------

class RenderLayerSpec(BaseModel):
    """Una capa del editor. start/end en segundos; None = desde el inicio / hasta el final.

    - type "png" (por defecto): llega rasterizada como PNG de W x H en el campo `layers`.
    - type "video": un video superpuesto ya subido (overlay_id). x/y = centro en px del lienzo,
      width/height = tamaño en px, rotation en grados (horario) y opacity 0-1. Se repite en
      bucle y empieza en `start`.
    """
    id: str = Field(max_length=64)
    type: Literal["png", "video"] = "png"
    start: float | None = Field(default=None, ge=0)
    end: float | None = Field(default=None, gt=0)
    overlay_id: str | None = Field(default=None, pattern=r"^[a-f0-9]{32}$")
    x: float | None = Field(default=None, ge=-20000, le=20000)
    y: float | None = Field(default=None, ge=-20000, le=20000)
    width: float | None = Field(default=None, ge=2, le=8000)
    height: float | None = Field(default=None, ge=2, le=8000)
    rotation: float = Field(default=0, ge=-3600, le=3600)
    opacity: float = Field(default=1, ge=0, le=1)

    @model_validator(mode="after")
    def _check(self) -> "RenderLayerSpec":
        if self.start is not None and self.end is not None and self.start >= self.end:
            raise ValueError("start debe ser menor que end")
        if self.type == "video" and None in (self.overlay_id, self.x, self.y, self.width, self.height):
            raise ValueError("una capa de video necesita overlay_id, x, y, width y height")
        return self


class ProjectCreate(BaseModel):
    base: Literal["color"] = "color"
    duration_s: float = Field(default=5, ge=1, le=60)


class ProjectDuration(BaseModel):
    duration_s: float = Field(ge=1, le=60)


class ProjectCreated(BaseModel):
    video_id: str
    video_url: str
    duration_s: float
    base: Literal["color", "image"]


class OverlayUploaded(BaseModel):
    overlay_id: str
    duration_s: float
    width: int
    height: int


class VideoTransformSpec(BaseModel):
    """Centro del video en px del lienzo final y escala relativa al encaje "contain" en el lienzo."""
    x: float
    y: float
    scale: float = Field(default=1.0, ge=0.1, le=5.0)


class RenderSpec(BaseModel):
    format: Literal["9x16", "4x5", "1x1"]
    background: Literal["blur", "black", "white"] = "blur"
    video: VideoTransformSpec | None = None  # None = centrado y escala 1
    show_video: bool = True  # False = lienzo de color liso (proyecto "desde cero" sin clip ni imagen)
    layers: list[RenderLayerSpec] = Field(default_factory=list, max_length=20)
