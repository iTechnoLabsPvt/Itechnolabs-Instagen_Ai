import uuid, threading, json, requests, stripe
from django.shortcuts import render, redirect
from django.urls import reverse
from django.views import View
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import user_passes_test
from django.utils.decorators import method_decorator
from django.core.mail import EmailMessage
from django.conf import settings
from home.models import UserModel
from home.forms import RegistrationForm
from stealth_ai.settings import STRIPE_SECRET_KEY
from stealth_ai.settings import BASE_DIR
from django.db.utils import IntegrityError

stripe.api_key = STRIPE_SECRET_KEY

def send_email(subject,message,to):

    def send():
        recipient_list = [to,]

        mail = EmailMessage(subject,message,settings.EMAIL_HOST_USER,recipient_list,)
        mail.fail_silently = False
        mail.content_subtype = 'html'
        mail.send()

    threading.Thread(target=send).start()

@method_decorator(user_passes_test(lambda u: u.is_anonymous,login_url="/"), name='dispatch')
class LoginView(View):

    def __init__(self):
        self.template = 'instagen/pages/login.html'

    def get(self,request):
        return render(request, self.template)
    
    def post(self,request):
         
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        email = str(email).strip()
        password = str(password).strip()

        user = authenticate(email=email, password=password) #this will work when user is_active flag is true

        try:
            user = UserModel.objects.get(username=email)
        except UserModel.DoesNotExist as user_exception:
            
            print(f"Exception")
            print(user_exception)
            messages.error(request,'Either Email Address or Password is Incorrect.Please try again')
            return render(request, self.template, {'form': request.POST})
        
        else:
            # check password
            if not user.check_password(password):
                messages.error(request,'Either Email Address or Password is Incorrect.Please try again')
                return render(request, self.template, {'form': request.POST})
            
            # check if user is active
            if not user.is_active:
                messages.warning(request,'Oops! Your Account is not activated by admin yet.')
                return render(request, self.template, {'form': request.POST})
        
            # check if email is verified
            if not user.email_verified:
                messages.warning(request,'Your Email is not verified please verify your email first.')
                return render(request, self.template, {'form': request.POST})

            login(request, user)
            
            if user.is_superuser:
                return redirect(reverse('stealthadmin:dashboard'))
            
            if 'next' in request.GET:
                return redirect(request.GET['next'])

            # messages.success(request, "Login Successfully")
            return redirect(reverse('dashboard:home'))


@method_decorator(user_passes_test(lambda u: u.is_anonymous,login_url="/"), name='dispatch')
class Register(View):
    def __init__(self):
        self.template = 'instagen/pages/register.html'

    def get(self, request):
        return render(request, self.template)

    def post(self, request):
        name = request.POST.get('name')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        job_title = request.POST.get('job_title')
        company_name = request.POST.get('company_name')

        if not password == confirm_password:
            messages.warning(request, "Confirm Password didn't match.")
            return render(request, self.template, {'form': request.POST})


        if UserModel.objects.filter(username=email).exists():
            messages.error(request, "User already exists.")
            return render(request, self.template, {'form': request.POST})
        else:  # create new user
        
            new_user = UserModel.objects.create_user(
                username=email,
                name=name,
                password=password,
                email=email,
                job_title=job_title,
                company_name=company_name,
                is_active=True,
            )

            email_msg = f'<div style="background-color: white; color: black; padding: 20px; border-radius: 10px; text-align: center;">' \
                        f'Greetings!<br><br>' \
                        f' Hi {name}, Please click the link below to confirm your email address:' \
                        f'<br><br>' \
                        f'<a style="display: inline-block; background-color: blue; color: white; padding: 10px 20px; border-radius: 5px; text-decoration: none;" ' \
                        f'href="{request.scheme}://{request.META["HTTP_HOST"]}/verify-email/{new_user.uuid}/">Confirm Email Address</a>' \
                        f'<br><br>' \
                        f'Thank you for your cooperation.' \
                        f'</div>'

            send_email('Welcome to Instagen', email_msg, email)

            messages.success(request, "Account Created Successfully! Please check your email for further instructions.")
            return render(request, self.template)

class Subscribe(View):

    def __init__(self):
        self.template = 'instagen/pages/index.html'

    def get(self,request):
        return render(request, self.template)
    

    def post(self,request):
  
        form = RegistrationForm(request.POST)
        if form.is_valid():
            # Process the form data
            name = form.cleaned_data['name']
            email = form.cleaned_data['email']
            job_title = form.cleaned_data['job_title']
            company_name = form.cleaned_data['company_name']
            # Do whatever you need with this data, like saving to database
            # Redirect to a success page or render a success message
            email_msg = f'<div style="background-color: white; color: black; padding: 20px; border-radius: 10px; text-align: center;">' \
            f'Greetings!<br><br>' \
            f' Hy {name} Thank you for your interest in our solution <br>Our Team will get in touch with you soon!:' \
            f'<br><br>' \
            f'<br><br>' \
            f'Regards.<br>TeamInstagenAI' \
            f'</div>' 
        
            send_email('Email Verification',email_msg,email)
            messages.success(request, "Subscribed successfully!")
            # return redirect('success_page')  # Update with your success page URL
            return redirect(reverse('home:home'))

     

    

@method_decorator(user_passes_test(lambda u: u.is_anonymous,login_url="/"), name='dispatch')
class VerifyEmail(View):

    def get(self,request,uuid):

        try:
            user = UserModel.objects.get(uuid=uuid)
        except UserModel.DoesNotExist:
            messages.warning(request,"Invalid Confirmation Link")
            return redirect(reverse('home:login'))
        else:

            customer = stripe.Customer.create(
                email=user.email,
                name=user.get_full_name(),
            )
            user.email_verified = True
            user.uuid = None
            user.stripe_id = customer.id
            user.save()
        
            messages.success(request,"Email confirmed successfully!")
            return redirect(reverse('home:login'))


@method_decorator(user_passes_test(lambda u: u.is_anonymous,login_url="/"), name='dispatch')
class ForgetPassword(View):

    def __init__(self):
        self.template = 'instagen/pages/forgot-password.html'

    def get(self,request):
        return render(request, self.template)
    
    def post(self,request):
         
        email = request.POST.get('email')

        try:
            user = UserModel.objects.get(username=email, email_verified=True, is_active=True)
        except UserModel.DoesNotExist:
            
            messages.error(request, "The account with provided email does not exist.")
            return render(request, self.template, {'form': request.POST})
        else:
            new_uuid = uuid.uuid4()
            user.uuid = new_uuid
            user.save()
            email_msg = f'Click on the link to reset your password <br><br> <a href="{request.scheme}://{request.META["HTTP_HOST"]}/reset-password/{new_uuid}/">Click here</a>'
            send_email('Reset Password',email_msg,email)

        messages.success(request,"A password reset link is sent to your email!")
        return redirect(reverse("home:login"))
        
        
@method_decorator(user_passes_test(lambda u: u.is_anonymous,login_url="/"), name='dispatch')
class ResetPassword(View):

    def __init__(self):
        self.template =  'instagen/pages/reset_password.html'

    def get(self,request,uuid):

        try:
            user = UserModel.objects.get(uuid=uuid)
        except UserModel.DoesNotExist:
            messages.error(request,"Invalid verification link")
            return redirect(reverse('home:login'))
        else:
            return render(request, self.template,{'org_obj':user})
    
    def post(self,request,uuid):
         
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if not password == confirm_password:
            messages.warning(request,"Confirm password didn't matched")
            return render(request,self.template,{'form':request.POST})
        try:
            user = UserModel.objects.get(uuid=uuid)
        except UserModel.DoesNotExist:
            messages.error(request,"User Doesn't exist.")
            return redirect(reverse('home:login'))
        else:
            # send email
            user.set_password(password)
            user.uuid = None
            user.save()

        messages.success(request,"Password reset successfully! Please login with new password.")
        return redirect(reverse('home:login'))
    
class Logout(View):

    def __init__(self):
        self.login_url = reverse('home:login')
    
    def get(self, request):
        logout(request)
        messages.warning(request,"Logged Out Successfully")
        return redirect(self.login_url)

"""
Below Classes are for Google SSO Authentication
"""
from google_auth_oauthlib.flow import InstalledAppFlow

#------------------- Login/SignUp via Google ------------------------------------------

SCOPES = ['openid','https://www.googleapis.com/auth/userinfo.profile','https://www.googleapis.com/auth/userinfo.email']
GOOGLE_JSON_CREDS = BASE_DIR / 'home/creds/google.json'

@method_decorator(user_passes_test(lambda u: u.is_anonymous,login_url="/"), name='dispatch')
class GoogleLoginView(View):

    def get(self, request):
        host = request.META["HTTP_HOST"]
             
        if host.split(':')[0] in ['localhost','127.0.0.1']:
            redirect_uri=f'{request.scheme}://{host}/auth/complete/google/'
        else:
            redirect_uri=f'https://{host}/auth/complete/google/'

        flow = InstalledAppFlow.from_client_secrets_file(GOOGLE_JSON_CREDS, SCOPES,redirect_uri=redirect_uri)

        # redirect to google o auth
        authorization_url, _  = flow.authorization_url(prompt='consent')
        return redirect(authorization_url)

class GoogleCallbackView(View):

    def get(self, request):
        
        # os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'
        host = request.META["HTTP_HOST"]
             
        if host.split(':')[0] in ['localhost','127.0.0.1']:
            redirect_uri=f'{request.scheme}://{host}/auth/complete/google/'
        else:
            redirect_uri=f'https://{host}/auth/complete/google/'


        code = request.GET.get('code')
        token_url = 'https://accounts.google.com/o/oauth2/token'
        google_creds = json.load(open(GOOGLE_JSON_CREDS))

        token_payload = {
            'code': code,
            'client_id': google_creds['web']['client_id'],
            'client_secret': google_creds['web']['client_secret'],
            'redirect_uri': redirect_uri,
            'grant_type': 'authorization_code'
        }

        response = requests.post(token_url, data=token_payload)
        token_data = response.json()

        if 'access_token' in token_data:
            access_token = token_data['access_token']
        else:
            messages.error(request,'Error exchanging code for access token')
            return redirect(reverse('home:login'))

        profile_url = 'https://www.googleapis.com/oauth2/v1/userinfo'
        headers = {'Authorization': f'Bearer {access_token}'}

        response = requests.get(profile_url, headers=headers)
        profile_data = response.json()

        if 'name' in profile_data and 'email' in profile_data:
            name = profile_data['name']
            email = profile_data['email']
        else:
            messages.error(request,'Unable to Fetch Public Name or Email')
            return redirect(reverse('home:login'))
        
        # create or update user
        try:
            gmail_user = UserModel.objects.get(username=email)
        except UserModel.DoesNotExist:
            try:
                customer = stripe.Customer.create(
                    email=email,
                    name=name
                )
                                
                gmail_user = UserModel.objects.create_user(
                    username = email,
                    name = name,
                    password = access_token,
                    email_verified = True,
                    email = email,
                    is_active = True,
                    stripe_id = customer.id
                )
            except IntegrityError:
                messages.error(request,'A user with this email already exists')
                return redirect(reverse('home:login'))
            
        if gmail_user:
            login(request, gmail_user)
            return redirect(reverse('dashboard:home'))
        else:
            messages.error(request,'Something went wrong')
            return redirect(reverse('home:login'))