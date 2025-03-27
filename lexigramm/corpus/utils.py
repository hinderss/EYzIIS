import re

from alalyzer import TextAnalyzer
from corpus.models import Word, Sentence, WordTextDocument, TextDocument


def prepare_text(text: str):
    text = text.replace(" @", "").replace(" 'll", "'ll").replace(" 'm", "'m").replace(" n't", "n't").replace(" 'd", "'d").replace(" <p> ", "").replace("<p>", "").replace(" '", "'").replace("( ", "(").replace(" )", ")")
    text = re.sub(r'\s+([.,!?:;])', r'\1', text)
    return text


def process_text(text_document: TextDocument, *, analyzer: TextAnalyzer):
    tokens = analyzer.analyze(text_document.content)

    for token in tokens:
        word, _ = Word.objects.get_or_create(
            word=token.lower_,
            lemma=token.lemma_,
            pos=token.pos_,
            tag=token.tag_,
            suffix=token.suffix_,
            stem=analyzer.stem(token.text)
        )

        sentence, _ = Sentence.objects.get_or_create(
            text=token.sent.text,
            start=token.sent.start,
            end=token.sent.end,
        )
        sentence.span = sentence.make_span
        sentence.save()

        WordTextDocument.objects.get_or_create(
            word=word,
            text_document=text_document,
            index=token.i,
            sentence=sentence,
        )
