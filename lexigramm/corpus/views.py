from django.http import JsonResponse
from django.urls import reverse_lazy, reverse
from django.views.generic import ListView, UpdateView, CreateView

from corpus.forms import WordForm, TextDocumentForm
from .models import TextDocument, Word, WordTextDocument
from .forms import SearchForm
from alalyzer import TextAnalyzer
from .utils import process_text


class CorpusSearchView(ListView):
    model = TextDocument
    template_name = 'search_results.html'
    context_object_name = 'results'
    paginate_by = 10

    def get_queryset(self):
        query = self.request.GET.get('q', '').strip()

        if not query:
            return TextDocument.objects.none()

        words = query.split()

        if not words:
            return TextDocument.objects.none()

        first_word = words[0]
        text_words = WordTextDocument.objects.filter(word__word=first_word).select_related("text_document", "sentence")

        documents = {}

        for text_word in text_words:
            doc = text_word.text_document
            sent = text_word.sentence

            if doc.id not in documents:
                documents[doc.id] = {
                    "document": doc,
                    "sentences": set()
                }

            if self.is_phrase_in_sentence(sent, words):
                documents[doc.id]["sentences"].add(sent.span)

        for doc_data in documents.values():
            doc_data["document"].sentences = list(doc_data["sentences"])

        return [doc_data["document"] for doc_data in documents.values() if len(doc_data["sentences"]) != 0]

    @staticmethod
    def is_phrase_in_sentence(sentence, words):
        tokens = list(sentence.tokens)
        token_words = [token.word.lower() for token in tokens]

        phrase_words = [word.lower() for word in words]

        for i in range(len(token_words) - len(phrase_words) + 1):
            if token_words[i: i + len(phrase_words)] == phrase_words:
                return True
        return False

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = SearchForm(self.request.GET if 'q' in self.request.GET else None)
        context['query'] = self.request.GET.get('q', '')
        return context


class WordUpdateView(UpdateView):
    model = Word
    form_class = WordForm
    template_name = 'word_edit.html'
    success_url = reverse_lazy('corpus-search')


class TextDocumentCreateView(CreateView):
    model = TextDocument
    form_class = TextDocumentForm
    template_name = 'textdocument_form.html'
    success_url = reverse_lazy('corpus-search')

    def form_valid(self, form):
        response = super().form_valid(form)
        content = form.cleaned_data["content"]
        if not content:
            form.add_error('file', "Не удалось извлечь текст из файла.")
            return self.form_invalid(form)
        self.object.content = content
        self.object.save()
        analyzer = TextAnalyzer()
        process_text(self.object, analyzer=analyzer)

        return response


def word_detail_api(_, pk):
    try:
        word = Word.objects.get(pk=pk)
        data = {
            'word': word.word,
            'lemma': word.lemma,
            'pos': word.part_of_speech,
            'tag': word.tag_explained,
            'suffix': word.suffix,
            'stem': word.stem,
            'abs_freq': word.abs_frequency,
            'rel_freq': word.rel_frequency,
            'edit_url': reverse('word-edit', kwargs={'pk': word.id}),
        }
        return JsonResponse(data)
    except Word.DoesNotExist:
        return JsonResponse({'error': 'Word not found'}, status=404)