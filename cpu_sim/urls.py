"""
URL configuration for cpu_sim app
"""
from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('api/examples/', views.list_examples, name='list_examples'),
    path('api/examples/<str:filename>/', views.load_example, name='load_example'),
]

