import os 
from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

CHROMA_DIR = "vector_db"
COLLECTION_NAME = "meeting_transcripts"
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

def get_embeddings():
    return HuggingFaceEmbeddings(
        model_name = EMBEDDING_MODEL,
        model_kwargs ={"device":'cpu'}
        )

def build_vector_store(transcripts : str) ->Chroma:

    splitter = RecursiveCharacterTextSplitter(
        chunk_size = 500,
        chunk_overlap = 50
        )
    chunks = splitter.split_text(transcripts)

    docs = [
        Document(page_content=chunk, metadata = {'chunk_index':i})
        for i , chunk in enumerate(chunks)
    ]
    vector_store = load_vector_store()
    vector_store.reset_collection()  # remove the previous video's transcript
    vector_store.add_documents(docs)
    return vector_store

def load_vector_store() -> Chroma:
    emeddings = get_embeddings()
    vector_store = Chroma(
        collection_name = COLLECTION_NAME,
        embedding_function=emeddings,
        persist_directory=CHROMA_DIR
    )
    return vector_store

def get_retriever(vector_store : Chroma, k:int =4):
    return vector_store.as_retriever(
        search_type = 'similarity',
        search_kwargs = {"k":k}
    )
