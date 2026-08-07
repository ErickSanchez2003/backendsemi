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

TIPOS_VALIDOS = ['mensaje', 'citacion', 'propuesta', 'grupo', 'adjunto']


def _fmt(doc):
    doc['id'] = str(doc.pop('_id'))
    return doc


def _paginate(docs, request):
    try:
        page = int(request.query_params.get('page', 1))
    except ValueError:
        page = 1
    page_size = 50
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


class MensajeListCreate(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        proyecto_id = request.query_params.get('proyecto_id')
        jurado_id   = request.query_params.get('jurado_id')
        tipo        = request.query_params.get('tipo')

        if not proyecto_id and not jurado_id:
            return Response({'error': 'Se requiere proyecto_id o jurado_id.'}, status=400)

        filtro = {}
        if proyecto_id:
            filtro['proyecto_id'] = proyecto_id
        if jurado_id:
            try:
                filtro['jurado_id'] = int(jurado_id)
            except ValueError:
                filtro['jurado_id'] = jurado_id
        if tipo:
            if tipo not in TIPOS_VALIDOS:
                return Response({'error': f'Tipo inválido. Opciones: {", ".join(TIPOS_VALIDOS)}'}, status=400)
            filtro['tipo'] = tipo

        docs = [_fmt(d) for d in
                get_collection('mensajes')
                .find(filtro)
                .sort('fecha_creacion', 1)]
        return Response(_paginate(docs, request))

    def post(self, request):
        data = request.data
        errores = {}

        proyecto_id   = str(data.get('proyecto_id', '')).strip()
        mensaje       = str(data.get('mensaje', '')).strip()
        tipo          = data.get('tipo', 'mensaje')
        fecha_cita    = data.get('fecha_cita', None)
        jurado_id_raw = data.get('jurado_id', None)
        try:
            jurado_id = int(jurado_id_raw) if jurado_id_raw is not None else None
        except (ValueError, TypeError):
            jurado_id = None

        if not proyecto_id:
            errores['proyecto_id'] = 'El proyecto es requerido.'
        else:
            try:
                if not get_collection('proyectos').find_one({'_id': ObjectId(proyecto_id)}):
                    errores['proyecto_id'] = 'El proyecto no existe.'
            except InvalidId:
                errores['proyecto_id'] = 'ID de proyecto inválido.'

        if not mensaje or len(mensaje) < 1:
            errores['mensaje'] = 'El mensaje no puede estar vacío.'
        elif len(mensaje) > 2000:
            errores['mensaje'] = 'El mensaje no puede superar los 2000 caracteres.'

        if tipo not in TIPOS_VALIDOS:
            errores['tipo'] = f'Tipo inválido. Opciones: {", ".join(TIPOS_VALIDOS)}'

        if tipo == 'citacion' and not fecha_cita:
            errores['fecha_cita'] = 'La fecha de citación es requerida cuando el tipo es "citacion".'

        if errores:
            return Response({'errores': errores_response(errores)}, status=status.HTTP_400_BAD_REQUEST)

        user = request.user
        doc = {
            'proyecto_id': proyecto_id,
            'remitente_id': user.id,
            'remitente_nombre': f'{user.nombre} {user.apellido}',
            'remitente_rol': user.rol,
            'mensaje': mensaje,
            'tipo': tipo,
            'fecha_cita': fecha_cita,
            'confirmado': False,
            'fecha_creacion': datetime.now(timezone.utc),
        }
        if tipo == 'citacion' and jurado_id is not None:
            doc['jurado_id'] = jurado_id
        result = get_collection('mensajes').insert_one(doc)
        doc['id'] = str(result.inserted_id)
        doc.pop('_id', None)
        return Response(doc, status=status.HTTP_201_CREATED)


class MensajeConfirmar(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        try:
            doc = get_collection('mensajes').find_one({'_id': ObjectId(pk)})
        except (InvalidId, Exception):
            doc = None

        if not doc:
            return Response({'error': 'Mensaje no encontrado.'}, status=status.HTTP_404_NOT_FOUND)

        if doc.get('tipo') != 'citacion':
            return Response(
                {'error': 'Solo se pueden confirmar mensajes de tipo "citacion".'},
                status=status.HTTP_400_BAD_REQUEST
            )

        get_collection('mensajes').update_one(
            {'_id': ObjectId(pk)}, {'$set': {'confirmado': True}}
        )
        doc['confirmado'] = True
        return Response(_fmt(doc))


class MensajeProponerFecha(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        try:
            doc = get_collection('mensajes').find_one({'_id': ObjectId(pk)})
        except (InvalidId, Exception):
            doc = None

        if not doc:
            return Response({'error': 'Mensaje no encontrado.'}, status=status.HTTP_404_NOT_FOUND)

        if doc.get('tipo') not in ('citacion', 'propuesta'):
            return Response(
                {'error': 'Solo se puede proponer fecha en mensajes de tipo "citacion" o "propuesta".'},
                status=status.HTTP_400_BAD_REQUEST
            )

        nueva_fecha = request.data.get('fecha_cita')
        if not nueva_fecha:
            return Response(
                {'errores': {'fecha_cita': 'La nueva fecha es requerida.'}},
                status=status.HTTP_400_BAD_REQUEST
            )

        get_collection('mensajes').update_one(
            {'_id': ObjectId(pk)},
            {'$set': {'fecha_cita': nueva_fecha, 'confirmado': False}}
        )
        doc['fecha_cita'] = nueva_fecha
        doc['confirmado'] = False
        return Response(_fmt(doc))
