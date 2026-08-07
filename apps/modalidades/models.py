from django.db import models


class Modalidad(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    duracion_meses = models.PositiveIntegerField()
    descripcion = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'modalidades'
        verbose_name = 'Modalidad'
        verbose_name_plural = 'Modalidades'

    def __str__(self):
        return self.nombre