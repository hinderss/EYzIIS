from django.urls import path
from syntax.views import (
    index,
    upload,
    # analyze_list,
    # document_view,
    # generate_wordform,
    # generate,
    # delete_word,
    # search_wordform,
    # word_detail_api, WordUpdateView,
)

urlpatterns = [
    path('', index, name='syntax_index'),
    path('upload/', upload, name='syntax_upload'),
    # path('analyze/<uuid:file_id>/', analyze_list, name='syntax_analyze_list'),
    # path('document/<uuid:file_id>/', document_view, name='syntax_document_view'),
    # path('generate_wordform/', generate_wordform, name='syntax_generate_wordform'),
    # path('search_wordform/', search_wordform, name='syntax_search_wordform'),
    # path('generate/<uuid:word_id>/', generate, name='syntax_generate'),
    # path("delete_word/<uuid:word_id>/", delete_word, name="syntax_delete_word"),
    # path('api/word/<uuid:pk>/', word_detail_api, name='syntax_word-detail-api'),
    # path('word/<uuid:pk>/edit/', WordUpdateView.as_view(), name='syntax-word-edit'),
]
