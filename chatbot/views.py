from django.shortcuts import render, HttpResponse
from dashboard.models import ChatBotModel
from django.http import Http404
from django.views import View
import os
import asyncio
import json
import websockets
from dotenv import load_dotenv
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
import base64
from stealth_ai.settings import FREE_PLAN_NO_OF_RUNS
import uuid
from twilio.rest import Client
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from chatbot.models import ChatBotResponseFeedback,ChatBotResponseReport
from dashboard.models import ChatbotWhiteListedDomain
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Sum
from stealth_ai import settings
import threading
load_dotenv()

# Create your views here.
class ChatBotView(View):
    template = 'chatbot.html'

    def get(self, request, chatbot_uuid):
   
        try:
            chatBot = ChatBotModel.objects.get(uuid=chatbot_uuid)
        except (ChatBotModel.DoesNotExist):
            raise Http404("Invalid UUID or user not found")
        else:
            if not chatBot.is_tested:
                return HttpResponse("<h3>Please ask the admin to publish the chatbot first</h3>",status=400)

            if not chatBot.chatbot_of.have_subscription and chatBot.no_of_runs >= FREE_PLAN_NO_OF_RUNS:
                return HttpResponse("<h3>Chatbot RUN Quote exceeded for this month</h3>",status=402)

            total_runs = ChatBotModel.objects.filter(chatbot_of=chatBot.chatbot_of).aggregate(total_runs=Sum('no_of_runs'))['total_runs']
            total_runs = total_runs or 0

            if (chatBot.chatbot_of.have_subscription and 
                    chatBot.chatbot_of.subscription and 
                    total_runs >= chatBot.chatbot_of.subscription.no_of_runs):
                return HttpResponse("<h3>Chatbot RUN Quote exceeded for this month</h3>",status=402)

        # check if domain is in whitelisted Ip or not
        domain = request.META["HTTP_HOST"]
        domain = domain.strip().strip("/").replace("https://",'')
        
        if ':' in domain and len(domain.split(':')) == 2:
            domain = domain.split(":")[0]
        
        if domain not in ('localhost','127.0.0.1','www.instagen-ai.com','instagen-ai.com','staging.instagen-ai.com','0.0.0.0') and not ChatbotWhiteListedDomain.objects.filter(domain=domain).exists():
            return HttpResponse("The Domain is not added in whitelisted domains, So iframe can't be loaded",status=403)
        
        websocket_protocol = 'wss'
        websocket_url = 'webhook.instagen-ai.com'

        if domain in ['localhost','127.0.0.1','0.0.0.0']:
            websocket_protocol = 'ws'
            websocket_url = 'localhost:8080'

        # If everything is valid, render the template with the UUID
        context = {
            'websocket_protocol' : websocket_protocol,
            'logo' : chatBot.logo,
            'chatbot_info' : chatBot.chatbot_info,
            'chatbot_uuid': chatbot_uuid,
            'websocket_url' :  websocket_url,
            'domain' : domain
        }
        return render(request, self.template, context)
    

class PopUpChatbotView(View):
    template = 'pop_up_chatbot.html'

    def get(self, request, chatbot_uuid):
   
        try:
            chatBot = ChatBotModel.objects.get(uuid=chatbot_uuid)
        except (ChatBotModel.DoesNotExist):
            raise Http404("Invalid UUID or user not found")
        else:
            if not chatBot.is_tested:
                return HttpResponse("<h3>Please ask the admin to publish the chatbot first</h3>",status=400)
    
            if not chatBot.chatbot_of.have_subscription and chatBot.no_of_runs >= FREE_PLAN_NO_OF_RUNS:
                return HttpResponse("<h3>Chatbot RUN Quote exceeded for this month</h3>",status=402)

            total_runs = ChatBotModel.objects.filter(chatbot_of=chatBot.chatbot_of).aggregate(total_runs=Sum('no_of_runs'))['total_runs']
            total_runs = total_runs or 0

            if (chatBot.chatbot_of.have_subscription and 
                    chatBot.chatbot_of.subscription and 
                    total_runs >= chatBot.chatbot_of.subscription.no_of_runs):
                return HttpResponse("<h3>Chatbot RUN Quote exceeded for this month</h3>",status=402)

        # check if domain is in whitelisted Ip or not
        domain = request.META["HTTP_HOST"]
        domain = domain.strip().strip("/").replace("https://",'')

        if ':' in domain and len(domain.split(':')) == 2:
            domain = domain.split(":")[0]
        
        if domain not in ('localhost','127.0.0.1','www.instagen-ai.com','instagen-ai.com','staging.instagen-ai.com','0.0.0.0') and not ChatbotWhiteListedDomain.objects.filter(domain=domain).exists():
            return HttpResponse("The Domain is not added in whitelisted domains, So cantbot can't be loaded",status=403)
        
        websocket_protocol = 'wss'
        websocket_url = 'webhook.instagen-ai.com'
        
        if domain in ['localhost','127.0.0.1','0.0.0.0']:
            websocket_protocol = 'ws'
            websocket_url = 'localhost:8080'

        # If everything is valid, render the template with the UUID
        context = {
            'websocket_protocol' : websocket_protocol,
            'pop_up_chatbot' : True,
            'logo' : chatBot.logo,
            'chatbot_info' : chatBot.chatbot_info,
            'chatbot_uuid': chatbot_uuid,
            'websocket_url' : websocket_url
        }
        return render(request, self.template, context)
    
def load_chatbot_script(request, uuid):
    # You can generate the script dynamically here
    if not ChatBotModel.objects.filter(uuid=uuid).exists():
        raise Http404("Invalid UUID or user not found")
    
    domain = request.META["HTTP_HOST"]
    domain = f'https://{domain}'

    script_content = """
    (function() {
        // Function to load the chatbot popup
        function loadChatbotPopup() {
            // Create a popup div
            var popupDiv = document.createElement('div');
            popupDiv.id = 'chatbotPopup';
            popupDiv.style.position = 'fixed';
            popupDiv.style.bottom = '20px';
            popupDiv.style.right = '20px';
            popupDiv.style.width = '350px'; // Adjust width as needed
            popupDiv.style.height = '500px'; // Adjust height as needed
            popupDiv.style.border = '1px solid #ccc';
            popupDiv.style.boxShadow = '0 2px 5px rgba(0,0,0,0.1)';
            popupDiv.style.background = '#fff';
            popupDiv.style.zIndex = '1000'; // Ensure it's above other content
            popupDiv.style.display = 'none'; // Start with popup hidden

            // Create close button
            var closeButton = document.createElement('span');
            closeButton.style.position = 'absolute';
            closeButton.style.top = '5px';
            closeButton.style.right = '10px';
            closeButton.style.cursor = 'pointer';
            closeButton.innerHTML = '&times;';
            closeButton.onclick = function() {
                popupDiv.style.display = 'none';
                iconDiv.style.display = 'flex';
                chatbotIframe.src = chatbotIframe.src;
            };
            popupDiv.appendChild(closeButton);

            // Create minimize button
            var minimizeButton = document.createElement('span');
            minimizeButton.style.position = 'absolute';
            minimizeButton.style.top = '5px';
            minimizeButton.style.right = '30px';
            minimizeButton.style.cursor = 'pointer';
            minimizeButton.innerHTML = '-';
            minimizeButton.onclick = function() {
                popupDiv.style.display = 'none';
                iconDiv.style.display = 'flex';
            };
            popupDiv.appendChild(minimizeButton);

            // Create iframe for the chatbot
            var chatbotIframe = document.createElement('iframe');
            chatbotIframe.style.width = '100%';
            chatbotIframe.style.height = '100%';
            chatbotIframe.style.border = 'none';
            chatbotIframe.src = '""" + domain + """/chat/popup/""" + uuid + """/'; // Replace with your chatbot URL
            popupDiv.appendChild(chatbotIframe);

            // Create icon div
            var iconDiv = document.createElement('div');
            iconDiv.id = 'chatbotIcon';
            iconDiv.style.position = 'fixed';
            iconDiv.style.bottom = '20px';
            iconDiv.style.right = '20px';
            iconDiv.style.width = '50px'; // Adjust size as needed
            iconDiv.style.height = '50px'; // Adjust size as needed
            iconDiv.style.borderRadius = '50%';
            iconDiv.style.background = '#007bff'; // Adjust background color as needed
            iconDiv.style.color = '#fff';
            iconDiv.style.display = 'flex';
            iconDiv.style.justifyContent = 'center';
            iconDiv.style.alignItems = 'center';
            iconDiv.style.cursor = 'pointer';
            iconDiv.style.zIndex = '1000'; // Ensure it's above other content
            iconDiv.innerHTML = '💬'; // Emoji or text for the icon
            iconDiv.style.display = 'flex'; // Ensure it starts as a flex container

            iconDiv.onclick = function() {
                iconDiv.style.display = 'none';
                popupDiv.style.display = 'block';
            };

            // Append popup and icon to body
            document.body.appendChild(popupDiv);
            document.body.appendChild(iconDiv);
        }

        // Automatically load chatbot popup on page load
        document.addEventListener('DOMContentLoaded', function() {
            loadChatbotPopup();
        });
    })();

    """

    # Return the script as JavaScript content
    response = HttpResponse(script_content, content_type='application/javascript')
    return response




def sync_send_and_receive(uri, message):
    async def send_and_receive():
        async with websockets.connect(uri) as websocket:
            await websocket.send(message)
            response = await websocket.recv()
            return response

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    result = loop.run_until_complete(send_and_receive())
    loop.close()
    return result

def get_response_from_websocket(domain, message, chatbot_uuid):

    try:
        uri = f"ws://{domain}:8080/ws/chatbot/?uuid={chatbot_uuid}&&from_api=true"
        # Using a thread to handle the WebSocket communication
        result = None
        def thread_func():
            nonlocal result
            json_message = json.dumps({'message' : message})
            result = sync_send_and_receive(uri, json_message)

        thread = threading.Thread(target=thread_func)
        thread.start()
        thread.join()

        return json.loads(result)
    
    except Exception as ex:
        print(f'exception in get_from_websocket : {ex}')
        return None


websocket_connection = None

async def establish_websocket_connection(chatbot_uuid):
    global websocket_connection
    try:
        websocket_connection = await websockets.connect(f"wss://webhook.instagen-ai.com/ws/chatbot/?uuid={chatbot_uuid}&from_api=true")
        print("websocket connection open")
    except Exception as e:
        print(f"Error establishing websocket connection: {e}")

@method_decorator(csrf_exempt, name='dispatch')
class Whatsapp(APIView):

    def save_image(self, image_data):
        try:
            binary_image = base64.b64decode(image_data)
            media_directory = os.path.join(settings.MEDIA_ROOT, 'whatsapp', 'images')
            os.makedirs(media_directory, exist_ok=True)
            image_filename = str(uuid.uuid4()) + '.png'
            image_path = os.path.join(media_directory, image_filename)
            with open(image_path, 'wb') as f:
                f.write(binary_image)
            return image_path
        except Exception as e:
            print(f"Error saving image: {e}")
            return None

    def send_message(self, body_text):
        
        client = Client(self.twilio_sid, self.twilio_auth_token)
        try:
            if body_text.startswith('<img src="data:image'):
                pass
                """
                try:
                    image_data = message.split(",")[1]
                    image_path = self.save_image(image_data)
                    if image_path:
                        image_url = os.path.join(settings.MEDIA_URL, 'whatsapp', 'images', os.path.basename(image_path))
                        client.messages.create(
                        from_=f"whatsapp:{self.twilio_number}",
                        media_url=[f"https://instagen-ai.com/{image_url}"],
                        to=f"whatsapp:{self.to_number}"
                        )
                        print("Image sent:", image_url)
                        os.remove(image_path)
                        print("Image deleted after sending:", image_path)
                except Exception as e:
                    print(f"Error processing image: {e}")
                """
            else:
                message = client.messages.create(
                    from_=f"whatsapp:{self.twilio_number}",
                    body=body_text,
                    to=f"whatsapp:{self.to_number}"
                )
                print(f"Message sent to {self.to_number}: {message.body}")
        except Exception as e:
            print(f"Error sending message to {self.to_number}: {e}")
        return Response(status=status.HTTP_200_OK)

    def post(self, request, chatbot_uuid):
        try:
            chatBot = ChatBotModel.objects.get(uuid=chatbot_uuid)
        except ChatBotModel.DoesNotExist:
            return Response({"error": "Chatbot not found"}, status=status.HTTP_404_NOT_FOUND)
        
        if not chatBot.is_tested:
            return Response({"error": "Please ask the admin to publish the chatbot first"}, status=status.HTTP_400_BAD_REQUEST)
            
        total_runs = ChatBotModel.objects.filter(chatbot_of=chatBot.chatbot_of).aggregate(total_runs=Sum('no_of_runs'))['total_runs']
        total_runs = total_runs or 0

        if not chatBot.chatbot_of.have_subscription and total_runs >= FREE_PLAN_NO_OF_RUNS: #for free plan runs are 100, change accordingly
            return Response({"error": "Chatbot RUN Quote exceeded for this month"}, status=status.HTTP_402_PAYMENT_REQUIRED)

        if (chatBot.chatbot_of.have_subscription and 
                chatBot.chatbot_of.subscription and 
                total_runs >= chatBot.chatbot_of.subscription.no_of_runs):
            return Response({"error": "Chatbot RUN Quote exceeded for this month"}, status=status.HTTP_402_PAYMENT_REQUIRED)

        self.chatbot_uuid = chatbot_uuid
        self.twilio_sid = chatBot.twilio_config.get('sid')
        self.twilio_auth_token = chatBot.twilio_config.get('auth_token')
        self.twilio_number = chatBot.twilio_config.get('twilio_phone_number')

        if not self.twilio_sid or not self.twilio_auth_token:
            return Response({"error": "Twilio credentials are not set"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        message = request.data.get('Body')
        self.to_number = request.data.get('From').split("whatsapp:")[-1]

        if not message:
            return self.send_message('Please send a message.')
        
        ws_domain = 'websocket'

        domain = request.META["HTTP_HOST"]
        domain = domain.strip().strip("/").replace("https://",'')
        
        if ':' in domain and len(domain.split(':')) == 2:
            domain = domain.split(":")[0]

        if domain in ['localhost','127.0.0.1','0.0.0.0']:
            ws_domain = 'localhost'

        response_data = get_response_from_websocket(ws_domain, message,chatbot_uuid) #change ws_domain to localhost if testing with ngrok

        if response_data:            
            return self.send_message(response_data['message'] if 'message' in response_data else 'Thank you for your message! A member of our team will be in touch with you soon.')
        else:
            return self.send_message('Failed to get response from chatbot')      

@method_decorator(csrf_exempt, name='dispatch')
class SubmitFeedbackView(View):
    def post(self, request, *args, **kwargs):
        data = json.loads(request.body)
        chatbot_id = data.get('chatbot_id')
        input_question = data.get('input_question')
        output_response = data.get('output_response')
        is_positive_feedback = data.get('is_positive_feedback')

        try:
            chatbot = ChatBotModel.objects.get(uuid=chatbot_id)
            # user = request.user  

            feedback, created = ChatBotResponseFeedback.objects.update_or_create(
                chatbot=chatbot,
                input_question=input_question,
                output_response=output_response,
                # feedback_by=user,  # Include feedback_by in the uniqueness check
                defaults={'is_positive_feedback': is_positive_feedback}
            )

            status = 'created' if created else 'updated'
            return JsonResponse({'status': 'success', 'feedback_id': feedback.id, 'operation': status})
        except ChatBotModel.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Chatbot not found'}, status=404)
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)

@method_decorator(csrf_exempt, name='dispatch')
class ReportMessageView(View):

    def post(self, request):
        data = json.loads(request.body)
        chatbot_id = data.get('chatbot_id')
        input_question = data.get('input_question')
        output_response = data.get('output_response')
        report_reason = data.get('report_reason')

        try:
            chatbot = ChatBotModel.objects.get(uuid=chatbot_id)
            report, created = ChatBotResponseReport.objects.update_or_create(
                chatbot=chatbot,
                input_question=input_question,
                output_response=output_response,
                defaults={'report_reason': report_reason}
            )

            status = 'created' if created else 'updated'
            return JsonResponse({'status': 'success', 'feedback_id': report.id, 'operation': status})
        except ChatBotModel.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Chatbot not found'}, status=404)
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
        
@method_decorator(csrf_exempt, name='dispatch')
class ChatbotAPIView(APIView):

    def post(self, request, chatbot_uuid):
        try:
            chatBot = ChatBotModel.objects.get(uuid=chatbot_uuid)
        except ChatBotModel.DoesNotExist:
            return Response({"error": "Chatbot not found"}, status=status.HTTP_404_NOT_FOUND)

        if not chatBot.is_tested:
            return Response({"error": "Please ask the admin to publish the chatbot first"}, status=status.HTTP_400_BAD_REQUEST)
        
        total_runs = ChatBotModel.objects.filter(chatbot_of=chatBot.chatbot_of).aggregate(total_runs=Sum('no_of_runs'))['total_runs']
        total_runs = total_runs or 0

        if not chatBot.chatbot_of.have_subscription and total_runs >= FREE_PLAN_NO_OF_RUNS:
            return Response({"error": "Chatbot RUN Quote exceeded for this month"}, status=status.HTTP_402_PAYMENT_REQUIRED)

        if (chatBot.chatbot_of.have_subscription and 
                chatBot.chatbot_of.subscription and 
                total_runs >= chatBot.chatbot_of.subscription.no_of_runs):
            return Response({"error": "Chatbot RUN Quote exceeded for this month"}, status=status.HTTP_402_PAYMENT_REQUIRED)
        
        message = request.data.get('message')
        if not message:
            return Response({"error": "No message provided"}, status=status.HTTP_400_BAD_REQUEST)
        
        ws_domain = 'websocket'

        domain = request.META["HTTP_HOST"]
        domain = domain.strip().strip("/").replace("https://",'')
        
        if ':' in domain and len(domain.split(':')) == 2:
            domain = domain.split(":")[0]

        if domain in ['localhost','127.0.0.1','0.0.0.0']:
            ws_domain = 'localhost'

        response_data = get_response_from_websocket(ws_domain, message,chatbot_uuid)

        if response_data:
            return Response({"response": response_data['message'] if 'message' in response_data else 'Something went wrong'}, status=status.HTTP_200_OK)
        else:
            return Response({"error": "Failed to get response from chatbot"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

