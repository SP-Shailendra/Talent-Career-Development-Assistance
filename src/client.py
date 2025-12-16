# src/client.py
import os
from dotenv import load_dotenv
from openai import OpenAI

# Load .env file explicitly
load_dotenv()

def get_client():
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("GROQ_API_KEY")

    if not api_key:
        raise RuntimeError(
            "No API key found. Set OPENAI_API_KEY or GROQ_API_KEY."
        )

    return OpenAI(
        api_key=api_key,
        base_url=os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1"),
    )

def get_model():
    return os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

def ask_llm(client, model, prompt):
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content
