from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
# from home.forms import RegistrationForm  # Import your RegistrationForm
from django.core.mail import send_mail,EmailMessage
from django.conf import settings
import uuid, threading
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status



def send_email(subject,message,to):
    def send():
        recipient_list = [to,]

        mail = EmailMessage(subject,message,settings.EMAIL_HOST_USER,recipient_list,)
        mail.fail_silently = False
        mail.content_subtype = 'html'
        mail.send()

    threading.Thread(target=send).start()

def email_template(name):
    html = f'''
    <div style="font-family: Arial, sans-serif; margin: 0; padding: 0; background-color: #f5f5f5;">
    <div style="max-width: 600px; margin: 0 auto; padding: 20px; background-color: #fff; border-radius: 8px; box-shadow: 0 0 10px rgba(0, 0, 0, 0.1);">
        <div style="text-align: center; margin-bottom: 20px;">
            <img src="https://instagen-ai.com/static/instagen/assets/images/email-logo.png" alt="Your Logo" style="max-width: 200px;">
        </div>
        <div style="text-align: center; margin-bottom: 20px;">
            <h1 style="font-size: 24px; color: #333; margin-bottom: 10px;">Welcome {name}</h1>
            <p style="font-size: 16px; color: #666; margin: 0;">Thank you for signing up for early access to our no code chatbot pltaform. We're thrilled to have you on board!</p>
        </div>
        <div style="text-align: center; margin-top: 20px;">
            <a href="https://instagen-ai.com" target="_blank" style="display: inline-block; padding: 10px 20px; background-color: #007bff; color: #fff; text-decoration: none; border-radius: 5px;">Visit Our Website</a>
        </div>
    </div>
    </div>
    '''
    return html
class Subscribe(APIView):
    def post(self, request):
        name = request.data.get('name')
        email = request.data.get('email')
        job_title = request.data.get('job_title')
        company_name = request.data.get('company_name')

        if name and email and job_title and company_name:
            # Process the form data and send the email
            email_msg = f'<div style="background-color: white; color: black; padding: 20px; border-radius: 10px; text-align: center;">' \
                        f'Greetings!<br><br>' \
                        f'Hi {name}, Thank you for your interest in our solution. Our team will get in touch with you soon!<br><br>' \
                        f'Regards,<br>Team Instagen-AI' \
                        f'</div>'
            # Assuming you have defined send_email function
            send_email('Welcome to Instagen', email_template(name), email)
            
            lead_msg = f"<p>Name : {name}</p><p>Email : {email}</p><p>Job Title : {job_title}</p><p>Company Name : {company_name}</p><br><br>Thanks<br>Team Instagen-AI"
            # send_email('Instagen Early Access Request', lead_msg, 'mathurpriya19@gmail.com')
            
            return Response({'message': 'Subscribe successfully!'}, status=status.HTTP_200_OK)
        else:
            return Response({'error': 'Missing required fields'}, status=status.HTTP_400_BAD_REQUEST)


