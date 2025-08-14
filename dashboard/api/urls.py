from django.urls import path
from dashboard.api import views

app_name = "api"

urlpatterns = [

    # chatbot
    path('chatbot/', views.ChatBotListAPIView.as_view(), name='get_create_chatbot'),
    path('chatbot/<int:chatbot_id>/', views.ChatBotAPIView.as_view(), name='chatbot_crud'),
    path('upload-document/<int:chatbot_id>/', views.FileUploadView.as_view(), name='upload_document'),
    path('scrap-url/<int:chatbot_id>/', views.ScrapUrlView.as_view(), name='scrap_url'),
    path('test-db-connection/', views.TestDBView.as_view(), name='test_db_connection'),
    path('test-zendesk-creds/', views.TestZandeskView.as_view(), name='test_zandesk_creds'),

    # fine tune llm
    path('finetune/', views.FineTuneLLMListAPIView.as_view(), name='get_create_finetune_llm'),
    path('finetune/<int:model_id>/', views.FineTuneModelAPIView.as_view(), name='finetune_llm_crud'),
    
    # whitelisted domains
    path('allowed-domain/<int:chatbot_id>/', views.AllowedDomainApiView.as_view(), name='get_create_allowed_domains'),

    # Fetch Feedbacks
    path('feedback/<int:chatbot_id>/', views.FeedbackApiView.as_view(), name='get_feedbacks'),
    path('report/<int:chatbot_id>/', views.ReportApiView.as_view(), name='get_reports'),
]