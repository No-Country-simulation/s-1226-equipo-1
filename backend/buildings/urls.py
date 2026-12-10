from rest_framework.routers import DefaultRouter

from .views import BuildingViewSet

router = DefaultRouter()
router.register("buildings", BuildingViewSet)

urlpatterns = router.urls
