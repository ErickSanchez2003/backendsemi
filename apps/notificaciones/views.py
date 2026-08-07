from config.helpers import errores_response
from datetime import datetime, timezone
from bson import ObjectId
from bson.errors import InvalidId
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from config.mongo_client import get_collection
from apps.usuarios.models import Usuario


def _fmt(doc):
    doc['id'] = str(doc.pop('_id'))
    return doc


def _paginate(docs, request):
    try:
        page = int(request.query_params.get('page', 1))
    except ValueError:
        page = 1
    page_size = 20
    total = len(docs)
    start = (page - 1) * page_size
    end = start + page_size
    base = request.build_absolute_uri(request.path)
    return {
        'count': total,
        'next': f'{base}?page={page + 1}' if end < total else None,
        'previous': f'{base}?page={page - 1}' if page > 1 else None,
        'results': docs[start:end],
    }


class NotificacionListCreate(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        filtro = {}
        usuario_id = request.query_params.get('usuario_id')
        leida = request.query_params.get('leida')
        if usuario_id:
            filtro['usuario_id'] = int(usuario_id)
        if leida is not None:
            filtro['leida'] = leida.lower() == 'true'
        docs = [_fmt(d) for d in get_collection('notificaciones').find(filtro).sort('fecha_creacion', -1)]
        return Response(_paginate(docs, request))

    def post(self, request):
        data = request.data
        errores = {}
        usuario_id = data.get('usuario_id')
        mensaje = str(data.get('mensaje', '')).strip()
        tipo = data.get('tipo', 'general')
        fecha_cita = data.get('fecha_cita', None)

        if not usuario_id:
            errores['usuario_id'] = 'El usuario destinatario es requerido.'
        else:
            try:
                Usuario.objects.get(pk=int(usuario_id))
            except (Usuario.DoesNotExist, ValueError, TypeError):
                errores['usuario_id'] = f'El usuario con id {usuario_id} no existe.'

        if not mensaje or len(mensaje) < 5:
            errores['mensaje'] = 'El mensaje es requerido y debe tener al menos 5 caracteres.'
        elif len(mensaje) > 1000:
            errores['mensaje'] = 'El mensaje no puede superar los 1000 caracteres.'

        if errores:
            return Response({'errores': errores_response(errores)}, status=status.HTTP_400_BAD_REQUEST)

        doc = {
            'usuario_id': int(usuario_id),
            'mensaje': mensaje,
            'tipo': tipo,
            'fecha_cita': fecha_cita,
            'leida': False,
            'fecha_creacion': datetime.now(timezone.utc),
        }
        result = get_collection('notificaciones').insert_one(doc)
        doc['id'] = str(result.inserted_id)
        doc.pop('_id', None)
        return Response(doc, status=status.HTTP_201_CREATED)


class NotificacionDetail(APIView):
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'patch', 'delete', 'head', 'options']

    def _get(self, pk):
        try:
            return get_collection('notificaciones').find_one({'_id': ObjectId(pk)})
        except (InvalidId, Exception):
            return None

    def get(self, request, pk):
        doc = self._get(pk)
        if not doc:
            return Response({'error': 'Notificación no encontrada.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(_fmt(doc))

    def patch(self, request, pk):
        doc = self._get(pk)
        if not doc:
            return Response({'error': 'Notificación no encontrada.'}, status=status.HTTP_404_NOT_FOUND)
        leida = request.data.get('leida')
        if leida is None:
            return Response({'errores': {'leida': 'Solo se puede actualizar el campo "leida".'}}, status=400)
        get_collection('notificaciones').update_one(
            {'_id': ObjectId(pk)}, {'$set': {'leida': bool(leida)}}
        )
        doc['leida'] = bool(leida)
        return Response(_fmt(doc))

    def delete(self, request, pk):
        doc = self._get(pk)
        if not doc:
            return Response({'error': 'Notificación no encontrada.'}, status=status.HTTP_404_NOT_FOUND)
        get_collection('notificaciones').delete_one({'_id': ObjectId(pk)})
        return Response({'mensaje': 'Notificación eliminada correctamente.'}, status=status.HTTP_200_OK)