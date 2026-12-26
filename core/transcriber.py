import whisper
import os
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "small")  # Default to 'base' if not set

_model = None
def load_model():
    global _model
    if _model is None:
        _model = whisper.load_model(WHISPER_MODEL)
    return _model

def transcribe_audio(audio_path: str, translate: bool = False) -> str:
    model = load_model()
    task = "translate" if translate else "transcribe"
    result = model.transcribe(audio_path,  task=task, fp16=False)  # Disable fp16 for better compatibility
    return result["text"]

def transcribe_audio_chunks(audio_chunks: list, translate: bool = False) -> str:
    """
    Transcribes a list of audio chunks and concatenates the results.

    Args:
        audio_chunks (list): A list of paths to the audio chunk files.
        translate (bool): Whether to translate the transcription. Default is False.

    Returns:
        str: The concatenated transcription of all audio chunks.
    """
    transcriptions = []
    for i, chunk in enumerate(audio_chunks, 1):
        print(f"Transcribing chunk {i}/{len(audio_chunks)}...")
        transcriptions.append(transcribe_audio(chunk, translate=translate))
    return " ".join(transcriptions)

