import os

from langchain_anthropic import ChatAnthropic
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_text_splitters import RecursiveCharacterTextSplitter

CLAUDE_MODEL = "claude-sonnet-5-6"

def get_llm() -> ChatAnthropic:
    """Returns the Claude chat model shared by the summarizer and the extractor."""
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise RuntimeError("ANTHROPIC_API_KEY is not set. Add it to your .env file.")
    # Claude's thinking counts toward max_tokens, so leave plenty of room.
    return ChatAnthropic(model=CLAUDE_MODEL, max_tokens=16000)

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

