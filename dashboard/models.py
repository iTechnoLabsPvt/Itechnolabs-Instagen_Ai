from django.db import models
from home.models import UserModel
import uuid
from django.dispatch import receiver
from django.db.models.signals import pre_delete, pre_save
import os
# Create your models here.

PROVIDER_CHOICES = [
    ('openai', 'OpenAi'),
    ('mistral', 'Mistral'),
]
class LLMModels(models.Model):
    name = models.CharField(max_length=255,help_text="Model name this will be shown to user in select drop down eg: gpt-4")
    api_name = models.CharField(max_length=255,help_text="Model Api name this will be used for api communication and won't be shown to user eg: gpt-4-0613")
    provider = models.CharField(max_length=255,choices=PROVIDER_CHOICES,default="openai")

    def __str__(self):
        return self.name

def config_default_data():
    return {'chatbot_name': 'chatbot_name','existing_nodes': [],'node_name_map': {},'export' : {}}

def node_default_data():
    return {
        "freezeFileuploadNode": False,
        "show_docs" :False,
        "uploadedFiles": [],
        "freezeScrappedNode" : False,
        "show_urls" :False,
        "scrappedUrls": [],
        "freezeDbNode": False,
        "db_details": {"db_name": None, "db_username": None, "db_password": None, "db_host": None, "db_port": None},
        "mistral_llm_details": {"model": None, "instructions": None, "prompt": None, "self_reflection" : False, "temperature" : 50, "max_token" : None},
        "mistral_ft_llm_details": {"model": None, "instructions": None, "prompt": None, "self_reflection" : False, "temperature" : 50, "max_token" : None}, # here model is the endpoint for accessing ft mistral model on sagemaker
        "openai_llm_details": {"model": None, "instructions": None, "prompt": None, "self_reflection" : False, "temperature" : 50, "max_token" : None},
        "openai_ft_llm_details": {"model": None, "instructions": None, "prompt": None, "self_reflection" : False, "temperature" : 50, "max_token" : None},
        "freezeZandeskNode" : False,
        "zandesk_details" : {"email" : None, "api_token" : None, "subdomain" : None},
        "serp_api_details" : {"no_of_results" : 1}
        }

def default_chatbot_pipeline():
    return []

def twilio_config_details():
    return {
        'sid' : None,
        'auth_token':None,
        'twilio_phone_number':None,
    }

def chatbot_info_details():
    return  {
        'interface_name' : '',
        'description' : '',
        'disclaimer' : ''
    }

def user_directory_path_for_logo(instance, filename):
    return f'chatbot/chatbot_{instance.id}/logo/{filename}'

class ChatBotModel(models.Model):
        
    chatbot_name = models.CharField(max_length=255,default="Sample Chatot")
    chatbot_of = models.ForeignKey(UserModel, on_delete=models.CASCADE)
    instruction = models.TextField(blank=True)
    llm_model = models.ForeignKey(LLMModels, on_delete=models.SET_NULL,null=True)
    configuration = models.JSONField(default=config_default_data,blank=True,help_text="chatbot configuration by user")
    nodes_data = models.JSONField(default=node_default_data,blank=True,help_text="chatbot nodes data by user")
    twilio_config = models.JSONField(default=twilio_config_details,blank=True,editable=False,help_text="twilio credential by user")
    uuid = models.UUIDField(
        default=uuid.uuid4,
        help_text="Unique string for verifing chatbot",
        db_index=True
    )
    chatbot_pipeline = models.JSONField(default=default_chatbot_pipeline, blank=True, help_text="List of pipeline steps for chatbot")
    is_tested = models.BooleanField(default=False, help_text="Indicates whether the chatbot has been tested")
    no_of_runs = models.PositiveBigIntegerField(default=0)

    logo = models.ImageField(upload_to=user_directory_path_for_logo,blank=True,null=True)
    chatbot_info = models.JSONField(default=chatbot_info_details,blank=True,help_text="This saves data like chatbot interface name, disclaimer and description")

    def __str__(self):
        return f"chatbot of {self.chatbot_of} -> {self.uuid}"
    
@receiver(pre_delete, sender=ChatBotModel)
def delete_image_on_model_delete(sender, instance, **kwargs):
    if instance.logo:
        if os.path.isfile(instance.logo.path):
            os.remove(instance.logo.path)

# # Signal to delete the old image file when a ChatBotModel instance is updated with a new image
@receiver(pre_save, sender=ChatBotModel)
def delete_old_image_on_change(sender, instance, **kwargs):
    if not instance.pk:
        return False

    try:
        old_logo = ChatBotModel.objects.get(pk=instance.pk).logo
    except ChatBotModel.DoesNotExist:
        return False

    new_logo = instance.logo
    if old_logo and not old_logo == new_logo:
        if os.path.isfile(old_logo.path):
            os.remove(old_logo.path)

def user_directory_path(instance, filename):
    return f'chatbot/chatbot_{instance.doc_of.id}/docs/{filename}'

class ScrappedUrls(models.Model):
    url_of =  models.ForeignKey(ChatBotModel,on_delete=models.CASCADE)
    url = models.TextField(blank=True, null=True)
    extracted_text = models.TextField(blank=True,null=True)
    collection_name = models.CharField(max_length=255,help_text="Collection name of qdrant vector db",default="collection_name")

    def __str__(self):
        return self.url_of
    
class knowledgeBaseDoc(models.Model):
    doc_of =  models.ForeignKey(ChatBotModel,on_delete=models.CASCADE)
    doc_type = models.CharField(max_length=20,null=True,blank=True)
    file = models.FileField(upload_to=user_directory_path)
    extracted_text = models.TextField(blank=True,null=True)
    collection_name = models.CharField(max_length=255,help_text="Collection name of qdrant vector db",default="collection_name")

    def __str__(self):
        return self.doc_of
    
@receiver(pre_delete, sender=knowledgeBaseDoc)
def delete_file_on_delete(sender, instance, **kwargs):
    # Delete the associated file when the knowledgeBaseDoc instance is deleted
    if instance.file:
        if os.path.isfile(instance.file.path):
            os.remove(instance.file.path)


def user_directory_path_for_finetune(instance, filename):
    # model_id = instance.pk if instance.pk else uuid.uuid4().hex
    return f'finetune/user_{instance.model_of.id}/model_{instance.uuid}/{filename}'

class FinetuneModel(models.Model):
    model_of =  models.ForeignKey(UserModel,on_delete=models.CASCADE)
    model_name = models.CharField(max_length=255,blank=True, null=True,help_text="custom model name as per user choice, totally for internal use")
    base_model_api_name = models.CharField(max_length=255,blank=True, null=True,help_text="base model name for external use")
    csv_file = models.FileField(upload_to=user_directory_path_for_finetune,blank=True,null=True, help_text="This includes both csv and excel file")
    status = models.CharField(max_length=255,blank=True, null=True,help_text="Current status of the fine tuning job",default="initialized")
    jsonl_file = models.FilePathField(blank=True, null=True)
    finetuned_model_api_name = models.CharField(max_length=255,blank=True, null=True,help_text="finetuned model api name for api external use, this we will get after model is fine tuned, This will act as endpoint for mistral finetuned mdoels")
    
    openai_training_file = models.FilePathField(blank=True, null=True)
    openai_validation_file = models.FilePathField(blank=True, null=True)
    openai_finetune_job_id = models.CharField(max_length=500,blank=True,null=True,help_text='Openai job id for fine tuning')
    openai_training_file_id = models.CharField(max_length=500,blank=True,null=True,help_text='Openai file id for training data set')
    openai_validation_file_id = models.CharField(max_length=500,blank=True,null=True,help_text='Openai file id for validation data set')
    openai_result_files = models.TextField(blank=True,null=True,help_text='list of resultant files seperated by comma')

    mistral_training_job_id = models.CharField(max_length=500,blank=True,null=True,help_text='Mistral finetune training job id, used to get the status of fine tune job in sagemaker')
    mistral_model_name = models.CharField(max_length=500,blank=True,null=True,help_text='Finetuned mistral model name, used for deleting the model from sagemaker')
    mistral_endpoint_config_name = models.CharField(max_length=500,blank=True,null=True,help_text='Fine tuned endpoint configuration name, used to delete the finetuned model endpoint from sagemkaer')
    
    deployed = models.BooleanField(default=False)
    created_at = models.PositiveBigIntegerField(blank=True,null=True)
    finished_at = models.PositiveBigIntegerField(blank=True,null=True)
    provider = models.CharField(max_length=255,choices=PROVIDER_CHOICES,default="openai")
    uuid = models.UUIDField(
        default=uuid.uuid4,
        help_text="Unique string for finetune folder generation",
        db_index=True
    )

    def __str__(self):
        return f'{self.pk} - {self.model_name}'
    
@receiver(pre_delete, sender=FinetuneModel)
def delete_csv_file_on_delete(sender, instance, **kwargs):
    # Delete the associated file when the knowledgeBaseDoc instance is deleted
    if instance.csv_file:
        if os.path.isfile(instance.csv_file.path):
            os.remove(instance.csv_file.path)

    files_to_delete = ['openai_training_file', 'openai_validation_file', 'jsonl_file']
    
    for field_name in files_to_delete:
        file_field = getattr(instance, field_name)
        if file_field:
            # file_path = file_field.path
            if os.path.isfile(file_field):
                os.remove(file_field)
                
                
class ChatbotWhiteListedDomain(models.Model):
    domain_of =  models.ForeignKey(ChatBotModel,on_delete=models.CASCADE)
    domain = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.domain
    

    