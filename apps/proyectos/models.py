from django.db import models
from django.conf import settings


class Proyecto(models.Model):
    ESTADO_CHOICES = [
        ('propuesta', 'Propuesta'),
        ('en_revision', 'En Revisión'),
        ('aprobado', 'Aprobado'),
        ('en_desarrollo', 'En Desarrollo'),
        ('sustentacion', 'Sustentación'),
        ('finalizado', 'Finalizado'),
        ('rechazado', 'Rechazado'),
    ]

    titulo = models.CharField(max_length=255)
    descripcion = models.TextField(blank=True, null=True)
    modalidad = models.ForeignKey(
        'modalidades.Modalidad', on_delete=models.PROTECT, related_name='proyectos'
    )
    estudiantes = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='proyectos_estudiante',
        blank=False,
        limit_choices_to={'rol': 'estudiante'},
    )
    asesor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='proyectos_asesor',
        limit_choices_to={'rol': 'asesor'},
    )
    jurado = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='proyectos_jurado',
        limit_choices_to={'rol': 'jurado'},
    )
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='propuesta')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'proyectos'
        verbose_name = 'Proyecto'
        verbose_name_plural = 'Proyectos'

    def __str__(self):
        return self.titulo