from django.urls import path,include
from dashboard import views
from django.conf import settings
from django.conf.urls.static import static

app_name = "dashboard"

# Auth Urls
urlpatterns = [
    path('', views.Dashboard.as_view(), name='home'),
    path('change-password/', views.ChangePasswordView.as_view(), name='change_password'),
    path('profile/', views.ProfileView.as_view(), name='profile'),

    path('chatbot/<int:pk>/', views.ComposeChatBotView.as_view(), name='compose_chatbot'),
    path('chatbot/<int:pk>/export/chat-interface/options/', views.ChatExportOptions.as_view(), name='export_options'),
    path('chatbot/<int:pk>/export/chat-interface/general/', views.ChatBotInfo.as_view(), name='chatbot_info'),
    path('chatbot/<int:pk>/whatsapp/chat-interface/options/', views.WhatsappExportOptions.as_view(), name='whatsapp_options'),
    
    path('finetune/', views.FinetuneLlmIndexView.as_view(), name='finetune'),
    path('chatbot-analytics/', views.ChatBotFeedbackReportView.as_view(), name='chatbot_analytics'),
    
    path('api/', include('dashboard.api.urls')),   
]

# stripe
urlpatterns += [
    path('subscribe/', views.SubscribeView.as_view(), name='subscribe'),
    path('buy-subscription/<int:plan_id>/', views.BuySubscribeView.as_view(), name='buy_subscription'),
    path('confirm-subscription/', views.ConfirmSubscribeView.as_view(), name='confirm_subscription'),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
