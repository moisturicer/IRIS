from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RecordViewSet, DownloadRequestViewSet, DeleteRequestViewSet, ResearchPerformanceView
from . import views_reference

router = DefaultRouter()
router.register(r"", RecordViewSet, basename="record")

urlpatterns = [
    # Before the router, whose detail route would read "performance" as an id.
    path("performance/", ResearchPerformanceView.as_view(), name="research-performance"),
    path("", include(router.urls)),
    path("download-requests/", include([
        path("", DownloadRequestViewSet.as_view({"get": "list", "post": "create"}), name="download-requests"),
        path("mine/", DownloadRequestViewSet.as_view({"get": "mine"}), name="download-requests-mine"),
        path("<int:pk>/", DownloadRequestViewSet.as_view({"get": "retrieve", "patch": "partial_update"}), name="download-request-detail"),
        path("<int:pk>/approve/", DownloadRequestViewSet.as_view({"post": "approve"}), name="download-request-approve"),
        path("<int:pk>/decline/", DownloadRequestViewSet.as_view({"post": "decline"}), name="download-request-decline"),
        path("<int:pk>/revoke/", DownloadRequestViewSet.as_view({"post": "revoke"}), name="download-request-revoke"),
        path("<int:pk>/cancel/", DownloadRequestViewSet.as_view({"post": "cancel"}), name="download-request-cancel"),
    ])),
    path("delete-requests/", include([
        # Read and decided only: a request is raised by DELETE /records/<id>/ (IR-496).
        path("", DeleteRequestViewSet.as_view({"get": "list"}), name="delete-requests"),
        path("counts/", DeleteRequestViewSet.as_view({"get": "counts"}), name="delete-requests-counts"),
        path("<int:pk>/", DeleteRequestViewSet.as_view({"get": "retrieve"}), name="delete-request-detail"),
        path("<int:pk>/approve/", DeleteRequestViewSet.as_view({"post": "approve"}), name="delete-request-approve"),
        path("<int:pk>/decline/", DeleteRequestViewSet.as_view({"post": "decline"}), name="delete-request-decline"),
    ])),
    # Reference data
    path("classifications/", views_reference.ClassificationListView.as_view(), name="classifications"),
    path("psced-classifications/", views_reference.PSCEDListView.as_view(), name="psced"),
    path("record-types/", views_reference.RecordTypeListView.as_view(), name="record-types"),
]
