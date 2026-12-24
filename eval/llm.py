"""Minimal OpenAI-compatible chat client (standard library only).
Set TANGRAM_LLM_BASE (e.g. https://api.openai.com/v1 or any OpenAI-compatible gateway) and TANGRAM_LLM_KEY."""
import base64, json, os, time, urllib.error, urllib.request

def chat(model, messages, max_tokens=8000, timeout=900, retries=3, **extra):
    base = os.environ.get("TANGRAM_LLM_BASE", "https://api.openai.com/v1").rstrip("/")
    key = os.environ["TANGRAM_LLM_KEY"]
    body = json.dumps({"model": model, "messages": messages, "max_tokens": max_tokens, **extra}).encode()
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(base + "/chat/completions", data=body,
                                     headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        try:
            r = json.load(urllib.request.urlopen(req, timeout=timeout))
            return r["choices"][0]["message"].get("content") or ""
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}: {e.read().decode(errors='replace')[:300]}"
            if e.code in (400, 401, 403, 404): break
        except Exception as e:  # noqa: BLE001
            last = repr(e)
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(last)

def image_part(path):
    return {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(open(path, "rb").read()).decode()}}
