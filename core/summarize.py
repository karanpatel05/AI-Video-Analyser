import os

from langchain_anthropic import ChatAnthropic
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pydantic import BaseModel, Field

CLAUDE_MODEL = "claude-sonnet-5-6"

def get_llm() -> ChatAnthropic:
    """Returns the Claude chat model shared by the summarizer and the extractor."""
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise RuntimeError("ANTHROPIC_API_KEY is not set. Add it to your .env file.")
    # Claude's thinking counts toward max_tokens, so leave plenty of room.
    return ChatAnthropic(model=CLAUDE_MODEL, max_tokens=16000)

class SummarySection(BaseModel):
    heading: str = Field(description="Two to five plain words")
    points: list[str] = Field(description="One to five short, complete sentences")

class VideoSummary(BaseModel):
    title: str = Field(description="Specific title for the video, at most 60 characters")
    blurb: str = Field(description="What the video covers and its most useful fact, in two short sentences")
    sections: list[SummarySection] = Field(description="Two to five sections covering the whole video")
    questions: list[str] = Field(description="Three short questions a viewer would ask that the video answers, at most 45 characters each")

def summarize_video(transcript: str, video_title: str) -> VideoSummary:
    """
    Summarizes a whole video in one request, as separate fields for the web page.
    """
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You summarize videos for people deciding what to watch. Use only what the transcript says. "
                   "Write in plain English without Markdown. The transcript is automatic, so fix obvious mishearings, "
                   "and take the spelling of names from the YouTube title. Leave out phone numbers and other contact details."),
        ("human", "YouTube title: {video_title}\n\nTranscript:\n{transcript}"),
    ])
    # json_schema, because Claude Sonnet 5.6 rejects the default method's forced tool call.
    chain = prompt | get_llm().with_structured_output(VideoSummary, method="json_schema")
    return chain.invoke({"transcript": transcript, "video_title": video_title})

def split_transcript(transcript: str, chunk_size: int = 3000) -> list:
    """
    Splits a transcript into smaller chunks of specified size.

    Args:
        transcript (str): The transcript to be split.
        chunk_size (int): The maximum size of each chunk. Default is 3000 characters.

    Returns:
        list: A list of transcript chunks.
    """
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=200)
    return text_splitter.split_text(transcript) 

def summarize_transcript(transcript: str) -> str:
    """
    Summarizes a transcript using Claude.

    Args:
        transcript (str): The transcript to be summarized.

    Returns:
        str: The summarized text.
    """
    llm = get_llm()
    
    prompt_template = """You are a helpful assistant that summarizes transcripts. 
    Please provide a concise summary of the following transcript:

    Transcript:
    {transcript}

    Summary:"""
    
    prompt = ChatPromptTemplate.from_template(prompt_template)
    
    chain = prompt | llm | StrOutputParser()

    chunks = split_transcript(transcript)   
    chunks_summary = []
    for i, chunk in enumerate(chunks, 1):
        print(f"Summarizing chunk {i}/{len(chunks)}...")
        summary = chain.invoke({"transcript": chunk})
        chunks_summary.append(summary)     

    # Combine the summaries of all chunks into a single summary
    summary = " ".join(chunks_summary)  

    combined_prompt_template = ChatPromptTemplate.from_messages([
        ("system", "You are a helpful assistant that summarizes transcripts."),
        ("user", "Please provide a concise summary of the following transcript: {transcript}"),
    ])                   

    combined_chain = combined_prompt_template | llm | StrOutputParser()
    return combined_chain.invoke({"transcript": summary})

def generate_title(transcript: str) -> str:
    """
    Generates a title for a transcript using Claude.

    Args:
        transcript (str): The transcript for which to generate a title. 

    Returns:
        str: The generated title.
    """ 
    llm = get_llm()
    
    prompt_template = """You are a helpful assistant that generates titles for transcripts. 
    Please provide a concise and relevant title for the following transcript:

    Transcript:
    {transcript}

    Title:"""
    
    prompt = ChatPromptTemplate.from_template(prompt_template)
    
    chain = prompt | llm | StrOutputParser()

    return chain.invoke({"transcript": transcript[:2000]})  # Limit to first 2000 characters for title generation

