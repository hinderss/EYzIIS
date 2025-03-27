from django.urls import path
from .views import CorpusSearchView, WordUpdateView, TextDocumentCreateView, word_detail_api

urlpatterns = [
    path('', CorpusSearchView.as_view(), name='corpus-search'),
    path('word/<uuid:pk>/edit/', WordUpdateView.as_view(), name='word-edit'),
    path('text/add/', TextDocumentCreateView.as_view(), name='text-add'),
    path('api/word/<uuid:pk>/', word_detail_api, name='word-detail-api'),
]
