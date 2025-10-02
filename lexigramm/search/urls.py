from django.urls import path
from . import views
from .views import DocumentCreateView, PostgresDocumentSearchView, AdvancedDocumentSummaryView

urlpatterns = [
    path('', views.index, name='search'),
    path('query/', PostgresDocumentSearchView.as_view(), name='query'),
    # path('results/', views.search_results, name='search_results'),
    path('search-add/', DocumentCreateView.as_view(), name='search-add'),
    path('document/<uuid:pk>/summary/', AdvancedDocumentSummaryView.as_view(), name='document-summary'),
]
