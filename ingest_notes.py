from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
import os

# CONFIG
NOTES_DIR = os.path.expanduser("~/ws/vesp-vault")
DB_DIR = "./vesper_memory"

print("Indexing your Silverbullet notes...")

# 1. Load Markdown files
loader = DirectoryLoader(NOTES_DIR, glob="**/*.md", loader_cls=TextLoader)
docs = loader.load()

# 2. Split into digestible chunks for Llama
text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
chunks = text_splitter.split_documents(docs)

# 3. Create Embeddings (Local & Free)
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

# 4. Store in a local database
vector_db = Chroma.from_documents(
    documents=chunks, 
    embedding=embeddings, 
    persist_directory=DB_DIR
)
print(f"Success! Indexed {len(chunks)} chunks from your notes.")
