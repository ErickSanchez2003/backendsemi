from config.helpers import errores_response
from datetime import datetime, timezone
from bson import ObjectId
from bson.errors import InvalidId
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from config.mongo_client import get_collection

ESTADOS_VALIDOS = ['pendiente', 'en_revision', 'aprobada', 'rechazada']
ESTADOS_CERRADOS = ['finalizado', 'rechazado']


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


class EtapaListCreate(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        filtro = {}
        proyecto_id = request.query_params.get('proyecto_id')
        if proyecto_id:
            filtro['proyecto_id'] = proyecto_id
        docs = [_fmt(d) for d in get_collection('etapas').find(filtro).sort('fecha_creacion', 1)]
        return Response(_paginate(docs, request))

    def post(self, request):
        data = request.data
        errores = {}

        proyecto_id = str(data.get('proyecto_id', '')).strip()
        nombre = str(data.get('nombre', '')).strip()
        estado = data.get('estado', 'pendiente')
        descripcion = str(data.get('descripcion', '')).strip()
        observaciones = str(data.get('observaciones', '')).strip()
        fecha_inicio = data.get('fecha_inicio')
        fecha_limite = data.get('fecha_limite')

        if not proyecto_id:
            errores['proyecto_id'] = 'El proyecto es requerido.'
        else:
            try:
                proyecto = get_collection('proyectos').find_one({'_id': ObjectId(proyecto_id)})
                if not proyecto:
                    errores['proyecto_id'] = 'El proyecto no existe.'
                elif proyecto.get('estado') in ESTADOS_CERRADOS:
                    errores['proyecto_id'] = f'No se pueden agregar etapas a un proyecto "{proyecto["estado"]}".'
            except InvalidId:
                errores['proyecto_id'] = 'ID de proyecto inválido.'

        if not nombre or len(nombre) < 3:
            errores['nombre'] = 'El nombre es requerido y debe tener al menos 3 caracteres.'
        elif proyecto_id and not errores.get('proyecto_id'):
            existente = get_collection('etapas').find_one(
                {'proyecto_id': proyecto_id, 'nombre': {'$regex': f'^{nombre}$', '$options': 'i'}}
            )
            if existente:
                errores['nombre'] = f'Ya existe una etapa con el nombre "{nombre}" en este proyecto.'

        if estado not in ESTADOS_VALIDOS:
            errores['estado'] = f'Estado inválido. Opciones: {", ".join(ESTADOS_VALIDOS)}'

        if errores:
            return Response({'errores': errores_response(errores)}, status=status.HTTP_400_BAD_REQUEST)

        ahora = datetime.now(timezone.utc)
        doc = {
            'proyecto_id': proyecto_id,
            'nombre': nombre,
            'descripcion': descripcion,
            'estado': estado,
            'observaciones': observaciones,
            'fecha_inicio': fecha_inicio,
            'fecha_limite': fecha_limite,
            'fecha_creacion': ahora,
            'fecha_actualizacion': ahora,
        }
        result = get_collection('etapas').insert_one(doc)
        doc['id'] = str(result.inserted_id)
        doc.pop('_id', None)
        return Response(doc, status=status.HTTP_201_CREATED)


class EtapaDetail(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, pk):
        try:
            return get_collection('etapas').find_one({'_id': ObjectId(pk)})
        except (InvalidId, Exception):
            return None

    def get(self, request, pk):
        doc = self._get(pk)
        if not doc:
            return Response({'error': 'Etapa no encontrada.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(_fmt(doc))

    def put(self, request, pk):
        doc = self._get(pk)
        if not doc:
            return Response({'error': 'Etapa no encontrada.'}, status=status.HTTP_404_NOT_FOUND)
        data = request.data
        errores = {}
        nombre = str(data.get('nombre', '')).strip()
        estado = data.get('estado', 'pendiente')

        if not nombre or len(nombre) < 3:
            errores['nombre'] = 'El nombre debe tener al menos 3 caracteres.'
        if estado not in ESTADOS_VALIDOS:
            errores['estado'] = f'Estado inválido. Opciones: {", ".join(ESTADOS_VALIDOS)}'
        if errores:
            return Response({'errores': errores_response(errores)}, status=status.HTTP_400_BAD_REQUEST)

        update = {
            'nombre': nombre,
            'descripcion': str(data.get('descripcion', '')).strip(),
            'estado': estado,
            'observaciones': str(data.get('observaciones', '')).strip(),
            'fecha_inicio': data.get('fecha_inicio'),
            'fecha_limite': data.get('fecha_limite'),
            'fecha_actualizacion': datetime.now(timezone.utc),
        }
        get_collection('etapas').update_one({'_id': ObjectId(pk)}, {'$set': update})
        doc.update(update)
        return Response(_fmt(doc))

    def patch(self, request, pk):
        doc = self._get(pk)
        if not doc:
            return Response({'error': 'Etapa no encontrada.'}, status=status.HTTP_404_NOT_FOUND)
        update = {k: v for k, v in request.data.items()
                  if k in ('nombre', 'descripcion', 'estado', 'observaciones')}
        if 'estado' in update and update['estado'] not in ESTADOS_VALIDOS:
            return Response({'errores': {'estado': 'Estado inválido.'}}, status=400)
        update['fecha_actualizacion'] = datetime.now(timezone.utc)
        get_collection('etapas').update_one({'_id': ObjectId(pk)}, {'$set': update})
        doc.update(update)
        return Response(_fmt(doc))

    def delete(self, request, pk):
        doc = self._get(pk)
        if not doc:
            return Response({'error': 'Etapa no encontrada.'}, status=status.HTTP_404_NOT_FOUND)
        get_collection('etapas').delete_one({'_id': ObjectId(pk)})
        return Response({'mensaje': 'Etapa eliminada correctamente.'}, status=status.HTTP_200_OK)