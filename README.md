# Video Analyser

**Skip to the part that matters.** Paste a YouTube link and get a summary, the key moments and answers to your questions, each linked to the second of the video it came from.

![Home page with a link box, a sound wave and three example videos](docs/home.png)

## What it does

- **Finds the key moments.** Facts, action items and questions are marked on the video's sound wave. Click one to play the video from there.
- **Answers questions about the video.** Answers link to the moment they came from, and the app says so when the video doesn't cover something.
- **Summarises the whole video**, with a transcript you can click through.
- **Works across languages.** Speech in other languages is translated to English. The jalebi example below was recorded in Hindi.
- **Shows its progress.** The sound wave draws itself as the video is transcribed.

![Results page with the video, its sound wave, key moments and a question panel](docs/results.png)

## How it works

```mermaid
flowchart LR
    A[YouTube link] --> B[Audio<br>yt-dlp, FFmpeg]
    B --> C[Timed transcript<br>Whisper]
    C --> D[Summary and moments<br>Claude]
    C --> E[Search index<br>Chroma]
    D --> F[Web page]
    E --> G[Answers<br>Claude] --> F
```

Some choices worth explaining:

- **Claude doesn't write the timestamps.** It picks numbered transcript lines, and the server looks up the time and quote for each one. A link can't point to a time that Claude made up.
- **Transcription runs on your own computer.** Only the transcript text and the video's title are sent to Claude, not the audio.
- **Each video has its own search index**, so answers never mix two videos. A missing index is rebuilt from the saved results.
- **Failures are expected.** YouTube sometimes refuses a download, so the app retries, then explains the problem in plain words.

**Built with:** Python, FastAPI, LangChain, Claude Sonnet 5.6, Whisper, Chroma, and plain HTML, CSS and JavaScript.

## Run it yourself

You need Python 3.11 or newer, [uv](https://docs.astral.sh/uv/), [FFmpeg](https://ffmpeg.org/), [Node.js](https://nodejs.org/) (yt-dlp uses it to read YouTube pages) and a [Claude API key](https://platform.claude.com).

```bash
git clone https://github.com/karanpatel05/AI-Video-Analyser.git
cd AI-Video-Analyser
uv venv
uv pip install -r requirements.txt
```

Create a file called `.env` in the project folder:

```
ANTHROPIC_API_KEY=your-key-here
WHISPER_MODEL=small
```

Start the app, then open <http://127.0.0.1:8000>:

```bash
uv run --no-project app.py
```

The three examples open straight away. Your first new video takes longer, because Whisper downloads its speech model (about 460 MB). After that, a 10-minute video took just over two minutes on a Mac.

There is also a command-line version: `uv run --no-project main.py`.

## Project structure

| Path | What it does |
|---|---|
| `app.py` | Web server, job queue and error messages |
| `core/pipeline.py` | Runs every step for one video |
| `core/transcriber.py` | Speech to timed text with Whisper |
| `core/summarize.py`, `core/extractor.py` | Summary and key moments with Claude |
| `core/vectore_store.py`, `core/rag_engine.py` | Search index and question answering |
| `utils/audio_processor.py` | Audio download, conversion and sound wave |
| `static/` | The web page |
| `data/` | Saved results, including the examples |

The [design plan](docs/design-plan.md) covers the reasoning behind the design.

## Limitations

- Transcripts are automatic, so expect some wrong words. Times in translated videos can be a few seconds off.
- Videos are analysed one at a time.
- It's built to run on your own computer. A public version would need limits on use, because every analysis and question costs Claude credit.
