from django.test import TestCase
from django.contrib import admin
from django.apps import apps
import registration.admin

class TestAdminRegistration(TestCase):
    def test_all_registration_models_registered(self):
        """
        Vérifie que tous les modèles de l'application 'registration' 
        sont correctement enregistrés dans l'admin Django.
        """
        app_label = 'registration'
        app_config = apps.get_app_config(app_label)
        models_dict = app_config.models

        if not models_dict:
            self.fail(f"Aucun modèle trouvé dans l'application '{app_label}'.")

        for model_name, model_class in models_dict.items():
            with self.subTest(model=model_name):
                self.assertIn(
                    model_class, 
                    admin.site._registry, 
                    f"Le modèle '{model_name}' n'est pas enregistré dans l'admin."
                )
