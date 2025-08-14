from rest_framework.serializers import ModelSerializer, SerializerMethodField
from dashboard.models import ChatBotModel, FinetuneModel, ChatbotWhiteListedDomain
from chatbot.models import ChatBotResponseFeedback, ChatBotResponseReport
class ChatbotSerializer(ModelSerializer):
    class Meta:
        model = ChatBotModel
        fields = ['id', 'chatbot_name']

class FinetuneSerializer(ModelSerializer):
    class Meta:
        model = FinetuneModel
        fields = ['id', 'model_name','base_model_api_name','status','created_at', 'finished_at','provider']
        read_only_fields = ['status','created_at', 'finished_at']
        
class ChatbotWhiteListedDomainSerializer(ModelSerializer):
    
    class Meta:
        model = ChatbotWhiteListedDomain
        fields = ['id','domain']
        read_only_fields = ['id']

class ChatBotResponseFeedbackSerializer(ModelSerializer):

    chatbot_name = SerializerMethodField()
    class Meta:
        model = ChatBotResponseFeedback
        fields = ['id','input_question','output_response','chatbot_name','created_at']

    def get_chatbot_name(self, obj):
        return obj.chatbot.chatbot_name
    
class ChatBotResponseReportSerializer(ModelSerializer):

    chatbot_name = SerializerMethodField()
    class Meta:
        model = ChatBotResponseReport
        fields = ['id','input_question','output_response','chatbot_name','reported_at','report_reason']

    def get_chatbot_name(self, obj):
        return obj.chatbot.chatbot_name