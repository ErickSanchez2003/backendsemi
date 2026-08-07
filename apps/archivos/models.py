from django.db import models
from django.conf import settings
from django.core.validators import FileExtensionValidator

EXTENSIONES_PERMITIDAS = [
    'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx',
    'txt', 'png', 'jpg', 'jpeg', 'zip', 'rar',
]


class Archivo(models.Model):
    proyecto_id       = models.CharField(max_length=100)
    archivo           = models.FileField(
        upload_to='archivos_proyectos/',
        validators=[FileExtensionValidator(allowed_extensions=EXTENSIONES_PERMITIDAS)],
    )
    nombre_archivo    = models.CharField(max_length=255, blank=True)
    descripcion       = models.CharField(max_length=500, blank=True)
    fecha_subida      = models.DateTimeField(auto_now_add=True)
    subido_por        = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='archivos_subidos',
    )
    subido_por_nombre = models.CharField(max_length=200, blank=True)

    class Meta:
        db_table = 'archivos'
        ordering = ['-fecha_subida']

    def save(self, *args, **kwargs):
        if not self.nombre_archivo and self.archivo:
            self.nombre_archivo = self.archivo.name.split('/')[-1]
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.nombre_archivo} — proyecto {self.proyecto_id}'
