from django.apps import AppConfig


class AutenticacionConfig(AppConfig):
    name = 'apps.autenticacion'

    def ready(self):
        try:
            from config.mongo_client import get_db, crear_indices
            get_db().command('ping')
            crear_indices()
        except Exception:
            pass