from transformers import pipeline

summarizer = pipeline("summarization", model="sshleifer/distilbart-cnn-12-6")


def short_summary(text: str, max_words: int = 5) -> str:
    summary = summarizer(text, max_length=20, min_length=5, do_sample=False)[0]["summary_text"]
    words = summary.split()
    return " ".join(words[:max_words])
