import json
import os
import tempfile
import time
from pathlib import Path

from yt_dlp.utils import DownloadError

from core.extractor import find_moments
from core.summarize import get_llm, summarize_video
from core.transcriber import transcribe_segments
from core.vectore_store import get_video_store
from utils.audio_processor import chunk_audio, convert_audio_to_wav, download_audio_from_youtube, get_wave

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CHUNK_SECONDS = 60  # short chunks, so the progress screen moves every minute of video


DOWNLOAD_TRIES = 4


class NoSpeechError(Exception):
    pass


def load_video(video_id: str) -> dict | None:
    """Returns a video that has already been analysed, or None."""
    path = DATA_DIR / f"{video_id}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def save_video(video: dict) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    path = DATA_DIR / f"{video['id']}.json"
    unfinished = path.with_suffix(".tmp")
    unfinished.write_text(json.dumps(video, ensure_ascii=False), encoding="utf-8")
    os.replace(unfinished, path)  # so a half-written file is never read


def analyse_video(video_id: str, report) -> dict:
    """
    Runs every step for one video and saves the result.

    Args:
        video_id (str): The YouTube video ID.
        report: Called as report(step, fraction, **details) to update the progress screen.
                It raises an exception to stop the work when the user cancels.
    """
    get_llm()  # stop now, not after the transcription, if the Claude key is missing

    with tempfile.TemporaryDirectory() as folder:  # deletes the audio afterwards
        report(0, 0)

        def on_download(status):
            total = status.get("total_bytes") or status.get("total_bytes_estimate")
            report(0, 0.8 * status.get("downloaded_bytes", 0) / total if total else 0)

        link = f"https://www.youtube.com/watch?v={video_id}"
        for attempt in range(1, DOWNLOAD_TRIES + 1):
            try:
                audio = download_audio_from_youtube(link, folder, on_download)
                break
            except DownloadError as error:
                # YouTube refuses some downloads at random, and asking again usually works.
                if "403" not in str(error) or attempt == DOWNLOAD_TRIES:
                    raise
                time.sleep(2 * attempt)
                report(0, 0)
        wav = convert_audio_to_wav(audio)
        duration, wave = get_wave(wav)
        chunks = chunk_audio(wav, CHUNK_SECONDS * 1000)
        title = Path(audio).stem
        report(1, 0, title=title, duration=duration, wave=wave)

        lines, translate = [], False
        for i, chunk in enumerate(chunks):
            found, language = transcribe_segments(chunk, i * CHUNK_SECONDS, translate)
            if not translate and found and language != "en" and not lines:
                translate = True  # the first speech isn't English, so translate the whole video
                found, _ = transcribe_segments(chunk, i * CHUNK_SECONDS, translate)
            lines += found
            report(1, (i + 1) / len(chunks), line=lines[-1] if lines else None)

    if not lines:
        raise NoSpeechError()

    report(2, 0)
    summary = summarize_video("\n".join(line["text"] for line in lines), title)
    report(3, 0)
    moments = find_moments(lines)
    report(4, 0)
    video = {
        "id": video_id, "duration": duration, "wave": wave, "translated": translate,
        **summary.model_dump(), "moments": moments, "lines": lines,
    }
    get_video_store(video, rebuild=True)
    report(4, 1)
    save_video(video)
    return video
