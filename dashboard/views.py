from django.http import Http404, JsonResponse
from django.views import View
from django.shortcuts import render,redirect
from django.urls import reverse
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from dashboard.models import ChatBotModel, FinetuneModel
from dashboard.chatbot_data import available_templates, finetune_base_models
from dashboard.models import LLMModels, chatbot_info_details
from home.models import SubscriptionModel, UserModel
from django.db.models import Count, Q
from chatbot.models import ChatBotModel
from django.views.decorators.csrf import csrf_exempt
from stealth_ai.settings import STRIPE_SECRET_KEY, STRIPE_WEBHOOK_ENDPOINT_SCERET, FREE_PLAN_NO_OF_RUNS
from django.contrib.auth import update_session_auth_hash
from django.db.models import Sum
import stripe

stripe.api_key = STRIPE_SECRET_KEY

def dashboard_context_processor(request):
    have_subscription = False
    if request.user.is_authenticated:
        have_subscription = (UserModel.objects.get(id=request.user.id)).have_subscription
        
    return {
        'have_subscription': have_subscription
    }

class Dashboard(LoginRequiredMixin, View):

    def __init__(self):
        self.template = 'index.html'
        self.login_url = reverse('home:login')

    def get(self,request):

        show_quota_warning = False
        total_runs = ChatBotModel.objects.filter(chatbot_of=request.user).aggregate(total_runs=Sum('no_of_runs'))['total_runs']
        total_runs = total_runs or 0
        
        user = request.user

        if not user.have_subscription and total_runs >= FREE_PLAN_NO_OF_RUNS:
            show_quota_warning = True
        
        if (user.have_subscription and user.subscription and total_runs >= user.subscription.no_of_runs):
            show_quota_warning = True
            
        context = {
            'show_quota_warning' : show_quota_warning,
            'sidebar_section' : 'dashboard',
            'chatbot_templates' : available_templates
        }
        return render(request, self.template,context=context)
    
class ComposeChatBotView(LoginRequiredMixin, View):

    def __init__(self):
        self.template = 'compose_chatbot.html'
        self.login_url = reverse('home:login')

    def get(self,request,pk):

        try:
            chatBot = ChatBotModel.objects.get(pk=pk,chatbot_of=request.user)
            test_url = f"/chat/{chatBot.uuid}/"
        except ChatBotModel.DoesNotExist:
            raise Http404('No Chatbot Found')
        
        open_ai_ft_models = FinetuneModel.objects.filter(model_of=request.user,provider="openai",status="succeeded").exclude(deployed=False).values("id","model_name","finetuned_model_api_name")
        mistral_ai_ft_models = FinetuneModel.objects.filter(model_of=request.user,provider="mistral",status="Completed").exclude(deployed=False).values("id","model_name","finetuned_model_api_name")
        llm_models = LLMModels.objects.all().values('name','api_name')

        nodes_for_free_user = []

        if not request.user.have_subscription:
            nodes_for_free_user = ['input','output','openai_llm','mistral_llm']
            
        context = {
            'pk' : pk,
            'sidebar_section' : 'compose_chatbot',
            'compose_chatbot' : True,
            'mistral_models' : llm_models.filter(provider='mistral'),
            'open_ai_models' : llm_models.filter(provider='openai'),
            'chatbot_name' : chatBot.chatbot_name,
            'chatbot_test_url' : test_url,
            'open_ai_ft_models' : open_ai_ft_models,
            'mistral_ai_ft_models' : mistral_ai_ft_models,
            'nodes_for_free_user' : nodes_for_free_user
        }
        return render(request, self.template,context=context)
    

class FinetuneLlmIndexView(LoginRequiredMixin, View):

    def __init__(self):
        self.template = 'finetune_index.html'
        self.login_url = reverse('home:login')


    def get(self,request):

        if not request.user.have_subscription:
            messages.warning(request, 'Please upgrade to use this feature !')
            return redirect(reverse('dashboard:home'))
    
        context = {
            'sidebar_section' : 'dashboard',
            'available_fined_tuned_models' : finetune_base_models
        }
        return render(request, self.template,context=context)
   
class ChangePasswordView(LoginRequiredMixin, View):

    def __init__(self):
        self.template = 'change_password.html'
        self.login_url = reverse('home:login')

    def get(self,request):
        context = {
            'sidebar_section' : 'dashboard'
        }
        return render(request, self.template,context=context)
    
    def post(self, request):

        """
            Handle POST requests to change the user's password.

            Args:
                request (HttpRequest): The HTTP request object.

            Returns:
                HttpResponse: The HTTP response after changing the password.
        """
        user = request.user

        current_password = request.POST.get('current_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')

        if not (current_password and new_password and confirm_password):
            messages.error(request, "Please fill all the fields.")
            return redirect(reverse('dashboard:change_password'))

        if not user.check_password(current_password):
            messages.error(request, "Current Password is incorrect")
            return redirect(reverse('dashboard:change_password'))
        
        if new_password != confirm_password:
            messages.error(request, "Confirm password didn't match.")
            return redirect(reverse('dashboard:change_password'))
        
        user.set_password(new_password)
        user.save()

        # Update the session to prevent the user from getting logged out
        update_session_auth_hash(request, user)

        # Display success message using Django messages framework
        messages.success(request, 'Password changed successfully!')
        return redirect(reverse('dashboard:change_password'))
    
class ProfileView(LoginRequiredMixin, View):

    def __init__(self):
        self.template = 'profile.html'
        self.login_url = reverse('home:login')

    def get(self,request):
        context = {
            'sidebar_section' : 'dashboard'
        }
        return render(request, self.template,context=context)
    
    def post(self,request):

        user = request.user

        if 'user_full_name' in request.POST and request.POST['user_full_name'].strip():
            user.name = request.POST['user_full_name'].strip()

        if 'company_name' in request.POST and request.POST['company_name'].strip():
            user.company_name = request.POST['company_name'].strip()

        if 'job_title' in request.POST and request.POST['job_title'].strip():
            user.job_title = request.POST['job_title'].strip()

        user.save()
        messages.success(request, 'Changes saved successfully!')
        return redirect(reverse('dashboard:profile'))
    
class ChatExportOptions(LoginRequiredMixin, View):

    def __init__(self):
        self.template = 'chat_export_options.html'
        self.login_url = reverse('home:login')

    def get(self,request,pk):

        if not request.user.have_subscription:
            messages.warning(request, 'Please upgrade to use this feature !')
            return redirect(reverse('dashboard:home'))
        
        try:
            chatBot = ChatBotModel.objects.get(pk=pk,chatbot_of=request.user)
        except ChatBotModel.DoesNotExist:
            raise Http404('No Chatbot Found')
        
        domain = request.META['HTTP_HOST']
        url = reverse('chatbot:chat',kwargs={'chatbot_uuid': chatBot.uuid})
        api_url = reverse('chatbot:api', kwargs={'chatbot_uuid': chatBot.uuid})
        popup_url = reverse('chatbot:load_chatbot_script', kwargs={'uuid': chatBot.uuid})

        popup_script = f"""<script src="https://{domain}{popup_url}" defer></script>"""

        context = {
            'chatbot_url' : f'https://{domain}{url}',
            'chatbot_api_url': f'https://{domain}{api_url}',
            'popup_script': popup_script,
            'chatbot_name' : chatBot.chatbot_name,
            'sidebar_section' : 'compose_chatbot',
            'pk' : pk
        }
        return render(request, self.template,context=context)
    
class ChatBotInfo(LoginRequiredMixin, View):

    def __init__(self):
        self.template = 'chat_general.html'
        self.login_url = reverse('home:login')

    def get(self,request,pk):

        if not request.user.have_subscription:
            messages.warning(request, 'Please upgrade to use this feature !')
            return redirect(reverse('dashboard:home'))
        
        try:
            chatBot = ChatBotModel.objects.get(pk=pk,chatbot_of=request.user)
        except ChatBotModel.DoesNotExist:
            raise Http404('No Chatbot Found')
                
        if 'remove_logo' in request.GET:
            chatBot.logo = None
            chatBot.save()
            messages.success(request, 'Logo removed successfully')
            return redirect(reverse('dashboard:chatbot_info',kwargs={'pk': pk}))

        context = {
            'sidebar_section' : 'compose_chatbot',
            'pk' : pk,
            'logo': chatBot.logo,
            'chatbot_info' : chatBot.chatbot_info
        }
        return render(request, self.template,context=context)
    
    def post(self,request,pk):

        if not request.user.have_subscription:
            messages.warning(request, 'Please upgrade to use this feature !')
            return redirect(reverse('dashboard:home'))
            
        try:
            chatBot = ChatBotModel.objects.get(pk=pk,chatbot_of=request.user)
        except ChatBotModel.DoesNotExist:
            raise Http404('No Chatbot Found')
        else:

            if 'logo' in request.FILES:
                chatBot.logo = request.FILES['logo']

            chatbot_info = chatbot_info_details()

            if 'interface_name' in request.POST:
                chatbot_info['interface_name'] = request.POST['interface_name'].strip()

            if 'description' in request.POST:
                chatbot_info['description'] = request.POST['description'].strip()

            if 'disclaimer' in request.POST:
                chatbot_info['disclaimer'] = request.POST['disclaimer'].strip()

            chatBot.chatbot_info = chatbot_info
            chatBot.save()

            messages.success(request, 'Changes saved successfully')
            return redirect(request.path)
        
class WhatsappExportOptions(LoginRequiredMixin, View):

    def __init__(self):
        self.template = 'whatsapp_export_options.html'
        self.login_url = reverse('home:login')

    def get(self, request, pk):

        if not request.user.have_subscription:
            messages.warning(request, 'Please upgrade to use this feature !')
            return redirect(reverse('dashboard:home'))
        
        try:
            chatBot = ChatBotModel.objects.get(pk=pk, chatbot_of=request.user)
        except ChatBotModel.DoesNotExist:
            raise Http404('No Chatbot Found')
        
        domain = request.META['HTTP_HOST']
        url = reverse('chatbot:whatsapp', kwargs={'chatbot_uuid': chatBot.uuid})
        
        context = {
            'pk': pk,
            'sidebar_section' : 'compose_chatbot',
            'chatbot_url': f'https://{domain}{url}',
            'twilio_account_sid': chatBot.twilio_config.get('sid', '') if chatBot.twilio_config.get('sid', '') else '',
            'twilio_auth_token': chatBot.twilio_config.get('auth_token', '') if chatBot.twilio_config.get('auth_token', '') else '',
            'twilio_phone_number': chatBot.twilio_config.get('twilio_phone_number', '') if chatBot.twilio_config.get('twilio_phone_number', '') else ''
        }
        return render(request, self.template, context=context)

    def post(self, request, pk):
        try:
            chatBot = ChatBotModel.objects.get(pk=pk, chatbot_of=request.user)
        except ChatBotModel.DoesNotExist:
            raise Http404('No Chatbot Found')

        sid = request.POST.get('twilio_account_sid')
        auth_token = request.POST.get('twilio_auth_token')
        twilio_phone_number = request.POST.get('twilio_phone_number')

        chatBot.twilio_config['sid'] = sid
        chatBot.twilio_config['auth_token'] = auth_token
        chatBot.twilio_config['twilio_phone_number'] = twilio_phone_number
        chatBot.save()

        messages.success(request, 'Changes Saved Successfully')
        return redirect('dashboard:whatsapp_options', pk=pk)
    
    
class ChatBotFeedbackReportView(LoginRequiredMixin, View):
    template_name = 'chatbot_analytics.html'
    login_url = 'home:login'
    
    def get(self, request):
        user = request.user
        
        if not user.have_subscription:
            messages.warning(request, 'Please upgrade to use this feature !')
            return redirect(reverse('dashboard:home'))
        
        show_quota_warning = False
        total_runs = ChatBotModel.objects.filter(chatbot_of=request.user).aggregate(total_runs=Sum('no_of_runs'))['total_runs']

        if not user.have_subscription and total_runs >= FREE_PLAN_NO_OF_RUNS:
            show_quota_warning = True
        
        if (user.have_subscription and user.subscription and total_runs >= user.subscription.no_of_runs):
            show_quota_warning = True

        feedback_analytics = ChatBotModel.objects.filter(chatbot_of=user).annotate(
            positive_feedback_count=Count('chatbotresponsefeedback', filter=Q(chatbotresponsefeedback__is_positive_feedback=True)),
            negative_feedback_count=Count('chatbotresponsefeedback', filter=Q(chatbotresponsefeedback__is_positive_feedback=False)),
        ).values('id', 'chatbot_name', 'positive_feedback_count', 'negative_feedback_count','no_of_runs')

        report_analytics = ChatBotModel.objects.filter(chatbot_of=user).annotate(
            report_count=Count('chatbotresponsereport')
        ).values('report_count')

        chatbot_analytics = zip(feedback_analytics,report_analytics)

        context = {
            'show_quota_warning' : show_quota_warning,
            'sidebar_section': 'dashboard',
            'chatbot_analytics': list(chatbot_analytics)
        }
        
        return render(request, self.template_name, context=context)
    
"""
Stripe Modules and views
"""

class SubscribeView(LoginRequiredMixin, View):
    """
        A view for subscribing to different plans.
    """

    def __init__(self):
        self.template = "subscribe.html"
        self.login_url = reverse('home:login')

    def test_func(self):
        return not self.request.user.is_staff
    
    def get(self, request):
        """
            Handle GET requests to render the subscription page.

            Args:
                request (HttpRequest): The HTTP request object.

            Returns:
                HttpResponse: The HTTP response containing the rendered subscription page.
        """
        subscription_plans = SubscriptionModel.objects.filter(price__gt=0).order_by('price')
        user_subscription = UserModel.objects.get(id=request.user.id)

        context = {
            'subscription_plans': subscription_plans,
            'user_subscription': user_subscription.subscription,
            'user_have_subscription' : user_subscription.have_subscription,
            'sidebar_section' : 'dashboard',
        }
        return render(request, self.template, context)
    
    def post(Self, request):

        user = request.user
        chatbot_count = ChatBotModel.objects.filter(chatbot_of=user).count()

        if chatbot_count > 1:
            messages.error(request, f'To cancel the subscription you have to delete all the chatbots.')
            return redirect(reverse('dashboard:subscribe'))

        if user.stripe_subscription_id:
            
            stripe.Subscription.modify( # cancel user subscription
                user.stripe_subscription_id,
                cancel_at_period_end=True,
            )
            user.have_subscription = False
            user.subscription = None
            user.stripe_subscription_id = None
            user.save()
            
            messages.success(request,'Subscription Cancelled Successfully')
    
        return redirect(reverse('dashboard:subscribe'))
class BuySubscribeView(LoginRequiredMixin, View):

    def __init__(self):
        self.login_url = reverse('home:login')

    def test_func(self):
        return not self.request.user.is_staff

    def get(self, request, plan_id):
            
        if SubscriptionModel.objects.filter(id=plan_id).exists():
            planObj = SubscriptionModel.objects.get(id=plan_id)
            user=UserModel.objects.get(id=request.user.id)
        else:
            raise Http404
        
        if not user.stripe_id:
            customer = stripe.Customer.create(
                email=user.email,
                name=user.get_full_name(),
            )
            user.stripe_id = customer.id
            user.save()

        chatbot_count = ChatBotModel.objects.filter(chatbot_of=user).count()
        
        if planObj.no_of_chatbots < chatbot_count :
            messages.error(request, "You need to delete chatbot with your current plan before downgrading subscriptions plan.")
            return redirect(reverse("dashboard:subscribe"))       
        
        else:      
            metadata = {
                'subscription_id': planObj.id, 
                'stripe_product_id': planObj.stripe_product_id, 
                'stripe_price_id': planObj.stripe_price_id
            }

            checkout_session = stripe.checkout.Session.create(
                line_items=[{
                    'price': planObj.stripe_price_id,
                    'quantity': 1,
                }],

                customer = user.stripe_id,
                metadata=metadata, 
                currency="usd",
                mode='subscription', #'payment',
                billing_address_collection='auto',
                success_url=f"{request.scheme}://{request.META['HTTP_HOST']}" + "/dashboard/confirm-subscription/?action=payment_success&session_id={CHECKOUT_SESSION_ID}",
                cancel_url=f"{request.scheme}://{request.META['HTTP_HOST']}" + "/dashboard/confirm-subscription/?action=payment_cancelled&session_id={CHECKOUT_SESSION_ID}",
            )

            return redirect(checkout_session.url)
        

class ConfirmSubscribeView(LoginRequiredMixin, View):
    """
    A view to handle confirming subscription after a successful payment or when payment is cancelled.
    """


    def __init__(self):

        """
        Initialize view attributes.
        """
        self.template = "dashboard/subscribe.html"
        self.login_url = reverse('home:login')

    def test_func(self):
         
        """
        Check if the user is not staff and has access.
        """
        return not self.request.user.is_staff

    def get(self, request):

        """
        Handle GET request.

        Parameters:
        - request: HttpRequest object

        Returns:
        - HttpResponse object
        """

        session_id = request.GET.get("session_id")
        action = request.GET.get("action")
        session_obj = stripe.checkout.Session.retrieve(session_id)

        if action == "payment_success":

            try:
                customer = session_obj.customer
                metadata = session_obj.metadata
                subscription_id = metadata.subscription_id
                stripe_product_id = metadata.stripe_product_id
                stripe_price_id = metadata.stripe_price_id
            except Exception as e:
                messages.error(request,str(e))
            else:
                try:
                    subObj = SubscriptionModel.objects.get(id=subscription_id,stripe_product_id=stripe_product_id,stripe_price_id=stripe_price_id)
                except SubscriptionModel.DoesNotExist:
                    messages.warning(request,"Subscription Plan Doesn't exist")
                else:

                    try:
                        user = UserModel.objects.get(id=request.user.id,stripe_id=customer)
                    except UserModel.DoesNotExist:

                        messages.error(request,"User Doesn't Exists")
                        return redirect(reverse("dashboard:subscribe"))                      

                    else:
                        if user.have_subscription and user.subscription and user.stripe_subscription_id: # check if already subscription available, if yes cancel it
                            cancel = stripe.Subscription.modify( # this will cancel user old subscription
                                user.stripe_subscription_id,
                                cancel_at_period_end=True,
                            )
                            user.have_subscription = False
                            user.subscription = None
                            user.stripe_subscription_id = None
                            user.save()

                            messages.success(request,'Subscription Changed succesfully')
                        else:
                            messages.success(request,'Subscription subscribed succesfully')   

                        UserModel.objects.filter(id=request.user.id,stripe_id=customer).update(have_subscription=True,subscription = subObj,stripe_subscription_id=session_obj.subscription)
                        return redirect(reverse("dashboard:subscribe"))

        elif action == "payment_cancelled":

            messages.error(request,'Payment Cancelled')
        else:
            messages.error(request,'Payment UnSuccessful')
        
        return redirect(reverse("dashboard:subscribe"))



@csrf_exempt
def stripe_webhook(request):
    """
    Handle incoming Stripe webhook events.

    Parameters:
    - request (HttpRequest): The incoming HTTP request.

    Returns:
    - JsonResponse: A JSON response indicating the success or failure of processing the webhook event.
    """
    
    event = None
    payload = request.body
    sig_header = request.headers['STRIPE_SIGNATURE']

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, STRIPE_WEBHOOK_ENDPOINT_SCERET
        )
    except ValueError as e:
        # Invalid payload
        raise e
    except stripe.error.SignatureVerificationError as e:
        # Invalid signature
        raise e
    # Handle the event
    event_type = event['type']
    
    try:
        stripe_id = event.data.object.customer
    except Exception as e:
        # raise e
        return JsonResponse({'success' :False})
        
    try:
        userObj = UserModel.objects.get(stripe_id=stripe_id)
    except UserModel.DoesNotExist:
        return JsonResponse({'success':False})
    
    if event_type in ['invoice.payment_failed','charge.failed','subscription.payment_failed','customer.subscription.deleted']:
        userObj.have_subscription = False
        userObj.save()
    elif event_type in ['invoice.payment_succeeded','subscription.payment_succeeded','charge.succeeded','invoice.paid']:
        if userObj.subscription:
            userObj.have_subscription = True
            userObj.save()
    else:
        print('Unhandled event type {}'.format(event['type']))
        pass

    return JsonResponse({'success' :True})
