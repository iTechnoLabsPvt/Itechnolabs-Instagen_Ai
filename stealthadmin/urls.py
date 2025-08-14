from django.urls import path
from stealthadmin import views

app_name = "stealthadmin"

# Auth Urls
urlpatterns = [
    path('login/', views.SuperAdminLoginView.as_view(), name='superadmin_login'),
    path('', views.AdminDashboardView.as_view(), name='dashboard'),
    path('users/', views.UsersList.as_view(), name='users_list'),
    path('users/add/', views.AddUserView.as_view(), name='add_user'),
    path('users/edit/<int:user_id>', views.EditUserView.as_view(), name='edit_user'),
    path('users/delete/<int:user_id>', views.DeleteUserView.as_view(), name='delete_user'),
    path('topics/', views.ListTopicView.as_view(), name='topics'),
    path('topic/edit/<int:id>/', views.UpdateTopic.as_view(), name='edit_topics'),
    path('contents/', views.ListContentView.as_view(), name='list_content'),
    path('contents/add/', views.UpdateContentView.as_view(), name='add_content'),
    path('contents/edit/<int:id>/', views.UpdateContentView.as_view(), name='edit_content'),
    path('llm_models/', views.LLMModelListView.as_view(), name='llm_model_list'),
    path('llm_models/add/', views.CreateLLMModelView.as_view(), name='add_llm_model'),
    path('llm_models/edit/<int:model_id>', views.UpdateLLMModelView.as_view(), name='update_llm_model'),
    path('llm_models/delete/<int:model_id>', views.DeleteLLMModelView.as_view(), name='delete_llm_model'),
    path('chatbots/', views.ChatBotListView.as_view(), name='chatbot_list'),
    path('chatbots/delete/<int:chatbot_id>', views.DeleteChatBotView.as_view(), name='delete_chatbot'),
    path('logout/', views.Logout.as_view(), name='admin_logout'),
    path('feedbacks/', views.FeedbackListView.as_view(), name='feedback_list'),
    path('reports/', views.ReportListView.as_view(), name='report_list'),

    path('subscription/', views.SubsciptionListView.as_view(), name='subscription_list'),
    path('subscription/add/', views.AddSubscriptionView.as_view(), name='add_subscription'),
    path('subscription/edit/<int:plan_id>', views.EditSubscriptionView.as_view(), name='edit_subscription'),

    path('stripe/', views.StripeView.as_view(), name='stripe_crud'),
    path('keys/', views.KeysView.as_view(), name='keys_crud'),    
    path('default-models/', views.DefaultModelsView.as_view(), name='default_models_crud'),  
]