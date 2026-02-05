import socket
import json
import requests
from langchain_ollama import OllamaLLM
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings

# --- CONFIG ---
LINEAR_API_KEY = "lin_api_..." # Replace with your key
LINEAR_TEAM_ID = "..."         # Replace with your team UUID
SOCKET_PATH = "/tmp/signal-bot.sock"
DB_DIR = "./vesper_memory"
LLM_MODEL = "llama3:70b"

# Initialize Brain
print("Loading Vesper Brain (Llama 3 70B)...")
llm = OllamaLLM(model=LLM_MODEL)
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
vector_db = Chroma(persist_directory=DB_DIR, embedding_function=embeddings)

def create_linear_issue(title, description="Created by Vesper"):
    url = "https://api.linear.app/graphql"
    headers = {"Authorization": LINEAR_API_KEY, "Content-Type": "application/json"}
    query = """
    mutation IssueCreate($teamId: String!, $title: String!, $description: String) {
      issueCreate(input: { teamId: $teamId, title: $title, description: $description }) {
        success
        issue { id title url }
      }
    }
    """
    variables = {"teamId": LINEAR_TEAM_ID, "title": title, "description": description}
    response = requests.post(url, json={'query': query, 'variables': variables}, headers=headers)
    return response.json()

def get_rag_context(query):
    docs = vector_db.similarity_search(query, k=3)
    return "\n".join([d.page_content for d in docs])

def send_signal(recipient, message):
    payload = {"jsonrpc": "2.0", "method": "send", "params": {"recipient": [recipient], "message": message}, "id": "1"}
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
        s.connect(SOCKET_PATH)
        s.sendall((json.dumps(payload) + "\n").encode())

def process_message(user_msg, sender):
    # Decision Logic
    router_prompt = f"""
    You are Vesper, a local AI assistant. 
    User message: "{user_msg}"
    
    If the user wants to create a task/todo, reply ONLY with "TASK: [Title of task]".
    Otherwise, reply ONLY with "SEARCH".
    """
    decision = llm.invoke(router_prompt).strip()

    if decision.startswith("TASK:"):
        task_title = decision.replace("TASK:", "").strip()
        res = create_linear_issue(task_title)
        if res['data']['issueCreate']['success']:
            url = res['data']['issueCreate']['issue']['url']
            send_signal(sender, f"✅ Task created in Linear: {url}")
    else:
        context = get_rag_context(user_msg)
        final_prompt = f"Using these notes:\n{context}\n\nUser asked: {user_msg}\nAnswer briefly:"
        answer = llm.invoke(final_prompt)
        send_signal(sender, answer)

def run_vesper():
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
        s.connect(SOCKET_PATH)
        print("Vesper is online.")
        file_handle = s.makefile('r')
        for line in file_handle:
            data = json.loads(line)
            if data.get("method") == "receive":
                envelope = data["params"]["envelope"]
                if "dataMessage" in envelope:
                    process_message(envelope["dataMessage"]["message"], envelope["source"])

if __name__ == "__main__":
    run_vesper()
