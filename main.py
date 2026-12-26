from dotenv import load_dotenv
load_dotenv()  # must run before the project imports, which read .env settings

from utils.audio_processor import process_audio
from core.summarize import summarize_transcript, generate_title
from core.extractor import extract_action_items, extract_decisions, extract_questions
from core.rag_engine import build_vector_store, ask_question,build_rag_chain
from core.transcriber import transcribe_audio_chunks

def run_pipeline(source :str, language : str = "english") -> dict:
    print("Starting AI video Assitant")

    chunks = process_audio(source)

    transcript = transcribe_audio_chunks(chunks)
    print(f"raw transcript  {transcript[:300]}")

    title = generate_title(transcript=transcript)

    summary = summarize_transcript(transcript=transcript)

    action_item = extract_action_items(transcript=transcript)
    decision = extract_decisions(transcript=transcript)
    questions = extract_questions(transcript=transcript)

    rag_chain = build_rag_chain(transcript)

    return {
        "title":title,
        "transcript":transcript,
        "Summary":summary,
        "action_items": action_item,
        "Key_decisions": decision,
        "Open Question": questions,
        "rag_chain": rag_chain,
    }

if __name__ == "__main__":

    source = input(" Enter youtube URL")
    result = run_pipeline(source, language="english")

    print(result["title"])
    print(result["Summary"])

    while True:
        question = input("\nAsk a question (or press Enter to quit): ")
        if not question:
            break
        ask_question(result["rag_chain"], question)