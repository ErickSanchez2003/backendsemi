from rest_framework import serializers
from .models import Etapa
from apps.proyectos.models import Proyecto

ESTADOS_VALIDOS = [e[0] for e in Etapa.ESTADO_CHOICES]


class EtapaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Etapa
        fields = [
            'id', 'proyecto', 'nombre', 'descripcion',
            'estado', 'observaciones', 'fecha_creacion', 'fecha_actualizacion',
        ]
        read_only_fields = ['id', 'fecha_creacion', 'fecha_actualizacion']
        extra_kwargs = {
            'proyecto': {
                'error_messages': {
                    'required': 'El proyecto es requerido.',
                    'does_not_exist': 'El proyecto con id {pk_value} no existe.',
                    'null': 'El proyecto no puede ser nulo.',
                }
            },
            'nombre': {
                'error_messages': {
                    'blank': 'El nombre de la etapa no puede estar vacío.',
                    'required': 'El nombre es requerido.',
                    'max_length': 'El nombre no puede superar los 100 caracteres.',
                }
            },
            'estado': {
                'error_messages': {
                    'invalid_choice': '"{input}" no es un estado válido. Opciones: pendiente, en_revision, aprobada, rechazada.',
                }
            },
        }

    def validate_nombre(self, value):
        value = value.strip()
        if len(value) < 3:
            raise serializers.ValidationError('El nombre de la etapa debe tener al menos 3 caracteres.')
        return value

    def validate_proyecto(self, value):
        estados_cerrados = ['finalizado', 'rechazado']
        if value.estado in estados_cerrados:
            raise serializers.ValidationError(
                f'No se pueden agregar etapas a un proyecto con estado "{value.estado}".'
            )
        return value

    def validate(self, data):
        proyecto = data.get('proyecto') or (self.instance.proyecto if self.instance else None)
        nombre = data.get('nombre', '').strip()

        if proyecto and nombre:
            qs = Etapa.objects.filter(proyecto=proyecto, nombre__iexact=nombre)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    {'nombre': f'Ya existe una etapa con el nombre "{nombre}" en este proyecto.'}
                )
        return data