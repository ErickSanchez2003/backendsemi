from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from django.db.models import Q
from .models import Usuario
from .serializers import UsuarioSerializer


class UsuarioPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'


class UsuarioViewSet(viewsets.ModelViewSet):
    serializer_class = UsuarioSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = UsuarioPagination

    def get_queryset(self):
        queryset = Usuario.objects.all().order_by('id')

        # ?buscar=  → busca en nombre, apellido, email e identificacion
        buscar = self.request.query_params.get('buscar')
        if buscar:
            queryset = queryset.filter(
                Q(nombre__icontains=buscar) |
                Q(apellido__icontains=buscar) |
                Q(email__icontains=buscar) |
                Q(identificacion__icontains=buscar)
            )

        # ?rol=  → filtra por rol exacto
        rol = self.request.query_params.get('rol')
        if rol:
            queryset = queryset.filter(rol=rol)

        # ?estado=  → filtra activos/inactivos (true/false)
        estado = self.request.query_params.get('estado')
        if estado is not None:
            queryset = queryset.filter(estado=estado.lower() == 'true')

        return queryset

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.delete()
        return Response({'mensaje': 'Usuario eliminado correctamente'}, status=status.HTTP_200_OK)