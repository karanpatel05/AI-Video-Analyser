from dotenv import load_dotenv
load_dotenv()  # must run before the core imports, which read .env settings

from utils.audio_processor import process_audio
from core.transcriber import transcribe_audio_chunks
from core.extractor import extract_action_items, extract_decisions,extract_questions
from core.summarize import summarize_transcript, generate_title

source = "https://www.youtube.com/watch?v=5rbdWqCZ2xw"  # Replace with your YouTube video URL

chunks = process_audio(source)
transcription = transcribe_audio_chunks(chunks, translate=False)

title = generate_title(transcription)
print(f"Generated Title: {title}")
summary = summarize_transcript(transcription)
print(f"Summary: {summary}")
action_items = extract_action_items(transcription)
print(f"Action Items: {action_items}")
decisions = extract_decisions(transcription)
print(f"Decisions: {decisions}")     
questions = extract_questions(transcription)
print(f"Questions: {questions}")       
