from django.urls import path
from .views import EtapaListCreate, EtapaDetail

urlpatterns = [
    path('', EtapaListCreate.as_view(), name='etapa-list'),
    path('<str:pk>/', EtapaDetail.as_view(), name='etapa-detail'),
]