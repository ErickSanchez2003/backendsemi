from django.urls import path
from .views import NotificacionListCreate, NotificacionDetail

urlpatterns = [
    path('', NotificacionListCreate.as_view(), name='notificacion-list'),
    path('<str:pk>/', NotificacionDetail.as_view(), name='notificacion-detail'),
]