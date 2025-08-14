from django.urls import path,include
from documentation import views
from . import views

app_name = "documentation"


urlpatterns = [

    path('', views.Documentation.as_view(), name='docs'),
    path('content/<str:slug>/', views.ContentView.as_view(), name='content'),
    path('topic/<str:slug>/', views.TopicView.as_view(), name='topic'),
]