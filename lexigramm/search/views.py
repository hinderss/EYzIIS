import numpy as np
from django.contrib.postgres.search import SearchVector, SearchQuery, SearchRank, SearchHeadline
from django.core.cache import cache
from django.db.models import Q, Value, F
from django.shortcuts import render
from django.utils import timezone
from django.utils.safestring import mark_safe

from .llm import llm, prompt_template
from .metrics import diversity_score
from .models import Document, SearchMetric, Relevance
from .forms import SearchForm, DocumentForm
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView
from .utils import extract_content_from_url, extract_keywords_tfidf

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from langchain.docstore.document import Document as LangDocument
from langchain.chains.combine_documents.stuff import StuffDocumentsChain
from langchain.chains.llm import LLMChain
from langchain.prompts import PromptTemplate


class DocumentCreateView(CreateView):
    model = Document
    form_class = DocumentForm
    template_name = 'search_add.html'
    success_url = reverse_lazy('search')

    def form_valid(self, form):
        url = form.cleaned_data['url']

        extracted_data = extract_content_from_url(url)

        form.instance.title = extracted_data['title']
        form.instance.content = extracted_data['content']
        form.instance.url = extracted_data['url']

        response = super().form_valid(form)

        if extracted_data['content']:
            existing_contents = Document.objects.exclude(
                content=''
            ).exclude(
                id=self.object.id
            ).values_list('content', flat=True)

            keywords = extract_keywords_tfidf(
                extracted_data['content'],
                list(existing_contents)
            )

            self.object.keywords = keywords
            self.object.save(update_fields=['keywords'])

        return response


class PostgresDocumentSearchView(ListView):
    model = Document
    template_name = 'search_index.html'
    context_object_name = 'documents'
    paginate_by = 10
    form_class = SearchForm

    search_query = None

    def get_queryset(self):
        queryset = super().get_queryset()
        query = self.request.GET.get('q')
        self.search_query = query
        search_type = self.request.GET.get('search_type', 'full_text')

        if query:
            if search_type == 'full_text':
                search_vector = (
                    SearchVector('title', weight='A', config='english') +
                    SearchVector('content', weight='B', config='english') +
                    SearchVector('keywords', weight='C', config='english')
                )

                search_query = SearchQuery(query, config='english', search_type='plain')

                queryset = queryset.annotate(
                    search=search_vector,
                    rank=SearchRank(search_vector, search_query),
                    headline_title=SearchHeadline(
                        'title',
                        search_query,
                        config='english',
                        start_sel='<mark class="highlight">',
                        stop_sel='</mark>',
                    ),
                    headline_content=SearchHeadline(
                        'content',
                        search_query,
                        config='english',
                        start_sel='<mark class="highlight">',
                        stop_sel='</mark>',
                    ),
                    headline_keywords=SearchHeadline(
                        'keywords',
                        search_query,
                        config='english',
                        start_sel='<mark class="highlight">',
                        stop_sel='</mark>',
                    )
                ).filter(
                    search=search_query,
                    rank__gt=0.01,
                ).order_by('-rank')

            else:
                queryset = queryset.filter(
                    Q(title__icontains=query) |
                    Q(content__icontains=query) |
                    Q(keywords__icontains=query)
                ).order_by('-id')
                queryset = queryset.annotate(
                    headline_title=F('title'),
                    headline_content=F('content'),
                    headline_keywords=F('keywords'),
                    rank=Value(1.0)
                )

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        query = self.request.GET.get('q', '')
        context['query'] = query
        context['search_type'] = self.request.GET.get('search_type', 'full_text')
        context['form'] = self.form_class(self.request.GET or None)

        if self.search_query and context['search_type'] == 'simple':
            for document in context['documents']:
                document.headline_title = self.highlight_text(document.headline_title, self.search_query)
                document.headline_content = self.highlight_text(document.headline_content, self.search_query)
                document.headline_keywords = self.highlight_text(document.headline_keywords, self.search_query)

        auto_metrics = {"coverage": 0.0, "term_freq": 0.0, "diversity": 0.0}

        if query and context['documents']:
            documents = list(context['documents'])
            query_terms = query.lower().split()

            term_counts = []
            for doc in documents:
                text = (doc.title + " " + doc.content + " " + ", ".join(doc.keywords)).lower()
                term_counts.append(sum(text.count(term) for term in query_terms))
            auto_metrics['coverage'] = len(documents) / Document.objects.all().count()
            auto_metrics['term_freq'] = np.mean(term_counts) / (len(query_terms) + 1e-5)
            auto_metrics['diversity'] = diversity_score(documents)

            relevant_docs = set(
                Relevance.objects.filter(query=query, is_relevant=True)
                .values_list('document_id', flat=True)
            )
            retrieved_docs = [doc.id for doc in documents]

            # a = retrieved & relevant
            # b = retrieved & not relevant
            # c = relevant & not retrieved
            a = sum(1 for doc_id in retrieved_docs if doc_id in relevant_docs)
            b = sum(1 for doc_id in retrieved_docs if doc_id not in relevant_docs)
            c = sum(1 for doc_id in relevant_docs if doc_id not in retrieved_docs)
            d = Document.objects.count() - (a + b + c)

            def precision(a, b):
                return a / (a + b) if (a + b) else 0.0

            def recall(a, c):
                return a / (a + c) if (a + c) else 0.0

            def f1(a, b, c):
                p, r = precision(a, b), recall(a, c)
                return 2 * p * r / (p + r) if (p + r) else 0.0

            def precision_at_k(results, relevant_docs, k):
                retrieved = results[:k]
                rel_count = sum(1 for doc in retrieved if doc in relevant_docs)
                return rel_count / k if k else 0.0

            def average_precision(results, relevant_docs):
                hits, score = 0, 0.0
                for i, doc in enumerate(results, 1):
                    if doc in relevant_docs:
                        hits += 1
                        score += hits / i
                return score / len(relevant_docs) if relevant_docs else 0.0

            auto_metrics["precision"] = precision(a, b)
            auto_metrics["recall"] = recall(a, c)
            auto_metrics["f1"] = f1(a, b, c)
            auto_metrics["precision_at_10"] = precision_at_k(retrieved_docs, relevant_docs, 10)
            auto_metrics["avg_precision"] = average_precision(retrieved_docs, relevant_docs)

            # ====== ЛОГИРУЕМ В БД ======
            last_search = SearchMetric.objects.filter(
                query=query,
                search_type=context['search_type']
            ).order_by('-created_at').first()

            if last_search:
                last_search.created_at = timezone.now()
                last_search.save(update_fields=['created_at'])
            else:
                SearchMetric.objects.create(
                    query=query,
                    search_type=context['search_type'],
                    coverage=auto_metrics['coverage'],
                    term_freq=auto_metrics['term_freq'],
                    diversity=auto_metrics['diversity'],
                    precision=auto_metrics["precision"],
                    recall=auto_metrics["recall"],
                    f1=auto_metrics["f1"],
                    precision_at_10=auto_metrics["precision_at_10"],
                    avg_precision=auto_metrics["avg_precision"],
                )

        context['auto_metrics'] = auto_metrics

        last_metrics_qs = SearchMetric.objects.all().order_by('-created_at')[:10]
        context['last_metrics'] = [
            {
                'query': m.query,
                'coverage': m.coverage,
                'term_freq': m.term_freq,
                'diversity': m.diversity,
                'precision': getattr(m, "precision", None),
                'recall': getattr(m, "recall", None),
                'f1': getattr(m, "f1", None),
                'precision_at_10': getattr(m, "precision_at_10", None),
                'avg_precision': getattr(m, "avg_precision", None),
            }
            for m in reversed(last_metrics_qs)
        ]

        return context

    @staticmethod
    def highlight_text(text, query):
        if not text or not query:
            return text or ''

        import re
        query_escaped = re.escape(query)

        highlighted = re.sub(
            f'({query_escaped})',
            r'<mark class="highlight">\1</mark>',
            text,
            flags=re.IGNORECASE
        )

        return mark_safe(highlighted)


def index(request):
    form = SearchForm()
    return render(request, 'search_index.html', {'form': form})


class AdvancedDocumentSummaryView(APIView):
    def get(self, request, pk):
        try:
            doc = Document.objects.get(pk=pk)
        except Document.DoesNotExist:
            return Response({"error": "Document not found"}, status=status.HTTP_404_NOT_FOUND)

        cache_key = pk
        if cached := cache.get(cache_key):
            return Response({
                "id": doc.id,
                "title": doc.title,
                "summary": cached,
                "cached": True
            })

        prompt = PromptTemplate.from_template(prompt_template)

        llm_chain = LLMChain(llm=llm, prompt=prompt)
        stuff_chain = StuffDocumentsChain(
            llm_chain=llm_chain,
            document_variable_name="text"
        )

        langchain_docs = [LangDocument(page_content=doc.content)]

        summary = stuff_chain.invoke(langchain_docs)["output_text"]

        cache.set(cache_key, summary, None)

        return Response({
            "id": doc.id,
            "title": doc.title,
            "summary": summary,
            "cached": False
        })
