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

ESTADOS_VALIDOS = [
    'propuesta', 'en_revision', 'aprobado',
    'en_desarrollo', 'sustentacion', 'finalizado', 'rechazado',
]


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


def _usuario_resumen(uid):
    try:
        u = Usuario.objects.get(pk=int(uid))
        return {'id': u.id, 'nombre': u.nombre, 'apellido': u.apellido,
                'email': u.email, 'rol': u.rol, 'identificacion': u.identificacion}
    except (Usuario.DoesNotExist, ValueError, TypeError):
        return None


def _modalidad_resumen(mid):
    try:
        doc = get_collection('modalidades').find_one({'_id': ObjectId(mid)})
        if doc:
            return {'id': str(doc['_id']), 'nombre': doc['nombre'],
                    'duracion_meses': doc.get('duracion_meses')}
    except Exception:
        pass
    return None


def _enrich(doc):
    doc['id'] = str(doc.pop('_id'))
    doc['modalidad_detalle']    = _modalidad_resumen(doc.get('modalidad_id', ''))
    doc['estudiantes_detalle']  = [
        r for r in (_usuario_resumen(uid) for uid in doc.get('estudiantes_ids', [])) if r
    ]
    doc['asesor_detalle']       = _usuario_resumen(doc.get('asesor_id'))
    doc['jurado_detalle']       = _usuario_resumen(doc.get('jurado_id'))
    doc['coordinador_detalle']  = _usuario_resumen(doc.get('coordinador_id'))
    doc['director_detalle']     = _usuario_resumen(doc.get('director_id'))
    return doc


class ProyectoListCreate(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        col = get_collection('proyectos')
        filtro = {}
        estado = request.query_params.get('estado')
        modalidad_id = request.query_params.get('modalidad_id')
        estudiante_id = request.query_params.get('estudiante_id')

        if estado:
            if estado not in ESTADOS_VALIDOS:
                return Response({'error': f'Estado inválido. Opciones: {", ".join(ESTADOS_VALIDOS)}'}, status=400)
            filtro['estado'] = estado
        if modalidad_id:
            filtro['modalidad_id'] = modalidad_id
        if estudiante_id:
            filtro['estudiantes_ids'] = int(estudiante_id)
        coordinador_id = request.query_params.get('coordinador_id')
        if coordinador_id:
            try:
                filtro['coordinador_id'] = int(coordinador_id)
            except (ValueError, TypeError):
                pass
        jurado_id_q = request.query_params.get('jurado_id')
        if jurado_id_q:
            try:
                filtro['jurado_id'] = int(jurado_id_q)
            except (ValueError, TypeError):
                pass

        docs = [_enrich(d) for d in col.find(filtro).sort('fecha_creacion', -1)]
        return Response(_paginate(docs, request))

    def post(self, request):
        data = request.data
        errores = {}

        titulo = str(data.get('titulo', '')).strip()
        modalidad_id = str(data.get('modalidad_id', '')).strip()
        estudiantes_ids = data.get('estudiantes_ids', [])
        asesor_id = data.get('asesor_id')
        jurado_id = data.get('jurado_id')
        director_id = data.get('director_id')
        coordinador_id = data.get('coordinador_id')
        estado = data.get('estado', 'propuesta')
        descripcion = str(data.get('descripcion', '')).strip()

        if not titulo or len(titulo) < 5:
            errores['titulo'] = 'El título es requerido y debe tener al menos 5 caracteres.'
        if not modalidad_id:
            errores['modalidad_id'] = 'La modalidad es requerida.'
        elif not _modalidad_resumen(modalidad_id):
            errores['modalidad_id'] = 'La modalidad seleccionada no existe.'
        if not estudiantes_ids:
            errores['estudiantes_ids'] = 'Debe incluir al menos un estudiante.'
        elif len(estudiantes_ids) > 5:
            errores['estudiantes_ids'] = 'No puede haber más de 5 estudiantes.'
        else:
            ESTADOS_ACTIVOS = ['propuesta', 'en_revision', 'aprobado', 'en_desarrollo', 'sustentacion']
            ids_int = [int(e) for e in estudiantes_ids]
            conflicto = get_collection('proyectos').find_one({
                'estudiantes_ids': {'$in': ids_int},
                'estado': {'$in': ESTADOS_ACTIVOS},
            })
            if conflicto:
                ocupados = [i for i in ids_int if i in conflicto.get('estudiantes_ids', [])]
                nombres = [u['nombre'] + ' ' + u['apellido']
                           for uid in ocupados
                           for u in [_usuario_resumen(uid)] if u]
                errores['estudiantes_ids'] = (
                    f'El/los estudiante(s) {", ".join(nombres)} ya pertenece(n) a otro proyecto activo.'
                )
        if estado not in ESTADOS_VALIDOS:
            errores['estado'] = f'Estado inválido. Opciones: {", ".join(ESTADOS_VALIDOS)}'
        if asesor_id and jurado_id:
            try:
                if int(asesor_id) == int(jurado_id):
                    errores['jurado_id'] = 'El jurado no puede ser la misma persona que el asesor.'
            except (ValueError, TypeError):
                pass

        if errores:
            return Response({'errores': errores_response(errores)}, status=status.HTTP_400_BAD_REQUEST)

        ahora = datetime.now(timezone.utc)
        doc = {
            'titulo': titulo,
            'descripcion': descripcion,
            'modalidad_id': modalidad_id,
            'estudiantes_ids': [int(e) for e in estudiantes_ids],
            'asesor_id': int(asesor_id) if asesor_id else None,
            'jurado_id': int(jurado_id) if jurado_id else None,
            'director_id': int(director_id) if director_id else None,
            'coordinador_id': int(coordinador_id) if coordinador_id else None,
            'estado': estado,
            'fecha_creacion': ahora,
            'fecha_actualizacion': ahora,
        }
        result = get_collection('proyectos').insert_one(doc)
        doc['_id'] = result.inserted_id
        return Response(_enrich(doc), status=status.HTTP_201_CREATED)


class ProyectoDetail(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, pk):
        try:
            return get_collection('proyectos').find_one({'_id': ObjectId(pk)})
        except (InvalidId, Exception):
            return None

    def get(self, request, pk):
        doc = self._get(pk)
        if not doc:
            return Response({'error': 'Proyecto no encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(_enrich(doc))

    def put(self, request, pk):
        doc = self._get(pk)
        if not doc:
            return Response({'error': 'Proyecto no encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        data = request.data
        errores = {}

        titulo = str(data.get('titulo', '')).strip()
        estado = data.get('estado', 'propuesta')
        estudiantes_ids = data.get('estudiantes_ids', [])
        asesor_id = data.get('asesor_id')
        jurado_id = data.get('jurado_id')
        director_id = data.get('director_id')
        coordinador_id = data.get('coordinador_id')

        if not titulo or len(titulo) < 5:
            errores['titulo'] = 'El título es requerido y debe tener al menos 5 caracteres.'
        if not estudiantes_ids:
            errores['estudiantes_ids'] = 'Debe incluir al menos un estudiante.'
        else:
            ESTADOS_ACTIVOS = ['propuesta', 'en_revision', 'aprobado', 'en_desarrollo', 'sustentacion']
            ids_int = [int(e) for e in estudiantes_ids]
            conflicto = get_collection('proyectos').find_one({
                '_id': {'$ne': ObjectId(pk)},
                'estudiantes_ids': {'$in': ids_int},
                'estado': {'$in': ESTADOS_ACTIVOS},
            })
            if conflicto:
                ocupados = [i for i in ids_int if i in conflicto.get('estudiantes_ids', [])]
                nombres = [u['nombre'] + ' ' + u['apellido']
                           for uid in ocupados
                           for u in [_usuario_resumen(uid)] if u]
                errores['estudiantes_ids'] = (
                    f'El/los estudiante(s) {", ".join(nombres)} ya pertenece(n) a otro proyecto activo.'
                )
        if estado not in ESTADOS_VALIDOS:
            errores['estado'] = f'Estado inválido. Opciones: {", ".join(ESTADOS_VALIDOS)}'
        if asesor_id and jurado_id:
            try:
                if int(asesor_id) == int(jurado_id):
                    errores['jurado_id'] = 'El jurado no puede ser la misma persona que el asesor.'
            except (ValueError, TypeError):
                pass
        if errores:
            return Response({'errores': errores_response(errores)}, status=status.HTTP_400_BAD_REQUEST)

        update = {
            'titulo': titulo,
            'descripcion': str(data.get('descripcion', '')).strip(),
            'modalidad_id': str(data.get('modalidad_id', doc.get('modalidad_id', ''))),
            'estudiantes_ids': [int(e) for e in estudiantes_ids],
            'asesor_id': int(asesor_id) if asesor_id else None,
            'jurado_id': int(jurado_id) if jurado_id else None,
            'director_id': int(director_id) if director_id else None,
            'coordinador_id': int(coordinador_id) if coordinador_id else None,
            'estado': estado,
            'fecha_actualizacion': datetime.now(timezone.utc),
        }
        get_collection('proyectos').update_one({'_id': ObjectId(pk)}, {'$set': update})
        doc.update(update)
        return Response(_enrich(doc))

    def patch(self, request, pk):
        doc = self._get(pk)
        if not doc:
            return Response({'error': 'Proyecto no encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        update = {k: v for k, v in request.data.items()
                  if k in ('titulo', 'descripcion', 'estado', 'modalidad_id',
                            'estudiantes_ids', 'asesor_id', 'jurado_id')}
        if 'estado' in update and update['estado'] not in ESTADOS_VALIDOS:
            return Response({'errores': {'estado': 'Estado inválido.'}}, status=400)
        update['fecha_actualizacion'] = datetime.now(timezone.utc)
        get_collection('proyectos').update_one({'_id': ObjectId(pk)}, {'$set': update})
        doc.update(update)
        return Response(_enrich(doc))

    def delete(self, request, pk):
        doc = self._get(pk)
        if not doc:
            return Response({'error': 'Proyecto no encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        get_collection('proyectos').delete_one({'_id': ObjectId(pk)})
        return Response({'mensaje': 'Proyecto eliminado correctamente.'}, status=status.HTTP_200_OK)