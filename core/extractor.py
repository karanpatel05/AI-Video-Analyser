#Actionableitems, decision, questions, and other notes from the meeting:
# 1. The team discussed the implementation of the audio processing and transcription pipeline.
# 2. It was decided to use the Whisper model for transcription, with the option to translate the audio if needed.
# 3. The team agreed to use Claude for summarizing transcripts and generating titles. 

from typing import Literal

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from pydantic import BaseModel, Field

from core.summarize import get_llm

class Moment(BaseModel):
    kind: Literal["fact", "action", "question"] = Field(
        description="fact: useful information. action: something the viewer is told to do. question: a question raised in the video")
    label: str = Field(description="What happens at this moment, at most 60 characters")
    line: int = Field(description="Number of the transcript line where it is said")

class Moments(BaseModel):
    moments: list[Moment]

def find_moments(lines: list) -> list:
    """
    Picks the moments worth jumping to. Claude returns line numbers, and the time and
    quote are looked up here, so they always match the video.

    Args:
        lines (list): The transcript lines, each with start and text.
    Returns:
        list: Moments in video order, with kind, label, start and quote.
    """
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You pick the moments of a video that are worth jumping to. Choose 5 to 9, spread across the whole video. "
                   "Include actions and questions only if they are really there. Write labels in plain English without Markdown, "
                   "and leave out contact details. Each transcript line starts with its number in square brackets."),
        ("human", "Transcript:\n{transcript}"),
    ])
    chain = prompt | get_llm().with_structured_output(Moments, method="json_schema")
    found = chain.invoke({"transcript": "\n".join(f"[{i}] {l['text']}" for i, l in enumerate(lines))})
    unique = {m.line: m for m in found.moments if 0 <= m.line < len(lines)}
    return [
        {"kind": m.kind, "label": m.label, "start": lines[i]["start"], "quote": lines[i]["text"]}
        for i, m in sorted(unique.items())
    ]

def build_chain(system_prompt: str):
    """
    Builds a chain for processing the transcript using the specified system prompt  .

    Args:
        system_prompt (str): The system prompt to be used for processing.
    Returns:
        Runnable: A runnable chain that processes the transcript using the specified system prompt.
    """
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("human", "Meeting transcript:\n{transcript}"),
    ])
    return prompt | get_llm() | StrOutputParser()

def extract_action_items(transcript:str) -> str:
    chain = build_chain("You are Expert meeting analyst. from Meeting transcript,"
                        "extract all action items. for each provide:\n"
                        "-Task description\n"
                        "-Assignee\n"
                        "-Due date" 
                        )
    result = chain.invoke({"transcript": transcript})
    return result

def extract_decisions(transcript:str) -> str:
    chain = build_chain("You are Expert meeting analyst. from Meeting transcript,"
                        "extract all decisions made. for each provide:\n"
                        "-Decision description\n"
                        "-Decision maker\n"
                        "-Date of decision" 
                        )
    result = chain.invoke({"transcript": transcript})
    return result

def extract_questions(transcript:str) -> str:
    chain = build_chain("You are Expert meeting analyst. from Meeting transcript,"
                        "extract all questions raised. for each provide:\n"
                        "-Question description\n"
                        "-Question asker\n"
                        "-Date of question" 
                        )
    result = chain.invoke({"transcript": transcript})
    return result