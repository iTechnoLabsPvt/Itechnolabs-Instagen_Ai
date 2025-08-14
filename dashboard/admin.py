from django.contrib import admin
from dashboard.models import LLMModels, ChatBotModel

class LLMModelsAdmin(admin.ModelAdmin):
    list_display = ('name', 'api_name', 'provider')
    list_filter = ('provider',)
    
admin.site.register(LLMModels, LLMModelsAdmin)

class ChatBotModelAdmin(admin.ModelAdmin):
    list_display = ('chatbot_name', 'chatbot_of', 'llm_model','chatbot_pipeline','no_of_runs')
    list_filter = ('llm_model',)

admin.site.register(ChatBotModel, ChatBotModelAdmin)
