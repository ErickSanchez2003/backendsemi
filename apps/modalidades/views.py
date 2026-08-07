from config.helpers import errores_response
from bson import ObjectId
from bson.errors import InvalidId
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from config.mongo_client import get_collection


def _fmt(doc):
    doc['id'] = str(doc.pop('_id'))
    return doc


def _paginate(docs, request):
    """Devuelve {count, next, previous, results} igual que DRF PageNumberPagination."""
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


class ModalidadListCreate(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        col = get_collection('modalidades')
        docs = [_fmt(d) for d in col.find().sort('nombre', 1)]
        return Response(_paginate(docs, request))

    def post(self, request):
        data = request.data
        errores = {}
        nombre = str(data.get('nombre', '')).strip()
        duracion = data.get('duracion_meses')
        descripcion = str(data.get('descripcion', '')).strip()

        if not nombre:
            errores['nombre'] = 'El nombre es requerido.'
        elif len(nombre) < 3:
            errores['nombre'] = 'El nombre debe tener al menos 3 caracteres.'

        if duracion is None:
            errores['duracion_meses'] = 'La duración en meses es requerida.'
        else:
            try:
                duracion = int(duracion)
                if duracion <= 0:
                    errores['duracion_meses'] = 'La duración debe ser mayor a 0.'
                elif duracion > 60:
                    errores['duracion_meses'] = 'La duración no puede superar 60 meses.'
            except (ValueError, TypeError):
                errores['duracion_meses'] = 'Ingresa un número entero válido.'

        if errores:
            return Response({'errores': errores_response(errores)}, status=status.HTTP_400_BAD_REQUEST)

        col = get_collection('modalidades')
        if col.find_one({'nombre': {'$regex': f'^{nombre}$', '$options': 'i'}}):
            return Response({'errores': {'nombre': 'Ya existe una modalidad con ese nombre.'}},
                            status=status.HTTP_400_BAD_REQUEST)

        doc = {'nombre': nombre, 'duracion_meses': duracion, 'descripcion': descripcion}
        result = col.insert_one(doc)
        doc['id'] = str(result.inserted_id)
        doc.pop('_id', None)
        return Response(doc, status=status.HTTP_201_CREATED)


class ModalidadDetail(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, pk):
        try:
            return get_collection('modalidades').find_one({'_id': ObjectId(pk)})
        except (InvalidId, Exception):
            return None

    def get(self, request, pk):
        doc = self._get(pk)
        if not doc:
            return Response({'error': 'Modalidad no encontrada.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(_fmt(doc))

    def put(self, request, pk):
        doc = self._get(pk)
        if not doc:
            return Response({'error': 'Modalidad no encontrada.'}, status=status.HTTP_404_NOT_FOUND)
        data = request.data
        errores = {}
        nombre = str(data.get('nombre', '')).strip()
        duracion = data.get('duracion_meses')

        if not nombre:
            errores['nombre'] = 'El nombre es requerido.'
        if duracion is None:
            errores['duracion_meses'] = 'La duración es requerida.'
        else:
            try:
                duracion = int(duracion)
                if duracion <= 0 or duracion > 60:
                    errores['duracion_meses'] = 'La duración debe estar entre 1 y 60 meses.'
            except (ValueError, TypeError):
                errores['duracion_meses'] = 'Ingresa un número entero válido.'
        if errores:
            return Response({'errores': errores_response(errores)}, status=status.HTTP_400_BAD_REQUEST)

        update = {'nombre': nombre, 'duracion_meses': duracion,
                  'descripcion': str(data.get('descripcion', '')).strip()}
        get_collection('modalidades').update_one({'_id': ObjectId(pk)}, {'$set': update})
        update['id'] = pk
        return Response(update)

    def patch(self, request, pk):
        doc = self._get(pk)
        if not doc:
            return Response({'error': 'Modalidad no encontrada.'}, status=status.HTTP_404_NOT_FOUND)
        update = {}
        if 'nombre' in request.data:
            update['nombre'] = str(request.data['nombre']).strip()
        if 'duracion_meses' in request.data:
            update['duracion_meses'] = int(request.data['duracion_meses'])
        if 'descripcion' in request.data:
            update['descripcion'] = str(request.data['descripcion']).strip()
        if update:
            get_collection('modalidades').update_one({'_id': ObjectId(pk)}, {'$set': update})
        doc.update(update)
        return Response(_fmt(doc))

    def delete(self, request, pk):
        doc = self._get(pk)
        if not doc:
            return Response({'error': 'Modalidad no encontrada.'}, status=status.HTTP_404_NOT_FOUND)
        get_collection('modalidades').delete_one({'_id': ObjectId(pk)})
        return Response({'mensaje': 'Modalidad eliminada correctamente.'}, status=status.HTTP_200_OK)