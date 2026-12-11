from rest_framework import viewsets

from .models import Building
from .serializers import BuildingSerializer


class BuildingViewSet(viewsets.ModelViewSet):
    queryset = Building.objects.order_by("id")
    serializer_class = BuildingSerializer
