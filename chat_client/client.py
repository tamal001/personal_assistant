import tkinter as tk
from tkinter import simpledialog, scrolledtext, messagebox
import requests
import uuid

API_KEY = "V1KVEOJj_cPp2UivjlOwDN4BEnv9IqwDXwnko2bxei0"
BASE_URL = "http://127.0.0.1:8000"

conversation_id = None  # will store ongoing conversation


def send_message():
    global conversation_id

    msg = entry.get().strip()
    if not msg:
        return

    chat_box.insert(tk.END, f"You: {msg}\n")
    entry.delete(0, tk.END)

    try:
        resp = requests.post(
            f"{BASE_URL}/chat",
            headers={"Content-Type": "application/json", "X-API-Key": API_KEY},
            json={"conversation_id": conversation_id, "message": msg},
        )
        resp.raise_for_status()
        data = resp.json()

        # update ongoing conversation_id
        conversation_id = data["conversation_id"]

        reply = data.get("reply", "(no reply)")
        chat_box.insert(tk.END, f"Bot: {reply}\n\n")
        chat_box.see(tk.END)

    except Exception as e:
        messagebox.showerror("Error", str(e))


def retrieve_conversation():
    global conversation_id
    if not conversation_id:
        messagebox.showinfo("Info", "No active conversation yet.")
        return

    try:
        resp = requests.get(
            f"{BASE_URL}/conversations/{conversation_id}",
            headers={"X-API-Key": API_KEY},
        )
        resp.raise_for_status()
        data = resp.json()

        chat_box.insert(tk.END, "\n--- Conversation History ---\n")
        for msg in data["messages"]:
            chat_box.insert(tk.END, f"{msg['role']}: {msg['content']}\n")
        chat_box.insert(tk.END, "----------------------------\n\n")
        chat_box.see(tk.END)

    except Exception as e:
        messagebox.showerror("Error", str(e))


def search_history():
    query = simpledialog.askstring("Search", "Enter your search query:")
    if not query:
        return
    try:
        resp = requests.post(
            f"{BASE_URL}/search",
            headers={"Content-Type": "application/json", "X-API-Key": API_KEY},
            json={"query": query, "top_k": 5},
        )
        resp.raise_for_status()
        data = resp.json()

        chat_box.insert(tk.END, f"\n🔎 Search results for: {query}\n")
        for msg in data:
            chat_box.insert(tk.END, f"{msg['role']}: {msg['content']}\n")
        chat_box.insert(tk.END, "----------------------------\n\n")
        chat_box.see(tk.END)

    except Exception as e:
        messagebox.showerror("Error", str(e))


# GUI setup
root = tk.Tk()
root.title("Chatbot Client")

chat_box = scrolledtext.ScrolledText(root, wrap=tk.WORD, width=60, height=20, state="normal")
chat_box.pack(padx=10, pady=10)

entry = tk.Entry(root, width=50)
entry.pack(side=tk.LEFT, padx=10, pady=10)
entry.bind("<Return>", lambda event: send_message())

send_button = tk.Button(root, text="Send", command=send_message)
send_button.pack(side=tk.LEFT, padx=5)

history_button = tk.Button(root, text="Conversation", command=retrieve_conversation)
history_button.pack(side=tk.LEFT, padx=5)

search_button = tk.Button(root, text="Search", command=search_history)
search_button.pack(side=tk.LEFT, padx=5)

root.mainloop()
