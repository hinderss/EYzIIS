import string
from collections import Counter
from urllib.parse import unquote, urljoin

import requests
import trafilatura
from bs4 import BeautifulSoup
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from sklearn.feature_extraction.text import TfidfVectorizer
import nltk

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords')
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')


def preprocess_text(text, language='english'):
    if not text:
        return ""

    if language == 'russian':
        stop_words = set(stopwords.words('russian'))
    else:
        stop_words = set(stopwords.words('english'))

    tokens = word_tokenize(text.lower())
    tokens = [
        token for token in tokens
        if token not in string.punctuation
           and token not in stop_words
           and len(token) > 2
           and token.isalpha()
    ]
    return ' '.join(tokens)


def extract_keywords_tfidf(new_text, existing_texts=None, n_top=10, language='english'):
    if existing_texts is None:
        existing_texts = []

    corpus = list(existing_texts) + [new_text]
    processed_corpus = [preprocess_text(text, language) for text in corpus]

    non_empty_texts = [text for text in processed_corpus if text.strip()]

    if len(non_empty_texts) < 2:
        processed_text = preprocess_text(new_text, language)
        words = processed_text.split()
        keywords = Counter(words).most_common(n_top)
        return [keyword for keyword, count in keywords]

    vectorizer = TfidfVectorizer(
        max_features=1000,
        min_df=2,
        max_df=0.8
    )

    try:
        tfidf_matrix = vectorizer.fit_transform(non_empty_texts)
        feature_names = vectorizer.get_feature_names_out()

        doc_vector = tfidf_matrix[-1].toarray()[0]

        keywords_with_scores = sorted(
            zip(feature_names, doc_vector),
            key=lambda x: x[1],
            reverse=True
        )

        return [keyword for keyword, score in keywords_with_scores[:n_top] if score > 0]

    except ValueError as e:
        print(f"Ошибка при вычислении TF-IDF: {e}")
        return []


def extract_content_from_url(url):
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }
        response = requests.get(url, headers=headers)
        if response.status_code != 200:
            print(f"Failed to fetch {url}: status {response.status_code}")
            return None

        downloaded = response.text

        content = trafilatura.extract(
            downloaded,
            url=url,
            include_links=False,
            include_tables=True,
            include_images=False,
            include_comments=False,
            no_fallback=False,
            deduplicate=True,
        )

        metadata = trafilatura.metadata.extract_metadata(downloaded)

        soup = BeautifulSoup(downloaded, "html.parser")
        links = [urljoin(url, a["href"]) for a in soup.find_all("a", href=True)]
        links = list(dict.fromkeys(map(unquote, links)))

        return {
            'content': content,
            'title': metadata.title if metadata else "",
            'url': unquote(metadata.url) if metadata and metadata.url else url,
            "links": links,
        }

    except Exception as e:
        print(f"Error processing {url}: {e}")
        return None
