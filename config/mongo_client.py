from pymongo import MongoClient, ASCENDING, DESCENDING
from django.conf import settings

_client = None


def get_db():
    global _client
    if _client is None:
        _client = MongoClient(
            settings.MONGO_URI,
            maxPoolSize=20,
            minPoolSize=5,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
            socketTimeoutMS=10000,
            heartbeatFrequencyMS=30000,
            # Prefiere réplica más cercana para lecturas
            readPreference='nearest',
            # Comprime datos en tránsito
            compressors=['zlib'],
        )
    return _client[settings.MONGO_DB]


def get_collection(name: str):
    return get_db()[name]


def crear_indices():
    """Crea índices para acelerar las consultas frecuentes."""
    db = get_db()

    db['proyectos'].create_index([('estado', ASCENDING)])
    db['proyectos'].create_index([('modalidad_id', ASCENDING)])
    db['proyectos'].create_index([('estudiantes_ids', ASCENDING)])
    db['proyectos'].create_index([('asesor_id', ASCENDING)])
    db['proyectos'].create_index([('coordinador_id', ASCENDING)])
    db['proyectos'].create_index([('fecha_creacion', DESCENDING)])

    db['etapas'].create_index([('proyecto_id', ASCENDING)])
    db['etapas'].create_index([('estado', ASCENDING)])

    db['notificaciones'].create_index([('usuario_id', ASCENDING)])
    db['notificaciones'].create_index([('leida', ASCENDING)])
    db['notificaciones'].create_index([('fecha_creacion', DESCENDING)])

    db['modalidades'].create_index([('nombre', ASCENDING)])

    db['mensajes'].create_index([('proyecto_id', ASCENDING)])
    db['mensajes'].create_index([('remitente_id', ASCENDING)])
    db['mensajes'].create_index([('fecha_creacion', ASCENDING)])