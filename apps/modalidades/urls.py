from django.urls import path
from .views import ModalidadListCreate, ModalidadDetail

urlpatterns = [
    path('', ModalidadListCreate.as_view(), name='modalidad-list'),
    path('<str:pk>/', ModalidadDetail.as_view(), name='modalidad-detail'),
]