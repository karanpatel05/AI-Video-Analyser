import os 
from functools import lru_cache

from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

CHROMA_DIR = "vector_db"
COLLECTION_NAME = "meeting_transcripts"
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

@lru_cache(maxsize=1)  # loading the model is slow, so keep it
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

def get_video_store(video: dict, rebuild: bool = False) -> Chroma:
    """
    Opens the search index of one video, building it from the transcript if it is missing.
    Every entry remembers which transcript lines it covers.
    """
    store = load_vector_store(f"video-{video['id']}-lines")  # names can't end in - or _, but video IDs can
    if rebuild:
        store.reset_collection()  # line numbers from an older transcript would point at the wrong text
    elif store.get(limit=1)["ids"]:
        return store

    docs, first, text = [], 0, ""
    for i, line in enumerate(video["lines"]):
        text = f"{text} {line['text']}".strip()
        if len(text) >= 400 or i == len(video["lines"]) - 1:
            docs.append(Document(page_content=text, metadata={"first": first, "last": i}))
            first, text = i + 1, ""
    store.add_documents(docs, ids=[str(d.metadata["first"]) for d in docs])
    return store

def load_vector_store(collection_name: str = COLLECTION_NAME) -> Chroma:
    emeddings = get_embeddings()
    vector_store = Chroma(
        collection_name = collection_name,
        embedding_function=emeddings,
        persist_directory=CHROMA_DIR
    )
    return vector_store

def get_retriever(vector_store : Chroma, k:int =4):
    return vector_store.as_retriever(
        search_type = 'similarity',
        search_kwargs = {"k":k}
    )
