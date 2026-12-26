#Actionableitems, decision, questions, and other notes from the meeting:
# 1. The team discussed the implementation of the audio processing and transcription pipeline.
# 2. It was decided to use the Whisper model for transcription, with the option to translate the audio if needed.
# 3. The team agreed to use Claude for summarizing transcripts and generating titles. 

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from core.summarize import get_llm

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