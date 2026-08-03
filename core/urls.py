from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('api/mpesa-callback/', views.mpesa_callback, name='mpesa_callback'),
]
