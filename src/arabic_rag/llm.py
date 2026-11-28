"""Pluggable LLM providers.

- echo:   offline extractive fallback (returns the top context) - used in CI/tests
- groq:   Groq free-tier API (needs GROQ_API_KEY)
- ollama: local Ollama server (fully free, needs `ollama serve`)
"""
from __future__ import annotations

import httpx
from functools import lru_cache

from . import config

SYSTEM_PROMPT = (
    "أنت مساعد يجيب على الأسئلة بالعربية اعتمادًا على المقتطفات المعطاة فقط. "
    "إذا لم تكن الإجابة موجودة في المقتطفات فقل: لا أعرف من المصادر المتاحة. "
    "اذكر رقم المصدر بين قوسين مربعين مثل [1] بعد كل معلومة."
)


def _build_prompt(question: str, contexts: list[dict]) -> str:
    blocks = "\n\n".join(f"[{i+1}] {c['text']}" for i, c in enumerate(contexts))
    return f"المقتطفات:\n{blocks}\n\nالسؤال: {question}\nالإجابة:"


def generate(question: str, contexts: list[dict]) -> str:
    provider = config.LLM_PROVIDER
    prompt = _build_prompt(question, contexts)
    if provider == "echo":
        top = contexts[0]["text"] if contexts else ""
        return f"(وضع الاختبار بدون نموذج) أقرب مقتطف: {top}"
    if provider == "transformers":
        return _local_transformers(prompt)
    if provider == "groq":
        return _groq(prompt)
    if provider == "ollama":
        return _ollama(prompt)
    raise ValueError(f"unknown provider: {provider}")


def _groq(prompt: str) -> str:
    if not config.GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is not set")
    resp = httpx.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {config.GROQ_API_KEY}"},
        json={
            "model": config.GROQ_MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
        },
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def _ollama(prompt: str) -> str:
    resp = httpx.post(
        f"{config.OLLAMA_BASE_URL}/api/generate",
        json={
            "model": config.OLLAMA_MODEL,
            "system": SYSTEM_PROMPT,
            "prompt": prompt,
            "stream": False,
        },
        timeout=180,
    )
    resp.raise_for_status()
    return resp.json()["response"].strip()


@lru_cache(maxsize=1)
def _load_local_model():
    from transformers import AutoTokenizer, AutoModelForCausalLM
    model_name = "Qwen/Qwen2.5-0.5B-Instruct"
    return (AutoTokenizer.from_pretrained(model_name),
            AutoModelForCausalLM.from_pretrained(model_name))


def _local_transformers(prompt: str) -> str:
    """Actual local generation. Cached small model is an evaluation baseline."""
    import torch
    tokenizer, model = _load_local_model()
    torch.set_num_threads(4)
    messages = [{"role":"system","content":SYSTEM_PROMPT},{"role":"user","content":prompt}]
    text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(text, return_tensors="pt", truncation=True, max_length=2048)
    with torch.no_grad():
        outputs = model.generate(**inputs, max_new_tokens=100, do_sample=False)
    return tokenizer.decode(outputs[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()
