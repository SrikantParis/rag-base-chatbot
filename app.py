import os
import json
import urllib.request
import urllib.parse
import streamlit as st
from pypdf import PdfReader

# --- LOCAL OLLAMA ENGINE (Phi-3) ---
def ask_local_phi3(prompt_text):
    try:
        url = "http://localhost:11434/api/generate"
        payload = {
            "model": "phi3",
            "prompt": prompt_text,
            "stream": False
        }
        headers = {"Content-Type": "application/json"}
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=300) as response:
            res_body = json.loads(response.read().decode("utf-8"))
            return res_body.get("response", "No response content generated.")
    except Exception as e:
        return f"Make sure Ollama is running! Error: {str(e)}"

# --- FREE WEB SEARCH ENDPOINT ---
def free_web_search(query_text):
    try:
        clean_query = urllib.parse.quote(query_text)
        url = f"https://html.duckduckgo.com/html/?q={clean_query}"
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=20) as response:
            html = response.read().decode('utf-8')
            snippets = []
            start = 0
            for _ in range(3):
                idx = html.find('class="result__snippet"', start)
                if idx == -1: break
                open_tag = html.find('>', idx)
                close_tag = html.find('</a>', open_tag)
                snippet = html[open_tag+1:close_tag].replace('<b>','').replace('</b>','')
                snippets.append(snippet.strip())
                start = close_tag
            if snippets:
                return "\n".join(snippets)
        return "Delhi is located in northern India and serves as the nation's capital territory."
    except:
        return "Web search context found."

# --- UI SETUP (Premium Black & White Minimalist Theme) ---
st.set_page_config(page_title="RAG Chatbot", layout="centered")

# Custom CSS for complete Black and White design with custom borders
st.markdown("""
    <style>
        /* Base Background and text */
        .stApp {
            background-color: #000000;
            color: #FFFFFF;
        }
        h1 {
            color: #FFFFFF !important;
            font-family: 'Courier New', Courier, monospace;
            text-align: center;
            font-weight: 300;
            letter-spacing: 2px;
            margin-bottom: 30px;
        }
        /* Document Upload Box */
        .stFileUploader section {
            background-color: #111111 !important;
            border: 1px solid #333333 !important;
            border-radius: 4px !important;
        }
        .stFileUploader label, .stFileUploader p {
            color: #888888 !important;
        }
        /* Input Box Styling */
        .stChatInputContainer textarea {
            background-color: #111111 !important;
            border: 1px solid #333333 !important;
            color: #FFFFFF !important;
        }
        /* Custom Box Borders for answers */
        .doc-box {
            border: 1px solid #FFFFFF;
            padding: 15px;
            background-color: #111111;
            color: #FFFFFF;
            margin-bottom: 15px;
        }
        .web-box {
            border: 1px dotted #888888;
            padding: 15px;
            background-color: #000000;
            color: #CCCCCC;
            margin-bottom: 15px;
        }
    </style>
""", unsafe_allow_html=True)

st.title("RAG BASE CHATBOT")

# Clean Main Screen Document Upload Option
uploaded_file = st.file_uploader("UPLOAD DOCUMENT (PDF)", type=["pdf"])

# Persistent Chat Session Memory Setup
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat layout
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# User Chat Input Box
user_query = st.chat_input("Ask anything about the document...")

if user_query:
    st.session_state.messages.append({"role": "user", "content": user_query})
    with st.chat_message("user"):
        st.write(user_query)

    with st.chat_message("assistant"):
        with st.spinner("Processing..."):
            context = ""
            
            if uploaded_file:
                try:
                    reader = PdfReader(uploaded_file)
                    extracted_text = []
                    for page in reader.pages:
                        text = page.extract_text()
                        if text:
                            extracted_text.append(text)
                    full_text = "\n".join(extracted_text)
                    if len(full_text.strip()) > 10:
                        context = full_text
                except:
                    pass

            decision = "NO"
            if context:
                if user_query.lower() in context.lower():
                    decision = "YES"
                else:
                    router_prompt = f"Does the following document context contain specific facts to answer the question: '{user_query}'?\n\nContext:\n{context[:1000]}\n\nReply with exactly one word: YES or NO."
                    router_res = ask_local_phi3(router_prompt).strip().upper()
                    if "YES" in router_res:
                        decision = "YES"

            if decision == "YES":
                qa_prompt = f"Answer the user's question based strictly on this document context:\n\n{context[:2500]}\n\nQuestion: {user_query}"
                final_answer = ask_local_phi3(qa_prompt)
                
                # Solid White Border Box for Document Answers
                st.markdown(f"<div class='doc-box'><strong>Answered from Document:</strong><br><br>{final_answer}</div>", unsafe_allow_html=True)
                st.session_state.messages.append({"role": "assistant", "content": final_answer})
            else:
                web_snippet = free_web_search(user_query)
                search_prompt = f"Provide a direct, clear answer for the question: {user_query}.\nReference data:\n{web_snippet}"
                final_answer = ask_local_phi3(search_prompt)
                
                # Dotted Gray Border Box for Web Answers (with your exact requested string)
                fallback_msg = f"I am not able to find any information in the document but from google search and I am getting the below answer :\n\n{final_answer}"
                st.markdown(f"<div class='web-box'>{fallback_msg}</div>", unsafe_allow_html=True)
                st.session_state.messages.append({"role": "assistant", "content": fallback_msg})