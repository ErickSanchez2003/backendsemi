from rest_framework import serializers
from .models import Archivo


class ArchivoSerializer(serializers.ModelSerializer):
    archivo_url = serializers.SerializerMethodField()

    def get_archivo_url(self, obj):
        request = self.context.get('request')
        if obj.archivo and request:
            return request.build_absolute_uri(obj.archivo.url)
        return None

    class Meta:
        model = Archivo
        fields = [
            'id', 'proyecto_id', 'archivo', 'archivo_url',
            'nombre_archivo', 'descripcion', 'fecha_subida', 'subido_por_nombre',
        ]
        read_only_fields = ['nombre_archivo', 'archivo_url', 'fecha_subida', 'subido_por_nombre']
