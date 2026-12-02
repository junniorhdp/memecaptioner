"""Proyectos "desde cero": el video base que da duración y fondo al editor.

El editor siempre trabaja sobre un video principal. Para un proyecto en blanco se genera uno:
  - "color": un video mínimo de relleno (el color real lo pone el render con background
    black/white y show_video=false); solo aporta la duración.
  - "image": la imagen del usuario convertida en un video fijo de la duración pedida, que el
    editor mueve y escala igual que un clip.
Un clip del usuario no necesita nada de esto: se sube por /api/videos como siempre.
"""
from __future__ import annotations

import asyncio
from pathlib import Path

from app.config import settings
from app.services.video import VideoError, _run

MIN_DURATION_S = 1.0
MAX_DURATION_S = 60.0
MAX_IMAGE_SIDE = 1920
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif")

_ENCODE = ["-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart"]


def check_duration(duration_s: float) -> float:
    if not (MIN_DURATION_S <= duration_s <= MAX_DURATION_S):
        raise VideoError(f"La duración debe estar entre {MIN_DURATION_S:.0f} y {MAX_DURATION_S:.0f} segundos.")
    return round(duration_s, 2)


def make_color_base(dest: Path, duration_s: float) -> None:
    """Video negro pequeño y sin audio: en el render no se dibuja, solo marca la duración."""
    _run([
        settings.ffmpeg_bin, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
        "-f", "lavfi", "-i", f"color=c=black:s=320x320:r=30:d={duration_s:.2f}",
        *_ENCODE, "-tune", "stillimage", str(dest),
    ])


def make_image_base(image: Path, dest: Path, duration_s: float) -> None:
    """Imagen fija → video de la duración pedida, con lados pares y como máximo 1920 px."""
    fit = (
        f"scale=w='min({MAX_IMAGE_SIDE},iw)':h='min({MAX_IMAGE_SIDE},ih)':force_original_aspect_ratio=decrease,"
        "scale=trunc(iw/2)*2:trunc(ih/2)*2,setsar=1,format=yuv420p"
    )
    _run([
        settings.ffmpeg_bin, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
        "-loop", "1", "-i", str(image), "-t", f"{duration_s:.2f}", "-vf", fit,
        *_ENCODE, "-tune", "stillimage", "-crf", "18", str(dest),
    ], timeout=120)


async def build_base(kind: str, dest: Path, duration_s: float, image: Path | None = None) -> None:
    """Genera (o regenera) el video base en un hilo para no bloquear el event loop."""
    if kind == "color":
        await asyncio.to_thread(make_color_base, dest, duration_s)
    elif kind == "image" and image is not None:
        await asyncio.to_thread(make_image_base, image, dest, duration_s)
    else:
        raise VideoError("Tipo de proyecto no válido.")
    if not dest.exists() or dest.stat().st_size == 0:
        raise VideoError("No se pudo generar el video base del proyecto.")
