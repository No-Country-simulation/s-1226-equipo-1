from django.urls import path

from .views import PackageDeliveryView, PackageDetailView, PackageListCreateView

urlpatterns = [
    path("packages/", PackageListCreateView.as_view(), name="package-list"),
    path("packages/<int:pk>/", PackageDetailView.as_view(), name="package-detail"),
    path(
        "packages/<int:pk>/deliver/",
        PackageDeliveryView.as_view(),
        name="package-deliver",
    ),
]
