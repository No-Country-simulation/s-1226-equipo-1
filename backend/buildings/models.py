from django.db import models


class Building(models.Model):
    name = models.CharField(max_length=120)
    address = models.CharField(max_length=200)
    floors = models.PositiveIntegerField()

    def __str__(self):
        return self.name
