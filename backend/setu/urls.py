from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Setu operations"
admin.site.site_title = "Setu operations"
admin.site.index_title = "Accounts and profiles"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("accounts.urls")),
]
