import math
import os
import re
import json
from collections import Counter
from django.shortcuts import render, redirect
from django.urls import reverse
from django.conf import settings
from syntax.models import UploadedFile
from syntax.forms import SearchForm
from syntax.utils import extract_text_from_pdf

from langchain.chat_models import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate

# --- Константы ---
LANGUAGES = ["english", "spanish"]
TRAINING_DIR = settings.BASE_DIR / "syntax" / "training_sets"
PROFILES_DIR = settings.BASE_DIR / "syntax" / "profiles"

# --- LLM ---
llm = ChatOpenAI(
    base_url=settings.GPT_URL,
    api_key=settings.GPT_API_KEY,
    model="gemini-2.0-flash-lite",
    temperature=0.1,
    max_tokens=500,
    timeout=30
)


def preprocess_text(text: str) -> list[str]:
    return re.findall(r"[a-zA-Záéíóúñü]+", text.lower())


def build_profile_word_frequency(text: str, top_n=300) -> dict:
    words = preprocess_text(text)
    freq = Counter(words)
    most_common = dict(freq.most_common(top_n))
    total = sum(most_common.values())
    return {word: count / total for word, count in most_common.items()}


def build_profile_short_words(text: str, min_len=2, max_len=5, min_freq=3) -> dict:
    words = preprocess_text(text)
    filtered_words = [w for w in words if min_len <= len(w) <= max_len]
    freq = Counter(filtered_words)
    selected = {w: c for w, c in freq.items() if c >= min_freq}
    total = sum(selected.values())
    if total == 0:
        return {}
    return {w: count / total for w, count in selected.items()}


def probability_language_word_frequency(doc_text: str, lang_profile: dict, min_prob=1e-6) -> float:
    words = preprocess_text(doc_text)
    log_prob = 0.0
    for w in words:
        log_prob += math.log(lang_profile.get(w, min_prob))
    return log_prob


def probability_language_short_words(doc_text: str, lang_profile: dict, min_prob=1e-6) -> float:
    words = preprocess_text(doc_text)
    log_prob = 0.0
    for w in words:
        log_prob += math.log(lang_profile.get(w, min_prob))
    return log_prob


def load_language_profiles(method="word") -> dict[str, dict]:
    profiles = {}
    for lang in LANGUAGES:
        filename = f"{lang}_{method}.json"
        path = os.path.join(PROFILES_DIR, filename)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                profiles[lang] = json.load(f)
    return profiles


# --- Нейросетевой метод ---
def predict_language_llm(text_sample: str) -> dict:
    system_template = """
    Ты языковой классификатор. 
    Получаешь текст на английском или испанском языке. Установи вероятность 1 или 0.
    Ответь строго в JSON формате:
    {{
        "predicted": "<название языка>",
        "probabilities": {{
            "english": <число 1.0 или 0.0>,
            "spanish": <число 1.0 или 0.0>
        }}
    }}
    """
    system_message = SystemMessagePromptTemplate.from_template(system_template)
    human_template = "Текст: {text}"
    human_message = HumanMessagePromptTemplate.from_template(human_template)
    prompt = ChatPromptTemplate.from_messages([system_message, human_message])

    response = llm.predict_messages(prompt.format_messages(text=text_sample))
    try:
        return json.loads(response.content.replace("```json", "").replace("```", ""))
    except Exception:
        return {"predicted": "unknown", "probabilities": {"english": 0.5, "spanish": 0.5}}


def index(request):
    if not request.session.session_key:
        request.session.create()
    files = UploadedFile.objects.filter(session_key=request.session.session_key).order_by("-uploaded_at")
    return render(request, "syntax_index.html", {"files": files, "search": SearchForm()})


def upload(request):
    if request.method == "POST" and request.FILES.getlist("documents"):
        uploaded_files = request.FILES.getlist("documents")
        results = []

        language_profiles_word = load_language_profiles(method="word")
        language_profiles_short = load_language_profiles(method="short")

        for uploaded_file in uploaded_files:
            file_instance = UploadedFile.objects.create(
                name=uploaded_file.name,
                file=uploaded_file,
                session_key=request.session.session_key
            )

            text = extract_text_from_pdf(file_instance.file.path)

            text_sample = " ".join(text.split()[:200])

            prob_word = {lang: probability_language_word_frequency(text, prof)
                         for lang, prof in language_profiles_word.items()}
            predicted_lang_word = max(prob_word, key=prob_word.get)
            prob_word_per = {lang: 1 - (prof / sum(prob_word.values())) for lang, prof in prob_word.items()}

            prob_short = {lang: probability_language_short_words(text, prof)
                          for lang, prof in language_profiles_short.items()}
            predicted_lang_short = max(prob_short, key=prob_short.get)
            prob_short_per = {lang: 1 - (prof / sum(prob_short.values())) for lang, prof in prob_short.items()}

            llm_result = predict_language_llm(text_sample)

            results.append({
                "file": uploaded_file.name,
                "file_url": file_instance.file.url,
                "text": text,
                "predicted_word_method": predicted_lang_word,
                "probabilities_word_method": prob_word_per,
                "probabilities_word_method_distance": prob_word,
                "predicted_short_method": predicted_lang_short,
                "probabilities_short_method": prob_short_per,
                "probabilities_short_method_distance": prob_short,
                "predicted_llm": llm_result.get("predicted"),
                "probabilities_llm": llm_result.get("probabilities"),
            })

        return render(request, "syntax_result.html", {"results": results})

    return redirect(reverse("syntax_index"))
