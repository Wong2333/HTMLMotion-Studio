"""ffmpeg command construction for frame-pipe encoding."""
from __future__ import annotations

from pathlib import Path

VIDEO_FILTER = (
    "scale=in_color_matrix=bt601:out_color_matrix=bt709:in_range=pc:out_range=tv,"
    "format=yuv420p"
)
X264_PRESETS = ["ultrafast", "superfast", "veryfast", "faster", "fast", "medium", "slow", "slower", "veryslow"]


def build_ffmpeg_command(
    ffmpeg: str,
    out_path: str | Path,
    *,
    fps: int,
    duration: float,
    audio_path: str | Path | None = None,
    audio_start: float = 0.0,
    crf: float = 18,
    preset: str = "medium",
    title: str | None = None,
    artist: str | None = None,
    comment: str | None = None,
) -> list[str]:
    """Read JPEG frames as an image2pipe stream and write an MP4.

    If *audio_path* is None a silent video is produced. The output duration is
    forced to *duration*, matching the number of frames the exporter sends.
    """
    cmd: list[str] = [
        ffmpeg, "-hide_banner", "-loglevel", "warning", "-stats", "-y",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(int(fps)), "-i", "-",
    ]
    if audio_path is not None:
        if audio_start and audio_start > 0:
            cmd += ["-ss", f"{audio_start:.6f}"]
        cmd += ["-i", str(audio_path)]
    cmd += ["-map", "0:v:0"]
    if audio_path is not None:
        cmd += ["-map", "1:a:0"]
    cmd += [
        "-vf", VIDEO_FILTER,
        "-c:v", "libx264", "-preset", str(preset), "-crf", str(crf),
        "-profile:v", "high", "-level", "4.1", "-r", str(int(fps)), "-g", str(int(fps) * 2),
        "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
    ]
    if audio_path is not None:
        cmd += ["-c:a", "aac", "-b:a", "256k", "-ar", "44100", "-ac", "2"]
    else:
        cmd += ["-an"]
    cmd += [
        "-t", f"{duration:.6f}", "-movflags", "+faststart",
    ]
    if title:
        cmd += ["-metadata", f"title={title}"]
    if artist:
        cmd += ["-metadata", f"artist={artist}"]
    if comment:
        cmd += ["-metadata", f"comment={comment}"]
    cmd.append(str(out_path))
    return cmd
