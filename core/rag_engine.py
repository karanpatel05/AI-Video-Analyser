import os

from langchain_anthropic import ChatAnthropic
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
from core.vectore_store import build_vector_store, load_vector_store, get_retriever
from core.summarize import get_llm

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
