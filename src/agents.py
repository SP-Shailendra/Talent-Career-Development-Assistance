from __future__ import annotations
from typing import List, Iterator, Union, Optional, Dict, Any
import json


def ask_grok(
    client,
    model: str,
    prompt: str,
    stream: bool = False,
) -> Union[str, Iterator[str]]:
    """
    Calls an OpenAI-format Chat Completions API (Groq/xAI) using the provided client.
    - If stream is False: returns the full string response.
    - If stream is True: returns an iterator that yields chunks.
    """
    if not stream:
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.choices[0].message.content
    else:
        def _generator() -> Iterator[str]:
            for chunk in client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                stream=True,
            ):
                delta = chunk.choices[0].delta.content or ""
                if delta:
                    yield delta

        return _generator()

def talent_career_agent(client, model, payload):
    prompt = f"""
You are a **Talent & Career Intelligence Agent**.

Employee Profile:
{payload}

Experience Band:
- early → execution & learning
- mid → ownership & delivery
- senior → strategy & influence
- leadership → org impact & succession

Your tasks:
1. Adapt recommendations based on experience band
2. Generate a **Career Portfolio** with 3 tracks
3. Score **Promotion Confidence (0–100)**
4. Score **Retention Risk (0–100)**
5. Explain reasoning briefly

Output STRICTLY in this structure:

## Executive Summary

## Experience-Based Assessment

## Career Portfolio
- Track 1:
  - Fit %
  - Description
  - Trade-offs
- Track 2:
- Track 3:

## Promotion Confidence
Score: X / 100  
Timeline: X months

## Retention Risk
Score: X / 100  
Primary Drivers:

## HR Action Plan
- Immediate (0–3 months)
- Mid-term (3–9 months)
- Long-term (12+ months)
"""

    return ask_grok(client, model, prompt)
