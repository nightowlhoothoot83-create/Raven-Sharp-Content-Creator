"""Timing helpers for the existing Book Creator slideshow pipeline."""
from pathlib import Path

READ_ALOUD_WORDS_PER_MINUTE = 120
PAGE_SETTLE_SECONDS = 1.25
MIN_PAGE_SECONDS = 4
MAX_PAGE_SECONDS = 20  # Existing compositor scene limit.


def estimate_page_duration(text: str | None) -> float:
    """Estimate time from page text; this is not audio alignment."""
    words = len(text.split()) if isinstance(text, str) else 0
    seconds = PAGE_SETTLE_SECONDS + words * 60 / READ_ALOUD_WORDS_PER_MINUTE
    return round(max(MIN_PAGE_SECONDS, min(MAX_PAGE_SECONDS, seconds)), 2)


def narration_mux_args(ffmpeg: str, video: Path, audio: Path, output: Path) -> list[str]:
    """Keep every frame of the rendered slideshow even if narration ends early."""
    return [
        ffmpeg, "-nostdin", "-y", "-i", str(video), "-i", str(audio),
        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
        "-af", "apad", "-c:a", "aac", "-b:a", "160k", "-shortest", str(output),
    ]
