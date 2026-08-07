from django.urls import path
from .views import MensajeListCreate, MensajeConfirmar, MensajeProponerFecha

urlpatterns = [
    path('', MensajeListCreate.as_view(), name='mensaje-list-create'),
    path('<str:pk>/confirmar/', MensajeConfirmar.as_view(), name='mensaje-confirmar'),
    path('<str:pk>/proponer_fecha/', MensajeProponerFecha.as_view(), name='mensaje-proponer-fecha'),
]
