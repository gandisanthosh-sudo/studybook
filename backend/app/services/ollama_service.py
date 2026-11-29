import shutil
from typing import Any
import httpx
from fastapi import HTTPException
from app.config import settings

RECOMMENDED_MODELS = [
    {"name": "qwen2.5:3b", "role": "chat", "note": "Lightweight chat & reasoning (3B, ~2 GB RAM)"},
    {"name": "llama3.1:8b", "role": "chat", "note": "High-accuracy chat & quiz generation (8B, ~6 GB RAM)"},
    {"name": "nomic-embed-text", "role": "embed", "note": "Local vector embeddings for PDF RAG"},
]


def is_ollama_installed() -> bool:
    if shutil.which("ollama"):
        return True
    # Common Windows install path
    import os
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app and (os.path.exists(os.path.join(local_app, "Programs", "Ollama", "ollama.exe"))):
        return True
    return False


async def get_ollama_status() -> dict[str, Any]:
    installed = is_ollama_installed()
    service_running = False
    available_models: list[str] = []
    error_detail = None

    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{settings.OLLAMA_BASE_URL}/api/tags")
            if resp.status_code == 200:
                service_running = True
                data = resp.json()
                available_models = [m["name"] for m in data.get("models", [])]
            else:
                error_detail = f"Ollama returned HTTP {resp.status_code}"
    except httpx.ConnectError:
        error_detail = (
            "Ollama is not installed on this computer."
            if not installed
            else "Ollama is installed, but the Ollama service is not running. Start it with: ollama serve"
        )
    except Exception as exc:
        error_detail = f"Could not connect to local Ollama service: {exc}"

    missing = []
    for rec in RECOMMENDED_MODELS:
        base = rec["name"].split(":")[0]
        if not any(m == rec["name"] or m.startswith(base + ":") for m in available_models):
            missing.append({
                "name": rec["name"],
                "role": rec["role"],
                "note": rec["note"],
                "pull_command": f"ollama pull {rec['name']}",
            })

    return {
        "ollama_installed": installed,
        "service_running": service_running,
        "base_url": settings.OLLAMA_BASE_URL,
        "available_models": available_models,
        "recommended_models": RECOMMENDED_MODELS,
        "missing_models": missing,
        "error": error_detail,
        "install_command": "Download from https://ollama.com/download or run: winget install Ollama.Ollama",
    }


async def ensure_model_ready(requested_model: str) -> str:
    status = await get_ollama_status()
    if not status["service_running"]:
        raise HTTPException(
            status_code=503,
            detail={
                "error": "OLLAMA_UNAVAILABLE",
                "message": status["error"],
                "install_command": status["install_command"],
                "missing_models": status["missing_models"],
            },
        )
    available = status["available_models"]
    if not available:
        raise HTTPException(
            status_code=503,
            detail={
                "error": "NO_LOCAL_MODELS",
                "message": f"No Ollama models are downloaded yet. Download {requested_model} first.",
                "pull_command": f"ollama pull {requested_model}",
                "available_models": [],
            },
        )
    # Exact or prefix match
    for m in available:
        if m == requested_model or m.split(":")[0] == requested_model.split(":")[0]:
            return m
    raise HTTPException(
        status_code=404,
        detail={
            "error": "MODEL_NOT_FOUND",
            "message": f"Model '{requested_model}' is not downloaded locally.",
            "pull_command": f"ollama pull {requested_model}",
            "available_models": available,
        },
    )


async def ollama_chat(messages: list[dict[str, str]], model_name: str, temperature: float = 0.4) -> str:
    if "embed" in model_name.lower():
        status = await get_ollama_status()
        chat_models = [m for m in status["available_models"] if "embed" not in m.lower()]
        model_name = chat_models[0] if chat_models else settings.DEFAULT_CHAT_MODEL
    resolved = await ensure_model_ready(model_name)
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(
                f"{settings.OLLAMA_BASE_URL}/api/chat",
                json={
                    "model": resolved,
                    "messages": messages,
                    "stream": False,
                    "options": {"temperature": temperature},
                },
            )
            if resp.status_code == 500 and "memory" in resp.text.lower():
                raise HTTPException(
                    status_code=507,
                    detail=f"Insufficient RAM to load '{resolved}'. Try a smaller model like qwen2.5:3b (ollama pull qwen2.5:3b).",
                )
            resp.raise_for_status()
            data = resp.json()
            return data.get("message", {}).get("content", "").strip()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Ollama inference error: {exc}")


async def ollama_embed(texts: list[str], embed_model: str | None = None) -> list[list[float]]:
    target = embed_model or settings.DEFAULT_EMBED_MODEL
    resolved = await ensure_model_ready(target)
    vectors: list[list[float]] = []
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            for t in texts:
                resp = await client.post(
                    f"{settings.OLLAMA_BASE_URL}/api/embeddings",
                    json={"model": resolved, "prompt": t},
                )
                resp.raise_for_status()
                vec = resp.json().get("embedding")
                if not vec:
                    raise HTTPException(status_code=502, detail="Empty embedding returned by Ollama.")
                vectors.append(vec)
        return vectors
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Local embedding failure: {exc}")
