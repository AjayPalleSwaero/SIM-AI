from django.urls import path

from . import views

urlpatterns = [
    path("evaluate_students_ideas/", views.evaluate_students_ideas),
]
