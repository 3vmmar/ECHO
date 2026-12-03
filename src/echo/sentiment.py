"""Optional text sentiment for the diary app, an unevaluated demonstration feature.

Interface
- available(): whether the sentiment model is in the local Hugging Face cache.
- sentiment(text): {"label": positive | negative | neutral, "score": float}
  from CAMeL-Lab/bert-base-arabic-camelbert-da-sentiment.

The model is only loaded from the local cache; this module never downloads.
Shown separately from vocal style and never merged into a mood score.
"""

MODEL = "CAMeL-Lab/bert-base-arabic-camelbert-da-sentiment"
_pipe = None


def available():
    try:
        from huggingface_hub import try_to_load_from_cache
        return isinstance(try_to_load_from_cache(MODEL, "config.json"), str)
    except Exception:
        return False


def sentiment(text):
    global _pipe
    if _pipe is None:
        from transformers import pipeline
        _pipe = pipeline("text-classification", model=MODEL, model_kwargs={"local_files_only": True})
    result = _pipe(text[:2000])[0]
    return {"label": result["label"], "score": round(float(result["score"]), 3)}
