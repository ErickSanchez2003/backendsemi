from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi

schema_view = get_schema_view(
    openapi.Info(
        title="Trazabilidad de Modalidades de Grado API",
        default_version='v1',
        description="API REST para la plataforma de trazabilidad y control de modalidades de grado.",
        contact=openapi.Contact(email="admin@trazabilidad.edu.co"),
    ),
    public=True,
    permission_classes=[permissions.AllowAny],
)

urlpatterns = [
    path('admin/', admin.site.urls),

    # Documentación Swagger
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='redoc-ui'),

    # API endpoints
    path('api/auth/', include('apps.autenticacion.urls')),
    path('api/usuarios/', include('apps.usuarios.urls')),
    path('api/modalidades/', include('apps.modalidades.urls')),
    path('api/proyectos/', include('apps.proyectos.urls')),
    path('api/etapas/', include('apps.etapas.urls')),
    path('api/notificaciones/', include('apps.notificaciones.urls')),
    path('api/mensajes/', include('apps.mensajes.urls')),
    path('api/archivos/', include('apps.archivos.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
