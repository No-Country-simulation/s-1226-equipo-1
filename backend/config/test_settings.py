from django.test import SimpleTestCase
from rest_framework import serializers


class LanguageTests(SimpleTestCase):
    def test_validation_messages_are_in_spanish(self):
        class ExampleSerializer(serializers.Serializer):
            name = serializers.CharField()

        serializer = ExampleSerializer(data={})

        self.assertFalse(serializer.is_valid())
        self.assertEqual(serializer.errors, {"name": ["Este campo es requerido."]})
