import os

from langchain_anthropic import ChatAnthropic
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
from pydantic import BaseModel, Field
from core.vectore_store import build_vector_store, load_vector_store, get_retriever, get_video_store
from core.summarize import get_llm

class Answer(BaseModel):
    answer: str = Field(description="One to three plain sentences, without Markdown")
    line: int | None = Field(description="Number of the transcript line that best supports the answer, or null if the video doesn't say")

def ask_video(video: dict, question: str) -> dict:
    """
    Answers a question about one analysed video.

    Returns:
        dict: The answer, and the second of the video it comes from (or None).
    """
    lines = video["lines"]
    docs = get_retriever(get_video_store(video), k=6).invoke(question)
    numbers = sorted({i for d in docs for i in range(d.metadata["first"], d.metadata["last"] + 1)})

    prompt = ChatPromptTemplate.from_messages([
        ("system", "You answer questions about a video using only its summary and the transcript lines provided. "
                   "If they don't contain the answer, say that the video doesn't cover it. The transcript is automatic, "
                   "so fix obvious mishearings. Each line starts with its number in square brackets."),
        ("human", "Summary: {summary}\n\nTranscript lines:\n{context}\n\nQuestion: {question}"),
    ])
    chain = prompt | get_llm().with_structured_output(Answer, method="json_schema")
    result = chain.invoke({
        "summary": video["blurb"],
        "context": "\n".join(f"[{i}] {lines[i]['text']}" for i in numbers),
        "question": question,
    })
    return {"answer": result.answer, "start": lines[result.line]["start"] if result.line in numbers else None}

def format_docs(docs):
    return "\n\n".join([doc.page_content for doc in docs])

def build_rag_chain(transcripts:str):
     vector_store = build_vector_store(transcripts)

     retriever = get_retriever(vector_store, k=4)
     llm = get_llm()

     prompt = ChatPromptTemplate.from_messages([(
          "system","""You are an expert meeting assistant. Answer the user's question based only on the meeting transcript context
          provided below.
          
          if the answer is not found in the context, say: 
          "I could not find this information in the meeting transcript."

          Always be concise and precise. If quoting someone, mentionit clearly.

          context from meeting transcript:
          {context}""",),("human","{question}"),
         ])

     # full Lcel rag pipeline

     rag_chain =(

          {"context": retriever | RunnableLambda(format_docs),
           "question":RunnablePassthrough()}
           |prompt |llm |StrOutputParser()
     )

     return rag_chain

def load_rag_chain():
    vector_store = load_vector_store()
    retriver = get_retriever(vector_store)

    llm = get_llm()

    prompt = ChatPromptTemplate.from_messages([(
               "system","""You are an expert meeting assistant. Answer the user's question based only on the meeting transcript context
               provided below.
               
               if the answer is not found in the context, say: 
               "I could not find this information in the meeting transcript."
     
               Always be concise and precise. If quoting someone, mentionit clearly.
     
               context from meeting transcript:
               {context}""",),("human","{question}"),
              ])

    rag_chain =(

          {"context": retriver | RunnableLambda(format_docs),
           "question":RunnablePassthrough()}
           |prompt |llm |StrOutputParser()
             )

    return rag_chain

def ask_question(rag_chain, question:str) -> str:
    print(f"Question : {question}")
    answer = rag_chain.invoke(question)
    print(f"answer :{answer}")
    return answer
