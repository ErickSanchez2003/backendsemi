from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from .models import Archivo
from .serializers import ArchivoSerializer


class ArchivoViewSet(viewsets.ModelViewSet):
    serializer_class = ArchivoSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    http_method_names = ['get', 'post', 'delete', 'head', 'options']

    def get_queryset(self):
        qs = Archivo.objects.all()
        proyecto_id = self.request.query_params.get('proyecto_id')
        if proyecto_id:
            qs = qs.filter(proyecto_id=proyecto_id)
        return qs.order_by('-fecha_subida')

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['request'] = self.request
        return ctx

    def perform_create(self, serializer):
        user = self.request.user
        try:
            nombre = f'{user.nombre} {user.apellido}'.strip()
        except AttributeError:
            nombre = getattr(user, 'username', str(user.pk))
        serializer.save(subido_por=user, subido_por_nombre=nombre)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.archivo.delete(save=False)  # borra el archivo físico también
        instance.delete()
        return Response({'mensaje': 'Archivo eliminado correctamente.'}, status=status.HTTP_200_OK)
