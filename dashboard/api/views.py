from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser
from dashboard.chatbot_data import available_templates
import json
from typing import Tuple,Dict,List
from rest_framework import status
from stealth_ai.settings import (
    OPENAI_API_KEY,
    AWS_ACCESS_KEY,
    AWS_REGION_NAME,
    AWS_SECRET_KEY
    )

from dashboard.utils import (
    test_db_connection,
    create_qdrant_collection,
    delete_qdrant_collection,
    validate_openai_csv_file,
    check_openai_finetune_status,
    get_openai_finetune_events,
    check_zendesk_credentials,
    validate_mistral_csv_file,
    check_mistral_finetune_status
)

from chatbot.models import ChatBotResponseFeedback, ChatBotResponseReport

from dashboard.models import (
    ChatBotModel,
    knowledgeBaseDoc,
    ScrappedUrls, 
    FinetuneModel,
    ChatbotWhiteListedDomain
)

from dashboard.api.serializers import (
    ChatbotSerializer,
    FinetuneSerializer,
    ChatbotWhiteListedDomainSerializer,
    ChatBotResponseFeedbackSerializer,
    ChatBotResponseReportSerializer
)

"""_api_module_ ChatBot Dashboard

Below code if for chatbot screen
"""
class ChatBotListAPIView(APIView):

    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]
    
    def get(self, request, format=None):
        user = request.user
        projects = ChatBotModel.objects.filter(chatbot_of=user)
        serializer = ChatbotSerializer(projects, many=True)
        return Response(serializer.data)

    def post(self, request, format=None):

        user = request.user
        chatbot_count = ChatBotModel.objects.filter(chatbot_of=user).count()

        if not user.have_subscription and chatbot_count == 1:
            return Response({"message":"You can only create one chatbot with free account, to create more subscribe"}, status=status.HTTP_402_PAYMENT_REQUIRED)
        
        if user.have_subscription and user.subscription and chatbot_count >= user.subscription.no_of_chatbots:
            return Response({"message":f"You can only create {user.subscription.no_of_chatbots} chatbots with {user.subscription} plan, please upgrade your subscription."}, status=status.HTTP_402_PAYMENT_REQUIRED)

        serializer = ChatbotSerializer(data=request.data)
        
        template_name = request.data['template']
        template_file = f'dashboard/chatbot_templates/{template_name}.json'
        
        if not template_name in available_templates.keys(): # or not os.path.exists(template_file):
            return Response({'message':'Select a valid Template'}, status=status.HTTP_400_BAD_REQUEST)
        
        if serializer.is_valid():
            with open(template_file, 'r') as file:
                template_json = json.load(file)
        
            serializer.save(chatbot_of=request.user,configuration=template_json)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ChatBotAPIView(APIView):

    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def validate_node_connections(self, nodes: Dict) -> Tuple[bool,List,str]:
        """
        Validate notes connections, return validity , reduced steps and error message
        """

        valid_connections = True
        steps = []
        error_message = ""
        # Find the input node
        input_node = next((node for node_id, node in nodes.items() if 'input' in node['name'].lower()), None)
        if input_node:
            # Traverse connections to determine steps
            current_node = input_node
            steps.append('input')
            while True:
                # Get the connected node
                output_connection = current_node.get('outputs', {}).get('output_1', {}).get('connections', [])

                if output_connection:
                    if len(output_connection) > 1:
                        sub_steps = []
                        for i in range(0,len(output_connection)):
                            next_node_id = output_connection[i]['node']
                            next_node = nodes.get(next_node_id)
                            if next_node:
                                
                                sub_steps.append(next_node['name'])
                                current_node = next_node
                        steps.append(sub_steps)
                            
                    else:
                        next_node_id = output_connection[0]['node']
                        next_node = nodes.get(next_node_id)
                        if next_node:
                            
                            steps.append(next_node['name'])
                            current_node = next_node
                        else:
                            # Check if the current node is the "output" node
                            if current_node['name'].lower() != 'output':
                                error_message = 'Invalid node connections: Please connect an output node'
                                valid_connections = False
                            break
               
                else:

                    if current_node['name'].lower() == 'input':
                        error_message = 'Invalid node connections: Please connect an input node'
                        valid_connections = False
                        break
                    # Check if the current node is the "output" node
                    elif current_node['name'].lower() != 'output':
                        error_message = 'Invalid node connections: Please connect an output node'
                        valid_connections = False
                    break
        else:
            valid_connections = False
            error_message = "Please Provide Input"

        return valid_connections, error_message , steps
    
    def get(self, request, chatbot_id, format=None):
        """
        Get the chatbot configuration and node data to build drawflow nodes in chatbot compose screen
        """
        user = request.user
        chatbot = ChatBotModel.objects.get(pk=chatbot_id,chatbot_of=user)
        return Response({
            'configuration' : chatbot.configuration,
            'nodes_data' : chatbot.nodes_data
        })
    
    def post(self, request, chatbot_id, format=None):
        """
        Works with `Create Chatbot` button on compose screen, pre check and build the final chatbot
        """
        data = request.data
        user = request.user

        try:
            chatbot = ChatBotModel.objects.get(pk=chatbot_id, chatbot_of=user)
        except ChatBotModel.DoesNotExist:
            return Response({'message': 'Chatbot not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'message': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        configuration = chatbot.configuration
        nodes = configuration['export']['drawflow']['Home']['data']

        valid_connections,error_message,steps = self.validate_node_connections(nodes=nodes)
      
        if not valid_connections:
            # ChatBotModel.objects.filter(pk=chatbot_id, chatbot_of=user).update(is_tested=False)
            chatbot.is_tested = False
            chatbot.save()
            data['message'] = error_message
            return Response(data, status=status.HTTP_400_BAD_REQUEST)
        
        if steps:
            # ChatBotModel.objects.filter(pk=chatbot_id, chatbot_of=user).update(is_tested=True,chatbot_pipeline=steps)
            chatbot.is_tested = True
            chatbot.chatbot_pipeline = steps
            chatbot.save()
            data['message'] = 'Chatbot Tested and Published Successfully'
            return Response(data, status=status.HTTP_200_OK)

        data['message'] = 'Invalid Node Connections'
        return Response(data, status=status.HTTP_400_BAD_REQUEST)
    
    def patch(self, request, chatbot_id, format=None):
        """
        Works with `Save Chatbot` button on compose chatbot screen, save chatbot nodes data (nodes internal data) 
        and configuration data (html data to built drawflow nodes)
        """      

        user = request.user
        data = request.data
        
        configuration = data.get('configuration',{})
        nodes_data = data.get('nodes_data',{})
        
        chatbot_name = configuration.get('chatbot_name','chatbot')
                
        chatbot = ChatBotModel.objects.get(pk=chatbot_id,chatbot_of=user)
        chatbot.chatbot_name = chatbot_name
        chatbot.configuration = configuration
        chatbot.nodes_data = nodes_data
        chatbot.is_tested = False
        chatbot.save()
        
        return Response({'success':True})

    def delete(self, request, chatbot_id, format=None):
        """
        Delete chatbot from dashboard screen
        """
        user = request.user
        try:
            project = ChatBotModel.objects.get(pk=chatbot_id, chatbot_of=user)
        except ChatBotModel.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
        
        project.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class TestDBView(APIView):

    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, format=None):
        
        data = request.data
        required_keys = ['db_name', 'db_username', 'db_password', 'db_host', 'db_port']
        
        if all(key in data for key in required_keys):
            
            db_name = data['db_name']
            db_username = data['db_username']
            db_password = data['db_password']
            db_host = data['db_host']
            db_port = data['db_port']
            
            test_conn = test_db_connection(
                db_name=db_name,
                username=db_username,
                password=db_password,
                host=db_host,
                port=db_port)
            
            return Response({'connected': test_conn}, status = status.HTTP_200_OK if test_conn else status.HTTP_400_BAD_REQUEST)
        
        else:    
            return Response({'error': 'Missing required fields'}, status=status.HTTP_400_BAD_REQUEST)     


class TestZandeskView(APIView):

    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, format=None):
        
        data = request.data
        required_keys = ['subdomain', 'email', 'api_token']
        
        if all(key in data for key in required_keys):
            
            subdomain = data['subdomain']
            email = data['email']
            api_token = data['api_token']
            
            valid = check_zendesk_credentials(
                subdomain=subdomain,
                email=email,
                api_token=api_token
                )
            
            return Response({'valid': valid}, status = status.HTTP_200_OK if valid else status.HTTP_400_BAD_REQUEST)
        
        else:    
            return Response({'error': 'Missing required fields'}, status=status.HTTP_400_BAD_REQUEST)  
        
class FileUploadView(APIView):

    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser]

    def post(self, request, chatbot_id, format=None):
        from dashboard.tasks import async_process_file

        files_data = request.FILES.getlist('file')
                
        if len(files_data) == 0:
            return Response({'message':'Please send at lease one file'}, status=status.HTTP_400_BAD_REQUEST)
        
        chatbotObj = ChatBotModel.objects.get(pk=chatbot_id,chatbot_of=request.user)
        collection_name = f"chatbot_{chatbotObj.uuid}_docs_collection"
        create_qdrant_collection(collection_name)

        knowledgeBaseDoc.objects.filter(doc_of=chatbotObj).delete()

        file_count = 0
        for file_data in files_data:
            if not self.is_valid_file(file_data):
                return Response({'error': 'Invalid file format or size'}, status=status.HTTP_400_BAD_REQUEST)
            
            uploaded_file = knowledgeBaseDoc.objects.create(file=file_data, doc_of=chatbotObj,doc_type='pdf',collection_name=collection_name)
            # uploaded_files.append(uploaded_file.file.name)
            file_count += 1
            async_process_file.delay(uploaded_file.id,collection_name)

        return Response({'count': file_count}, status=status.HTTP_201_CREATED)
    
    def delete(self, request, chatbot_id, format=None):
        user = request.user

        try:
            chatbotObj = ChatBotModel.objects.get(pk=chatbot_id,chatbot_of=user)
            knowledgeBaseDoc.objects.filter(doc_of=chatbotObj).delete()
            collection_name = f"chatbot_{chatbotObj.uuid}_docs_collection"
            delete_qdrant_collection(collection_name=collection_name)
            return Response({'success': True}, status=status.HTTP_200_OK)
        
        except Exception as ex:
            return Response({'success': False,'error':str(ex)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def is_valid_file(self, file):
        # Check file extension and size
        if not file.name.endswith(('.pdf', '.doc','.txt','.docx')):
            return False
        elif file.size > 7 * 1024 * 1024:  # 7MB
            return False
        else:
            return True

class ScrapUrlView(APIView):
    
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, chatbot_id, format=None):
        from dashboard.tasks import async_process_url

        urls = request.data.get('urls', '[]')
        try:
            url_list = json.loads(urls)
        except json.JSONDecodeError:
            return Response({'error': 'Invalid JSON format'}, status=status.HTTP_400_BAD_REQUEST)
   
        if not url_list:
            return Response({'message':'Please send valid urls'}, status=status.HTTP_400_BAD_REQUEST)

        chatbotObj = ChatBotModel.objects.get(pk=chatbot_id)
        # delete any previously created scrapped data with same url from same chatbot
        ScrappedUrls.objects.filter(url_of=chatbotObj).delete()

        for url in url_list:
            async_process_url.delay(chatbot_id,url)

        return Response({'count': len(url_list)}, status=status.HTTP_201_CREATED)
    

"""_api_module_ FineTune Dashboard

Below code if for fine tune LLM screen
"""

class FineTuneLLMListAPIView(APIView):

    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser]
    
    def get(self, request, format=None):
        models_list = FinetuneModel.objects.filter(model_of=request.user)
        serializer = FinetuneSerializer(models_list, many=True)
        return Response(serializer.data)

    def post(self, request, format=None):
        csv_file = request.FILES.get('csv_file')
        model_api_name = request.data.get('base_model_api_name')
        model_provider = None

        if 'gpt' in model_api_name:
            model_provider = 'openai'

        if 'huggingface' in model_api_name:
            model_provider = 'mistral'

        if not model_provider:
            return Response({'message':'Invalid model selection'}, status=status.HTTP_400_BAD_REQUEST)
        
        # check if csv is valid then save it else throw error in front end
        if model_provider == "mistral" and not validate_mistral_csv_file(csv_file):
            return Response({'message':'Invalid CSV file, Please upload a valid CSV'}, status=status.HTTP_400_BAD_REQUEST)

        if model_provider == "openai" and not validate_openai_csv_file(csv_file):
            return Response({'message':'Invalid CSV file, Please upload a valid CSV'}, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = FinetuneSerializer(data=request.data)
        if serializer.is_valid():
            from dashboard.tasks import async_start_finetuning, async_check_finetune_status
            serializer.save(model_of=request.user,csv_file=csv_file,provider=model_provider)
            #add task to celery for converting file to jsonl, then split them into test and train data set, then submit them to openai for processing
            async_start_finetuning.delay(finetune_model_id=serializer.data['id'])

            return Response(serializer.data, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
class FineTuneModelAPIView(APIView):

    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, model_id, format=None):
        """
        Get finetuned llm status or event list
        """

        user = request.user
        try:
            finetuneModelObj = FinetuneModel.objects.get(pk=model_id, model_of=user)
            provider = finetuneModelObj.provider
        except FinetuneModel.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
        
        if 'get_status' in request.GET:
            finetune_status = None

            if provider == 'openai':
                finetune_status = check_openai_finetune_status(finetuneModelObj=finetuneModelObj,OPENAI_API_KEY=OPENAI_API_KEY)

            if provider == 'mistral':
                finetune_status = check_mistral_finetune_status(finetuneModelObj=finetuneModelObj)

            return Response({'status':finetune_status},status=status.HTTP_200_OK)

        if 'get_events' in request.GET:

            event_list = get_openai_finetune_events(finetuneModelObj=finetuneModelObj,OPENAI_API_KEY=OPENAI_API_KEY)

            if isinstance(event_list,list):
                return Response(event_list,status=status.HTTP_200_OK)
            else:
                return Response({'error':event_list},status=status.HTTP_400_BAD_REQUEST)
            
        return Response(status=status.HTTP_400_BAD_REQUEST)
        
    def delete(self, request, model_id, format=None):
        """
        Delete finetuned llm model from dashboard screen
        """

        user = request.user            
        try:
            fineTuneObj = FinetuneModel.objects.get(pk=model_id, model_of=user)
            db_finetuned_model_id = fineTuneObj.id
            db_finetuned_model_name = fineTuneObj.finetuned_model_api_name
            provider = fineTuneObj.provider

            #proceed only if this ft model is not being used in any chatbot, else return error
            chatbot_list = ChatBotModel.objects.filter(chatbot_of=user).values('nodes_data','chatbot_name')
            for chatbot in chatbot_list:
                node_data = chatbot.get('nodes_data',{})
                if provider == "openai" and db_finetuned_model_name and 'openai_ft_llm_details' in node_data and 'model' in node_data['openai_ft_llm_details'] and node_data['openai_ft_llm_details']['model'] == db_finetuned_model_name:
                    return Response(
                        {'message':f"This OpenAi FineTuned LLM is being used in `{chatbot.get('chatbot_name','')}` chatbot. Please delete the chatbot first."},
                        status=status.HTTP_406_NOT_ACCEPTABLE
                        )
                
                if provider == "mistral" and db_finetuned_model_name and 'mistral_ft_llm_details' in node_data and 'model' in node_data['mistral_ft_llm_details'] and node_data['mistral_ft_llm_details']['model'] == db_finetuned_model_name:
                    return Response(
                        {'message':f"This Mistral FineTuned LLM is being used in `{chatbot.get('chatbot_name','')}` chatbot. Please delete the chatbot first."},
                        status=status.HTTP_406_NOT_ACCEPTABLE
                        )
                
        except FinetuneModel.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
        
        else:
            from dashboard.tasks import async_delete_finetuned_model            
            # delete model from open ai as well
            # fineTuneObj.delete()
            async_delete_finetuned_model.delay(db_finetuned_model_id=db_finetuned_model_id)
            return Response(status=status.HTTP_204_NO_CONTENT)


"""_api_module_ Whitelist Domains Dashboard

Below code if for whitelisting domains for i frame
"""

class AllowedDomainApiView(APIView):

    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]
    
    def get(self, request, chatbot_id, format=None):
        models_list = ChatbotWhiteListedDomain.objects.filter(domain_of__id=chatbot_id,domain_of__chatbot_of=request.user)
        serializer = ChatbotWhiteListedDomainSerializer(models_list, many=True)
        return Response(serializer.data)

    def post(self, request, chatbot_id, format=None):
        data = request.data
        data['domain'] = data['domain'].strip().replace('https://','') if 'domain' in data and isinstance(data['domain'],str) else None        
        serializer = ChatbotWhiteListedDomainSerializer(data=data)
        if serializer.is_valid():
            chatbotObj = ChatBotModel.objects.get(id=chatbot_id)
            serializer.save(domain_of=chatbotObj)
            return Response(serializer.data,status=status.HTTP_201_CREATED)
        
        else:
            return Response(serializer.errors,status=status.HTTP_400_BAD_REQUEST)
        
    def delete(self, request, chatbot_id, format=None):
        domain = request.data.get('domain',None)
        domain_id = request.data.get('domain_id',None)
        
        if domain and domain_id:
            try:
                modelObj = ChatbotWhiteListedDomain.objects.get(id=domain_id,domain=domain,domain_of_id=chatbot_id,domain_of__chatbot_of=request.user)
            except ChatbotWhiteListedDomain.DoesNotExist:
                return Response({'message':'Domain does not exist'},status=status.HTTP_404_NOT_FOUND)
            else:
                modelObj.delete()            
                return Response({'message':'Domain deleted successfully'},status=status.HTTP_204_NO_CONTENT)

        return Response({'message':'Please provide valid domain name'},status=status.HTTP_400_BAD_REQUEST)


class FeedbackApiView(APIView):

    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]
    
    def post(self, request, chatbot_id, format=None):

        is_positive = request.data['is_positive']
        response_list = ChatBotResponseFeedback.objects.filter(chatbot__id=chatbot_id,chatbot__chatbot_of=request.user,is_positive_feedback=is_positive)
        serializer = ChatBotResponseFeedbackSerializer(response_list, many=True)
        return Response(serializer.data)
        
class ReportApiView(APIView):

    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]
    
    def get(self, request, chatbot_id, format=None):

        report_list = ChatBotResponseReport.objects.filter(chatbot__id=chatbot_id,chatbot__chatbot_of=request.user)
        serializer = ChatBotResponseReportSerializer(report_list, many=True)
        return Response(serializer.data)
'''
instagen-admin : instagen-admin

access_id : access_id
secret_key : Rfl/secret_key+E
'''