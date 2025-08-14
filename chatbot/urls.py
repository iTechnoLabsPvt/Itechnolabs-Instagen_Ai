
from . import views
from django.conf import settings
from django.conf.urls.static import static
from django.urls import path

app_name = "chatbot"

#chatbot urls
urlpatterns = [
    path('<uuid:chatbot_uuid>/', views.ChatBotView.as_view(), name='chat'),
    path('popup/<uuid:chatbot_uuid>/', views.PopUpChatbotView.as_view(), name='pop_up'),
    path('<uuid>/script.js', views.load_chatbot_script, name='load_chatbot_script'),
    path('whatsapp/<uuid:chatbot_uuid>/', views.Whatsapp.as_view(), name='whatsapp'),
    path('api/<uuid:chatbot_uuid>/', views.ChatbotAPIView.as_view(), name='api'),
    path('submit_feedback/', views.SubmitFeedbackView.as_view(), name='submit_feedback'),
    path('report_response/', views.ReportMessageView.as_view(), name='report_message'),
]


if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)




