"""
Ejecutar con: python seed_data.py
Crea usuarios en SQLite y datos de prueba en MongoDB Atlas.
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from datetime import datetime, timezone
from apps.usuarios.models import Usuario
from config.mongo_client import get_collection

# ─── LIMPIAR DATOS ANTERIORES ───────────────────────────────────────────────
print('Limpiando datos anteriores...')
get_collection('modalidades').drop()
get_collection('proyectos').drop()
get_collection('etapas').drop()
get_collection('notificaciones').drop()
Usuario.objects.all().delete()

# ─── USUARIOS (SQLite) ───────────────────────────────────────────────────────
print('Creando usuarios...')

director = Usuario.objects.create_user(
    email='director@grado.com', password='Admin1234',
    nombre='Roberto', apellido='Méndez',
    identificacion='1020304049', rol='director'
)
coordinador = Usuario.objects.create_user(
    email='coordinador@grado.com', password='Admin1234',
    nombre='Carlos', apellido='Rodríguez',
    identificacion='1020304050', rol='coordinador'
)
asesor1 = Usuario.objects.create_user(
    email='asesor1@grado.com', password='Admin1234',
    nombre='Laura', apellido='Martínez',
    identificacion='1020304051', rol='asesor'
)
asesor2 = Usuario.objects.create_user(
    email='asesor2@grado.com', password='Admin1234',
    nombre='Pedro', apellido='González',
    identificacion='1020304052', rol='asesor'
)
jurado1 = Usuario.objects.create_user(
    email='jurado1@grado.com', password='Admin1234',
    nombre='Andrés', apellido='Vargas',
    identificacion='1020304053', rol='jurado'
)
jurado2 = Usuario.objects.create_user(
    email='jurado2@grado.com', password='Admin1234',
    nombre='Sofía', apellido='Herrera',
    identificacion='1020304054', rol='jurado'
)
est1 = Usuario.objects.create_user(
    email='estudiante1@grado.com', password='Admin1234',
    nombre='Juan', apellido='López',
    identificacion='1020304055', rol='estudiante'
)
est2 = Usuario.objects.create_user(
    email='estudiante2@grado.com', password='Admin1234',
    nombre='María', apellido='Torres',
    identificacion='1020304056', rol='estudiante'
)
est3 = Usuario.objects.create_user(
    email='estudiante3@grado.com', password='Admin1234',
    nombre='Diego', apellido='Ramírez',
    identificacion='1020304057', rol='estudiante'
)
est4 = Usuario.objects.create_user(
    email='estudiante4@grado.com', password='Admin1234',
    nombre='Valentina', apellido='Castro',
    identificacion='1020304058', rol='estudiante'
)

print(f'  Usuarios creados: {Usuario.objects.count()}')

# ─── MODALIDADES (MongoDB) ───────────────────────────────────────────────────
print('Creando modalidades en MongoDB...')
col_mod = get_collection('modalidades')

m1 = col_mod.insert_one({
    'nombre': 'Seminario de Grado',
    'duracion_meses': 6,
    'descripcion': 'Modalidad de grado mediante seminario de investigación aplicada.',
})
m2 = col_mod.insert_one({
    'nombre': 'Tesis de Grado',
    'duracion_meses': 12,
    'descripcion': 'Modalidad de grado mediante desarrollo de tesis con aportes originales.',
})
m3 = col_mod.insert_one({
    'nombre': 'Grupo de Investigación',
    'duracion_meses': 8,
    'descripcion': 'Modalidad de grado mediante participación activa en grupo de investigación certificado.',
})

mid1 = str(m1.inserted_id)
mid2 = str(m2.inserted_id)
mid3 = str(m3.inserted_id)
print(f'  Modalidades creadas: 3')

# ─── PROYECTOS (MongoDB) ─────────────────────────────────────────────────────
print('Creando proyectos en MongoDB...')
col_proy = get_collection('proyectos')
ahora = datetime.now(timezone.utc)

p1 = col_proy.insert_one({
    'titulo': 'Sistema de gestión de inventarios con IA',
    'descripcion': 'Desarrollo de un sistema inteligente para optimizar el control de inventarios usando machine learning.',
    'modalidad_id': mid1,
    'estudiantes_ids': [est1.id, est2.id],
    'asesor_id': asesor1.id,
    'jurado_id': jurado1.id,
    'estado': 'en_desarrollo',
    'fecha_creacion': ahora,
    'fecha_actualizacion': ahora,
})
p2 = col_proy.insert_one({
    'titulo': 'Análisis de vulnerabilidades en redes IoT',
    'descripcion': 'Investigación sobre vectores de ataque en dispositivos IoT y propuesta de mitigación.',
    'modalidad_id': mid2,
    'estudiantes_ids': [est3.id],
    'asesor_id': asesor2.id,
    'jurado_id': jurado2.id,
    'estado': 'aprobado',
    'fecha_creacion': ahora,
    'fecha_actualizacion': ahora,
})
p3 = col_proy.insert_one({
    'titulo': 'Plataforma e-learning para comunidades rurales',
    'descripcion': 'Diseño e implementación de plataforma educativa adaptada a zonas con conectividad limitada.',
    'modalidad_id': mid3,
    'estudiantes_ids': [est4.id, est1.id],
    'asesor_id': asesor1.id,
    'jurado_id': jurado2.id,
    'estado': 'propuesta',
    'fecha_creacion': ahora,
    'fecha_actualizacion': ahora,
})
p4 = col_proy.insert_one({
    'titulo': 'Modelo predictivo de deserción estudiantil',
    'descripcion': 'Construcción de modelo de predicción temprana de deserción usando datos históricos universitarios.',
    'modalidad_id': mid1,
    'estudiantes_ids': [est2.id],
    'asesor_id': asesor2.id,
    'jurado_id': jurado1.id,
    'estado': 'finalizado',
    'fecha_creacion': ahora,
    'fecha_actualizacion': ahora,
})

pid1 = str(p1.inserted_id)
pid2 = str(p2.inserted_id)
pid3 = str(p3.inserted_id)
pid4 = str(p4.inserted_id)
print(f'  Proyectos creados: 4')

# ─── ETAPAS (MongoDB) ────────────────────────────────────────────────────────
print('Creando etapas en MongoDB...')
col_etapas = get_collection('etapas')

etapas = [
    # Proyecto 1 — en_desarrollo
    {'proyecto_id': pid1, 'nombre': 'Anteproyecto', 'estado': 'aprobada',
     'descripcion': 'Documento inicial con planteamiento del problema y objetivos.',
     'observaciones': 'Aprobado en comité el 15 de marzo.'},
    {'proyecto_id': pid1, 'nombre': 'Marco teórico', 'estado': 'aprobada',
     'descripcion': 'Revisión bibliográfica y fundamentos teóricos.',
     'observaciones': ''},
    {'proyecto_id': pid1, 'nombre': 'Desarrollo del sistema', 'estado': 'en_revision',
     'descripcion': 'Implementación del módulo de inventarios con algoritmos ML.',
     'observaciones': 'Pendiente revisión del asesor.'},
    {'proyecto_id': pid1, 'nombre': 'Pruebas y validación', 'estado': 'pendiente',
     'descripcion': 'Pruebas funcionales y no funcionales del sistema.',
     'observaciones': ''},
    # Proyecto 2 — aprobado
    {'proyecto_id': pid2, 'nombre': 'Propuesta de investigación', 'estado': 'aprobada',
     'descripcion': 'Definición del alcance y metodología de investigación.',
     'observaciones': 'Aprobada con observaciones menores.'},
    {'proyecto_id': pid2, 'nombre': 'Revisión de literatura', 'estado': 'pendiente',
     'descripcion': 'Análisis de trabajos previos sobre seguridad IoT.',
     'observaciones': ''},
    # Proyecto 3 — propuesta
    {'proyecto_id': pid3, 'nombre': 'Formulación del proyecto', 'estado': 'pendiente',
     'descripcion': 'Documento de formulación y viabilidad.',
     'observaciones': ''},
    # Proyecto 4 — finalizado
    {'proyecto_id': pid4, 'nombre': 'Recolección de datos', 'estado': 'aprobada',
     'descripcion': 'Extracción y limpieza de datos históricos 2018-2023.',
     'observaciones': ''},
    {'proyecto_id': pid4, 'nombre': 'Modelado y entrenamiento', 'estado': 'aprobada',
     'descripcion': 'Construcción y entrenamiento del modelo predictivo.',
     'observaciones': 'Accuracy final: 87.3%'},
    {'proyecto_id': pid4, 'nombre': 'Sustentación final', 'estado': 'aprobada',
     'descripcion': 'Presentación ante jurado calificador.',
     'observaciones': 'Calificación: 4.6/5.0 — Aprobado con honores.'},
]

for e in etapas:
    e['fecha_creacion'] = ahora
    e['fecha_actualizacion'] = ahora

col_etapas.insert_many(etapas)
print(f'  Etapas creadas: {len(etapas)}')

# ─── NOTIFICACIONES (MongoDB) ────────────────────────────────────────────────
print('Creando notificaciones en MongoDB...')
col_notif = get_collection('notificaciones')

notificaciones = [
    {'usuario_id': est1.id, 'mensaje': 'Tu proyecto "Sistema de gestión de inventarios" ha avanzado a la etapa de desarrollo.', 'leida': False},
    {'usuario_id': est1.id, 'mensaje': 'El asesor Laura Martínez ha revisado tu marco teórico. Revisar observaciones.', 'leida': True},
    {'usuario_id': est2.id, 'mensaje': 'Has sido agregado al proyecto "Modelo predictivo de deserción estudiantil".', 'leida': False},
    {'usuario_id': est3.id, 'mensaje': 'Tu proyecto ha sido aprobado por el comité. Puedes iniciar la fase de desarrollo.', 'leida': False},
    {'usuario_id': est4.id, 'mensaje': 'Recuerda entregar el documento de formulación del proyecto antes del viernes.', 'leida': False},
    {'usuario_id': asesor1.id, 'mensaje': 'Tienes una etapa pendiente de revisión en el proyecto de Juan López.', 'leida': False},
    {'usuario_id': asesor2.id, 'mensaje': 'El estudiante Diego Ramírez ha subido avances al proyecto IoT.', 'leida': True},
    {'usuario_id': jurado1.id, 'mensaje': 'Fuiste asignado como jurado del proyecto "Análisis de vulnerabilidades en redes IoT".', 'leida': False},
    {'usuario_id': coordinador.id, 'mensaje': 'Hay 2 proyectos en estado "propuesta" pendientes de revisión.', 'leida': False},
    {'usuario_id': coordinador.id, 'mensaje': 'El proyecto "Modelo predictivo" fue finalizado exitosamente.', 'leida': True},
]

for n in notificaciones:
    n['fecha_creacion'] = ahora

col_notif.insert_many(notificaciones)
print(f'  Notificaciones creadas: {len(notificaciones)}')

# ─── RESUMEN FINAL ───────────────────────────────────────────────────────────
print('\n' + '='*55)
print('DATOS DE PRUEBA CREADOS EXITOSAMENTE')
print('='*55)
print('\nUSUARIOS (contraseña para todos: Admin1234)')
print(f'  director@grado.com      -> Director     (id={director.id})')
print(f'  coordinador@grado.com   -> Coordinador (id={coordinador.id})')
print(f'  asesor1@grado.com       -> Asesor       (id={asesor1.id})')
print(f'  asesor2@grado.com       -> Asesor       (id={asesor2.id})')
print(f'  jurado1@grado.com       -> Jurado       (id={jurado1.id})')
print(f'  jurado2@grado.com       -> Jurado       (id={jurado2.id})')
print(f'  estudiante1@grado.com   -> Estudiante   (id={est1.id})')
print(f'  estudiante2@grado.com   -> Estudiante   (id={est2.id})')
print(f'  estudiante3@grado.com   -> Estudiante   (id={est3.id})')
print(f'  estudiante4@grado.com   -> Estudiante   (id={est4.id})')
print(f'\nMONGODB Atlas — base de datos: saminario_tra')
print(f'  modalidades:    3 documentos')
print(f'  proyectos:      4 documentos')
print(f'  etapas:         {len(etapas)} documentos')
print(f'  notificaciones: {len(notificaciones)} documentos')
print('\nIDs de modalidades:')
print(f'  Seminario de Grado:       {mid1}')
print(f'  Tesis de Grado:           {mid2}')
print(f'  Grupo de Investigación:   {mid3}')
print('\nIDs de proyectos:')
print(f'  Sistema de inventarios:   {pid1}')
print(f'  Vulnerabilidades IoT:     {pid2}')
print(f'  Plataforma e-learning:    {pid3}')
print(f'  Modelo predictivo:        {pid4}')
print('='*55)