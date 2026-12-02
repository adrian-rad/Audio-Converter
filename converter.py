from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

SUPPORTED_FORMATS = {
    "wav": {"extension": ".wav", "codec": "pcm_s16le", "label": "WAV"},
    "mp3": {"extension": ".mp3", "codec": "libmp3lame", "label": "MP3"},
    "flac": {"extension": ".flac", "codec": "flac", "label": "FLAC"},
    "ogg": {"extension": ".ogg", "codec": "libvorbis", "label": "OGG"},
    "aac": {"extension": ".aac", "codec": "aac", "label": "AAC"},
    "m4a": {"extension": ".m4a", "codec": "aac", "label": "M4A"},
}

AUDIO_QUALITY_PRESETS = {
    "low": {"label": "Low (128 kbps)", "bitrate": "128k"},
    "medium": {"label": "Medium (192 kbps)", "bitrate": "192k"},
    "high": {"label": "High (320 kbps)", "bitrate": "320k"},
    "lossless": {"label": "Lossless", "bitrate": None},
}

SAMPLE_RATES = [8000, 11025, 16000, 22050, 32000, 44100, 48000, 96000]

FORMAT_LIMITS = {
    "wav": {
        "qualities": ["low", "medium", "high", "lossless"],
        "sample_rates": SAMPLE_RATES,
    },
    "mp3": {
        "qualities": ["low", "medium", "high"],
        "sample_rates": [8000, 11025, 16000, 22050, 32000, 44100, 48000],
    },
    "flac": {
        "qualities": ["lossless"],
        "sample_rates": SAMPLE_RATES,
    },
    "ogg": {
        "qualities": ["low", "medium", "high"],
        "sample_rates": [8000, 11025, 16000, 22050, 32000, 44100, 48000],
    },
    "aac": {
        "qualities": ["low", "medium", "high"],
        "sample_rates": [8000, 11025, 16000, 22050, 32000, 44100, 48000],
    },
    "m4a": {
        "qualities": ["low", "medium", "high"],
        "sample_rates": [8000, 11025, 16000, 22050, 32000, 44100, 48000],
    },
}


def get_allowed_qualities(target_format: str | None = None) -> list[str]:
    if target_format is None:
        return list(AUDIO_QUALITY_PRESETS)
    format_key = (target_format or "").lower()
    return FORMAT_LIMITS.get(format_key, {"qualities": list(AUDIO_QUALITY_PRESETS)} )["qualities"]


def get_allowed_sample_rates(target_format: str | None = None) -> list[int]:
    if target_format is None:
        return SAMPLE_RATES
    format_key = (target_format or "").lower()
    return FORMAT_LIMITS.get(format_key, {"sample_rates": SAMPLE_RATES})["sample_rates"]


def normalize_quality(quality: str, target_format: str | None = None) -> str:
    quality_key = (quality or "medium").strip().lower()
    if quality_key not in AUDIO_QUALITY_PRESETS:
        raise ValueError(f"Unsupported quality setting: {quality}. Allowed values: {list(AUDIO_QUALITY_PRESETS)}")

    allowed = get_allowed_qualities(target_format)
    if target_format is not None and quality_key not in allowed:
        raise ValueError(
            f"Quality '{quality_key}' is not allowed for format '{target_format}'. Allowed values: {allowed}"
        )
    return quality_key


def normalize_sample_rate(sample_rate: int | str | None, target_format: str | None = None) -> int | None:
    if sample_rate is None:
        default_rate = 44100 if (target_format or "").lower() == "wav" else None
        if default_rate is None:
            return None
        return default_rate

    rate = int(str(sample_rate).strip())
    allowed_rates = get_allowed_sample_rates(target_format)
    if rate not in allowed_rates:
        raise ValueError(f"Unsupported sample rate: {sample_rate}. Allowed values for '{target_format or 'all'}': {allowed_rates}")
    return rate


def find_ffmpeg() -> str:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        return ffmpeg

    candidate_roots = [
        Path(r"C:\ffmpeg\bin"),
        Path(r"C:\Program Files\ffmpeg\bin"),
        Path(r"C:\Program Files (x86)\ffmpeg\bin"),
        Path.home() / "AppData" / "Local" / "Microsoft" / "WinGet" / "Packages",
    ]

    for base in candidate_roots:
        ffmpeg_path = base / "ffmpeg.exe"
        if ffmpeg_path.exists():
            return str(ffmpeg_path)

    win_get_packages = Path.home() / "AppData" / "Local" / "Microsoft" / "WinGet" / "Packages"
    if win_get_packages.exists():
        matches = list(win_get_packages.glob("**/ffmpeg.exe"))
        if matches:
            return str(matches[0])

    raise FileNotFoundError(
        "FFmpeg was not found. Install FFmpeg and ensure the 'ffmpeg' command is available on PATH."
    )


def get_output_path(input_path: str | Path, output_dir: str | Path, target_format: str) -> Path:
    source = Path(input_path)
    target = SUPPORTED_FORMATS[target_format.lower()]
    destination_dir = Path(output_dir)
    destination_dir.mkdir(parents=True, exist_ok=True)
    return destination_dir / f"{source.stem}{target['extension']}"


def convert_file(
    input_file: str | Path,
    output_dir: str | Path,
    target_format: str,
    quality: str = "medium",
    sample_rate: int | str | None = None,
) -> str:
    input_path = Path(input_file)
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    target_format = target_format.lower()
    if target_format not in SUPPORTED_FORMATS:
        raise ValueError(f"Unsupported target format: {target_format}")

    quality_key = normalize_quality(quality, target_format)
    effective_sample_rate = normalize_sample_rate(sample_rate, target_format)

    ffmpeg_executable = find_ffmpeg()
    output_path = get_output_path(input_path, output_dir, target_format)
    codec = SUPPORTED_FORMATS[target_format]["codec"]
    bitrate = AUDIO_QUALITY_PRESETS[quality_key]["bitrate"]

    command = [
        ffmpeg_executable,
        "-y",
        "-i",
        str(input_path),
        "-vn",
        "-c:a",
        codec,
    ]

    if bitrate and target_format in {"mp3", "ogg", "aac", "m4a"}:
        command.extend(["-b:a", bitrate])

    if effective_sample_rate is not None:
        command.extend(["-ar", str(effective_sample_rate)])

    command.append(str(output_path))

    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        error_message = result.stderr.strip() or result.stdout.strip() or "Conversion failed without output."
        raise RuntimeError(f"FFmpeg conversion failed: {error_message}")

    return str(output_path)


def convert_files(
    input_files: list[str],
    output_dir: str | Path,
    target_format: str,
    quality: str = "medium",
    sample_rate: int | str | None = None,
) -> list[str]:
    converted_files: list[str] = []
    for file_path in input_files:
        converted = convert_file(file_path, output_dir, target_format, quality=quality, sample_rate=sample_rate)
        converted_files.append(converted)
    return converted_files
