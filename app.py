from dotenv import load_dotenv
load_dotenv()  # must run before the project imports, which read .env settings

import logging
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import anthropic
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from yt_dlp.utils import DownloadError

from core.pipeline import NoSpeechError, analyse_video, load_video
from core.rag_engine import ask_video

# Shown on the home page once they have been analysed.
EXAMPLES = ["kNZuQDcD1k4", "89kFPcrSus8", "hgwdaU-K5wk"]

VIDEO_LINK = re.compile(
    r"^(?:https?://)?(?:www\.|m\.|music\.)?"
    r"(?:youtube\.com/(?:watch\?(?:[^#\s]*&)?v=|shorts/|live/|embed/)|youtu\.be/)([\w-]{11})(?![\w-])",
    re.ASCII,
)
VIDEO_ID = re.compile(r"[\w-]{11}", re.ASCII)

log = logging.getLogger("uvicorn.error")
app = FastAPI(title="Video Analyser")
worker = ThreadPoolExecutor(max_workers=1)  # transcribing uses the whole CPU, so one video at a time
jobs: dict[str, dict] = {}
lock = threading.Lock()


class Cancelled(Exception):
    pass


class VideoLink(BaseModel):
    url: str = Field(max_length=500)


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=300)


def explain(error: Exception) -> tuple[str, str]:
    """Turns an error into a heading and advice for the page."""
    if isinstance(error, DownloadError):
        if "403" in str(error):
            return "YouTube blocked this download", "This happens with some videos, and trying again often works. If it doesn’t, try a different video."
        return "This video can’t be opened", "It may be private, removed, age-restricted or still live. Check the link or try a different video."
    if isinstance(error, NoSpeechError):
        return "No speech found", "This app works from what people say, so choose a video with talking in it."
    if isinstance(error, anthropic.AuthenticationError) or "ANTHROPIC_API_KEY" in str(error):
        return "Claude needs a working API key", "Check ANTHROPIC_API_KEY in the .env file, then restart the app."
    if isinstance(error, anthropic.RateLimitError):
        return "Claude is busy", "Too many requests were sent. Wait a minute, then try again."
    if isinstance(error, anthropic.APIError):
        return "Claude couldn’t finish", "Check your internet connection and Claude credit, then try again."
    return "Something went wrong", "Try again. If it keeps happening, the terminal shows the details."


def run_job(video_id: str) -> None:
    with lock:
        job = jobs.get(video_id)
        if not job or job["status"] != "waiting":
            return  # cancelled before it started
        job["status"] = "working"

    def report(step, fraction, **details):
        with lock:
            if job["cancelled"]:
                raise Cancelled()
            job.update(status="working", step=step, fraction=fraction, **details)

    try:
        analyse_video(video_id, report)
        with lock:
            jobs.pop(video_id, None)
    except Cancelled:
        with lock:
            jobs.pop(video_id, None)
    except Exception as error:
        log.exception("Could not analyse %s", video_id)
        heading, advice = explain(error)
        with lock:
            job.update(status="failed", heading=heading, advice=advice)


def check_id(video_id: str) -> None:
    if not VIDEO_ID.fullmatch(video_id):
        raise HTTPException(404, "There is no video here.")


@app.get("/api/examples")
def examples():
    videos = [v for v in map(load_video, EXAMPLES) if v]
    return [{k: v[k] for k in ("id", "title", "questions", "duration", "wave", "moments")} for v in videos]


@app.post("/api/videos")
def add_video(link: VideoLink):
    match = VIDEO_LINK.match(link.url.strip())
    if not match:
        raise HTTPException(422, "That isn’t a YouTube video link. It should look like youtube.com/watch?v=…")
    video_id = match.group(1)
    if not load_video(video_id):
        with lock:
            job = jobs.get(video_id)
            if job and job["cancelled"]:
                raise HTTPException(409, "This video is still being cancelled. Try again in a few seconds.")
            if not job or job["status"] == "failed":
                jobs[video_id] = {"status": "waiting", "step": 0, "fraction": 0, "cancelled": False}
                worker.submit(run_job, video_id)
    return {"id": video_id}


@app.get("/api/videos/{video_id}")
def get_video(video_id: str):
    check_id(video_id)
    with lock:
        job = dict(jobs[video_id]) if video_id in jobs else None
    if job:
        return job
    video = load_video(video_id)
    if not video:
        raise HTTPException(404, "This video hasn’t been analysed yet.")
    return {"status": "ready", "video": video}


@app.post("/api/videos/{video_id}/cancel")
def cancel(video_id: str):
    with lock:
        job = jobs.get(video_id)
        if job and job["status"] == "waiting":
            jobs.pop(video_id)
        elif job:
            job["cancelled"] = True
    return {}


@app.post("/api/videos/{video_id}/ask")
def ask(video_id: str, body: Question):
    check_id(video_id)
    video = load_video(video_id)
    if not video:
        raise HTTPException(404, "This video hasn’t been analysed yet.")
    try:
        return ask_video(video, body.question.strip())
    except Exception as error:
        log.exception("Could not answer a question about %s", video_id)
        heading, advice = explain(error)
        raise HTTPException(502, f"{heading}. {advice}")


app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
