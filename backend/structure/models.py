from django.db import models



class Zone(models.Model):
    name = models.CharField(max_length=100)
    
    def __str__(self):
        return self.name

class Building(models.Model):
    name = models.CharField(max_length=120)
    address = models.CharField(max_length=200)
    floors = models.PositiveSmallIntegerField()
    zone = models.ForeignKey(Zone, on_delete=models.PROTECT, related_name="buildings")
    
    def __str__(self):
        return self.name