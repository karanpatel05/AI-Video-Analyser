# Video Analyser web app: design plan

## Why
A portfolio piece. A recruiter or developer gives it about a minute, so it has to look
distinctive at once and show real results without a wait.

## Goals
- Paste a YouTube link, watch progress, read the results and ask questions.
- Every key moment and answer links to the second of the video it came from.
- Ready-made examples open instantly.

## Not included
- Accounts, a history page and public hosting. A public version would spend the owner's
  Claude credit, so it needs limits first.

## Approaches considered
1. Styled Streamlit: quickest, but still looks like Streamlit.
2. **Custom page with a FastAPI backend (chosen):** full control of the design, with Python at the centre.
3. React with a Python backend: best for frontend roles, but two apps to run and host.

## Screens
The sound wave is the one memorable element, and it is drawn from the video's real audio.
- **Home:** headline, link box and examples. The wave previews the example being pointed at.
- **Progress:** the wave draws itself as the video is transcribed, above five steps.
- **Failure:** says what went wrong and offers "Try again" or "Use another link".
- **Results:** video, wave, key moments, question panel, full summary and transcript.

Colours: plum `#241338`, lilac `#d9c8f5`, near-white `#f4eefc`, apricot `#ffb27d` (key facts),
mint `#8fe0c4` (action items), rose `#ff8fb1` (questions). Typeface: Bricolage Grotesque.

## How it works
1. Only the video ID is taken from the link, so other sites and playlists can't be opened.
2. Audio is transcribed one minute at a time, keeping Whisper's timestamps. Speech in other
   languages is translated to English.
3. Claude writes the summary, then picks key moments by line number. The server looks up the
   time and quote, so timestamps can't be invented.
4. Each video is saved in `data/<video id>.json` and has its own search index, which is
   rebuilt from that file if it is missing.
5. One video is analysed at a time. The page polls for progress, so a refresh is safe.

The command-line version (`main.py`) keeps working as before.
