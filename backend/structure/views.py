from django.db.models import ProtectedError
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Building, Zone
from .serializers import BuildingSerializer, ZoneSerializer

# QUEDA COMO EJEMPLO:
# class BuildingListView(APIView):
#     def get(self, request):
#         buildings = Building.objects.all()
#         serializer = BuildingSerializer(buildings, many=True)
#         return Response(serializer.data)

#     def post(self, request):
#         serializer = BuildingSerializer(data=request.data)
#         if serializer.is_valid():
#             serializer.save()
#             return Response(serializer.data, status=status.HTTP_201_CREATED)
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class BuildingListView(generics.ListCreateAPIView):
    queryset = Building.objects.all()
    serializer_class = BuildingSerializer

class BuildingDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Building.objects.all()
    serializer_class = BuildingSerializer


class ZoneListView(APIView):
    def get(self, request):
        zones = Zone.objects.all()
        serializer = ZoneSerializer(zones, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = ZoneSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ZoneDetailView(APIView):
    def get(self, request, pk):
        zone = get_object_or_404(Zone, pk=pk)
        serializer = ZoneSerializer(zone)
        return Response(serializer.data)

    def put(self, request, pk):
        zone = get_object_or_404(Zone, pk=pk)
        serializer = ZoneSerializer(zone, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        zone = get_object_or_404(Zone, pk=pk)
        try:
            zone.delete()
        except ProtectedError:
            return Response(
                {"detail": "Cannot delete a zone that has buildings."},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)
