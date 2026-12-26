import yt_dlp 
from pydub import AudioSegment
import os

Download_directory = "downloads"
os.makedirs(Download_directory, exist_ok=True)

def download_audio_from_youtube(youtube_url :str)-> str:
    """
    Downloads audio from a YouTube video and saves it as a WAV file.

    Args:
        youtube_url (str): The URL of the YouTube video.

    Returns:
        str: The path to the downloaded MP3 file.
    """
    ydl_opts = {
        'js_runtimes': {'node': {}},
        'format': 'bestaudio/best',
        'outtmpl': os.path.join(Download_directory, '%(title)s.%(ext)s'),
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'wav',
            'preferredquality': '192',
        }],
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(youtube_url, download=True)
        audio_file =os.path.splitext(ydl.prepare_filename(info))[0] + ".wav"

    return audio_file

def convert_audio_to_wav(input_path: str)->str:
    """
    Converts an audio file to WAV format.

    Args:
        input_file (str): The path to the input audio file.
    Returns:
        str: The path to the output WAV file.
    """
    output_path=os.path.splitext(input_path)[0] + "_converted.wav"
    audio = AudioSegment.from_file(input_path)
    audio = audio.set_channels(1).set_frame_rate(16000)  # Convert to mono and set frame rate
    audio.export(output_path, format="wav")
    return output_path


def chunk_audio(input_path: str, chunk_length_ms: int = 600000) -> list:
    """
    Splits an audio file into smaller chunks.

    Args:
        input_file (str): The path to the input audio file.
        chunk_length_ms (int): The length of each chunk in milliseconds. Default is 60000 ms (1 minute).

    Returns:
        list: A list of paths to the chunked audio files.
    """
    audio = AudioSegment.from_file(input_path)
    chunks = []
    for i in range(0, len(audio), chunk_length_ms):
        chunk = audio[i:i + chunk_length_ms]
        chunk_filename = os.path.splitext(input_path)[0] + f"_chunk_{i // chunk_length_ms}.wav"
        chunk.export(chunk_filename, format="wav")
        chunks.append(chunk_filename)
    return chunks

def process_audio(youtube_url: str) -> list:
    """
    Downloads audio from a YouTube video, converts it to WAV format, and splits it into chunks.
    Args:
        youtube_url (str): The URL of the YouTube video.    
    Returns:
        list: A list of paths to the chunked audio files.
    """
    downloaded_audio_path = download_audio_from_youtube(youtube_url)
    wav_audio_path = convert_audio_to_wav(downloaded_audio_path)
    audio_chunks = chunk_audio(wav_audio_path)
    return audio_chunks 