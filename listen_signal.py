import socket
import json

SOCKET_PATH = "/tmp/signal-bot.sock"

def listen_to_signal():
    # Create a Unix socket client
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
        s.connect(SOCKET_PATH)
        print("Connected to Signal Daemon. Waiting for messages...")
        
        # Signal-cli sends one JSON-RPC message per line
        file_handle = s.makefile('r')
        
        for line in file_handle:
            try:
                data = json.loads(line)
                
                # Check if this is an incoming message (method: receive)
                if data.get("method") == "receive":
                    envelope = data["params"]["envelope"]
                    
                    if "dataMessage" in envelope:
                        sender = envelope["source"]
                        text = envelope["dataMessage"]["message"]
                        print(f"Received from {sender}: {text}")
                        
                        # --- THIS IS WHERE YOU TRIGGER YOUR LOCAL AI ---
                        # response = ai_brain.query(text)
                        # send_signal_response(sender, response)
                        
            except Exception as e:
                print(f"Error parsing line: {e}")

if __name__ == "__main__":
    listen_to_signal()
