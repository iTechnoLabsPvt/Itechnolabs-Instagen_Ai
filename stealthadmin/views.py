import os
import json
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.http import HttpResponseForbidden
from django.views.generic import View
from django.core.paginator import Paginator
from django.contrib.auth.views import LoginView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.utils.text import slugify
from home.models import (
    Content, UserModel, Topic,
    SubscriptionModel
)
from dashboard.models import LLMModels,ChatBotModel
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.db import IntegrityError
from stealthadmin.forms import LLMModelForm, UserForm, SubscriptionForm
from chatbot.models import ChatBotResponseFeedback,ChatBotResponseReport
from django.db.models import Q
from stealth_ai.settings import BASE_DIR
class SuperAdminLoginView(LoginView):

    def __init__(self):
        self.template = 'superadmin_login.html'

    def get(self,request):
        if request.user.is_superuser:
            return redirect(reverse('stealthadmin:dashboard'))
        
        return render(request, self.template)
    
    def post(self,request):
         
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        email = str(email).strip()
        password = str(password).strip()

        user = authenticate(email=email, password=password) 

        try:
            user = UserModel.objects.get(email=email)
        except UserModel.DoesNotExist as user_exception:
            
            print(f"Exception: {user_exception}")
            messages.error(request,'Either Email Address or Password is Incorrect.Please try again')
            return render(request, self.template, {'form': request.POST})
        
        else:
            # check password
            if not user.check_password(password):
                messages.error(request,'Either Email Address or Password is Incorrect.Please try again')
                return render(request, self.template, {'form': request.POST})
            
        
            if not user.is_superuser:
                messages.warning(request,'Oops! You are not a superuser')
                return render(request, self.template, {'form': request.POST})

            login(request, user)
            # messages.success(request, "Login Successfully")
            return redirect(reverse('stealthadmin:dashboard'))


class AdminDashboardView(LoginRequiredMixin, UserPassesTestMixin, View):
    login_url = reverse_lazy('stealthadmin:superadmin_login')
    template_name = 'dashboard.html'
   

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if self.request.user.is_superuser:
            return HttpResponseForbidden()
        return redirect(self.login_url)

    def get(self,request):
        total_users = UserModel.objects.filter(is_superuser=False).count()
        context = {
            'total_users': total_users
        }
        return render(request, self.template_name, context)
    

class ListContentView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'content_list.html'
    login_url = reverse_lazy('stealthadmin:superadmin_login')

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if self.request.user.is_superuser:
            return HttpResponseForbidden()
        return redirect(self.login_url)

    def get(self, request, *args, **kwargs):
        contents = Content.objects.all().order_by('-created_at')
        return render(request, self.template_name, {'contents': contents})


class UpdateContentView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'add_content.html'
    login_url = reverse_lazy('stealthadmin:superadmin_login')

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if self.request.user.is_superuser:
            return HttpResponseForbidden()
        return redirect(self.login_url)

    def get(self, request, *args, **kwargs):
        content_id = kwargs.get('id')
        if content_id:
            content = get_object_or_404(Content, pk=content_id)
        else:
            content = None

        topics = Topic.objects.all()
        return render(request, self.template_name, {'topics': topics, 'content': content})

    def post(self, request, *args, **kwargs):
        data = request.POST
        name = data.get('name')
        title = data.get('title')
        topic_id = data.get('topic')
        content_text = data.get('content')
        content_is_shown=data.get('is_shown')
        if content_is_shown or content_is_shown =='on':
            is_shown=True
        else:
            is_shown=False
       
        
        # Validate topic
        if not topic_id:
            messages.error(request,'Add Topic First!.')
            return redirect('/admin/contents/add/')
        else:
            topic = get_object_or_404(Topic, pk=topic_id)
            

        content_id = kwargs.get('id')
        if content_id:
            content = get_object_or_404(Content, pk=content_id)
            content.name = name
            content.title = title
            content.slug =slugify(title)
            content.topic = topic
            content.content = content_text
            content.is_shown = is_shown
            content.save()  
            messages.success(request, 'Content updated successfully.')
        else:
            content = Content.objects.create(
                name=name,
                title=title,
                topic=topic,
                content=content_text,
                is_shown=is_shown
                
            )

        return redirect('/admin/contents/')


class ListTopicView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'topic_list.html'
    login_url = reverse_lazy('stealthadmin:superadmin_login')

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if self.request.user.is_superuser:
            return HttpResponseForbidden()
        return redirect(self.login_url)

    def get(self, request, *args, **kwargs):
        topics = Topic.objects.all()
        return render(request, self.template_name, {'topics': topics})

    def post(self, request, *args, **kwargs):
        action = request.POST.get('action')
        topic_id = request.POST.get('topic_id')
        topic_name = request.POST.get('topic')
        topic_is_shown=request.POST.get('is_shown')
        
        if topic_is_shown or topic_is_shown =='on':
            is_shown=True
        else:
            is_shown=False
            
        if action == 'delete':
            if topic_id:
                topic = get_object_or_404(Topic, pk=topic_id)
                topic.delete()
                messages.success(request,"Topic Created successfully")
        else:
            if topic_id:
                topic = get_object_or_404(Topic, pk=topic_id)
                topic.topic = topic_name
                topic.is_shown = topic_is_shown
                topic.save()
                messages.success(request,"Topic Updated successfully")
            else:
                try:
                    Topic.objects.create(topic=topic_name, is_shown=is_shown)
                except IntegrityError:
                    messages.error(request,"Topic with this name already exists")
                else:
                    messages.success(request,"Topic Created successfully")

        return redirect(reverse('stealthadmin:topics'))



class UpdateTopic(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'edit_topic.html'
    login_url = reverse_lazy('stealthadmin:superadmin_login')

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if self.request.user.is_superuser:
            return HttpResponseForbidden()
        return redirect(self.login_url)

    def get(self, request, *args, **kwargs):
        topic_id = kwargs.get('id')
        topic = get_object_or_404(Topic, pk=topic_id)
        return render(request, self.template_name, {'topic': topic})

    def post(self, request, *args, **kwargs):
        topic_id = kwargs.get('id')
        
        topic_name = request.POST.get('topic')
        topic_is_shown=request.POST.get('is_shown')

        if topic_is_shown or topic_is_shown == 'on':
            topic_is_shown=True
        else:
            topic_is_shown=False
        topic = get_object_or_404(Topic, pk=topic_id)
        if topic and topic_name:
            topic.topic = topic_name
            topic.is_shown=topic_is_shown
            topic.save()
            messages.success(request, 'Topic updated successfully.')
            return redirect('/admin/topics/')  # Redirect to the topic list view
        else:
            return render(request, self.template_name, {'topic': topic_name, 'error': 'Topic not found'})    

class UsersList(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'users_list.html'
    login_url = reverse_lazy('stealthadmin:superadmin_login')

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if not self.request.user.is_superuser:
            
            return redirect(self.login_url)

    def get(self, request, *args, **kwargs):
        query = request.GET.get('q')
        if query:
            user_list = UserModel.objects.filter(
                is_superuser=False
            ).filter(
                Q(name__icontains=query) |
                Q(email__icontains=query) |
                Q(job_title__icontains=query) |
                Q(company_name__icontains=query)
            ).order_by('-date_joined')
        else:
            user_list = UserModel.objects.filter(is_superuser=False).order_by('-date_joined')
        
        paginator = Paginator(user_list, 5)
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)

        return render(request, self.template_name, {'page_obj': page_obj, 'query': query})
    



class AddUserView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'add_user.html'
    login_url = reverse_lazy('stealthadmin:superadmin_login')

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if not self.request.user.is_superuser:
            return redirect(self.login_url)

    def get(self, request, *args, **kwargs):
        form = UserForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request, *args, **kwargs):
        form = UserForm(request.POST)
        if form.is_valid():
            try:
                form.save()
                messages.success(request, 'User added successfully.')
                return redirect('stealthadmin:users_list')  # Assuming you have a URL named 'users_list'
            except IntegrityError as e:
                form.add_error(None, 'A user with this email or username already exists.')
                messages.error(request, 'Error adding user. Please check the form.')
                return render(request, self.template_name, {'form': form})
        else:
            messages.error(request, 'Error adding user. Please check the form.')
            return render(request, self.template_name, {'form': form})



class EditUserView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'edit_user.html'
    login_url = reverse_lazy('stealthadmin:superadmin_login')

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if not self.request.user.is_superuser:
            return redirect(self.login_url)

    def get(self, request, user_id, *args, **kwargs):
        user = get_object_or_404(UserModel, id=user_id)
        form = UserForm(instance=user)
        return render(request, self.template_name, {'form': form})

    def post(self, request, user_id, *args, **kwargs):
        user = get_object_or_404(UserModel, id=user_id)
        form = UserForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, 'User updated successfully.')
            return redirect('stealthadmin:users_list')  # Assuming you have a URL named 'users_list'
        else:
            messages.error(request, 'Error updating user. Please check the form.')
            return render(request, self.template_name, {'form': form})

class DeleteUserView(LoginRequiredMixin, UserPassesTestMixin, View):
    login_url = reverse_lazy('stealthadmin:superadmin_login')

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if not self.request.user.is_superuser:
            return redirect(self.login_url)

    def post(self, request, user_id, *args, **kwargs):
        user = get_object_or_404(UserModel, id=user_id)
        user.delete()
        messages.success(request, 'User deleted successfully.')
        return redirect('stealthadmin:users_list')



class LLMModelListView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'llm_model_list.html'
    login_url = reverse_lazy('stealthadmin:superadmin_login')

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if not self.request.user.is_superuser:
            return redirect(self.login_url)

    def get(self, request):
        query = request.GET.get('q')
        if query:
            llm_model_list = LLMModels.objects.filter(
                Q(name__icontains=query) |
                Q(api_name__icontains=query) |
                Q(provider__icontains=query)
            )
        else:
            llm_model_list = LLMModels.objects.all()

        paginator = Paginator(llm_model_list.order_by('-id'), 30)
        page_number = request.GET.get('page')
        llm_models = paginator.get_page(page_number)
        return render(request, self.template_name, {'llm_models': llm_models, 'query': query})
    



class CreateLLMModelView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'create_llm_model.html'
    login_url = reverse_lazy('stealthadmin:superadmin_login')

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if not self.request.user.is_superuser:
            return redirect(self.login_url)

    def get(self, request):
        form = LLMModelForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        form = LLMModelForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Model created successfully.')
            return redirect('stealthadmin:llm_model_list')  
        return render(request, self.template_name, {'form': form})
    

class UpdateLLMModelView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'update_llm_model.html'
    login_url = reverse_lazy('stealthadmin:superadmin_login')

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if not self.request.user.is_superuser:
            return redirect(self.login_url)

    def get(self, request, model_id):
        model_instance = LLMModels.objects.get(id=model_id)
        form = LLMModelForm(instance=model_instance)
        return render(request, self.template_name, {'form': form})

    def post(self, request, model_id):
        model_instance = LLMModels.objects.get(id=model_id)
        form = LLMModelForm(request.POST, instance=model_instance)
        if form.is_valid():
            form.save()
            messages.success(request, 'Model updated successfully.')
            return redirect('stealthadmin:llm_model_list') 
        return render(request, self.template_name, {'form': form})
    

class DeleteLLMModelView(LoginRequiredMixin, UserPassesTestMixin, View):
    login_url = reverse_lazy('stealthadmin:superadmin_login')
    

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if not self.request.user.is_superuser:
            return redirect(self.login_url)
        
    def post(self, request, model_id):
        model_instance = LLMModels.objects.get(id=model_id)
        model_instance.delete()
        messages.success(request, 'Model deleted successfully.')
        return redirect('stealthadmin:llm_model_list')



class ChatBotListView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'chatbot_list.html'
    login_url = reverse_lazy('stealthadmin:superadmin_login')

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if not self.request.user.is_superuser:
            return redirect(self.login_url)

    def get(self, request):
        query = request.GET.get('q')
        if query:
            chatbot_list = ChatBotModel.objects.filter(
                Q(chatbot_name__icontains=query) 
            ).order_by('chatbot_name')
        else:
            chatbot_list = ChatBotModel.objects.all().order_by("chatbot_name")

        paginator = Paginator(chatbot_list, 5)
        page_number = request.GET.get('page')
        chatbots = paginator.get_page(page_number)
        return render(request, self.template_name, {'chatbots': chatbots, 'query': query})
    
    

class DeleteChatBotView(LoginRequiredMixin, UserPassesTestMixin, View):
    login_url = reverse_lazy('stealthadmin:superadmin_login')
    

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if not self.request.user.is_superuser:
            return redirect(self.login_url)
        
    def post(self, request, chatbot_id):
        model_instance = ChatBotModel.objects.get(id=chatbot_id)
        model_instance.delete()
        messages.success(request, 'ChatBot deleted successfully.')
        return redirect('stealthadmin:chatbot_list')
    

class Logout(View):

    def __init__(self):
        self.login_url = reverse('stealthadmin:superadmin_login')
    
    def get(self, request):
        logout(request)
        messages.warning(request,"Logged Out Successfully")
        return redirect(self.login_url)
    

class FeedbackListView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'feedback_list.html'
    login_url = reverse_lazy('stealthadmin:superadmin_login')

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if not self.request.user.is_superuser:
            return redirect(self.login_url)

    def get(self, request):
        query = request.GET.get('q')
        if query:
            feedback_list = ChatBotResponseFeedback.objects.select_related('chatbot').filter(
                Q(chatbot__chatbot_name__icontains=query) |
                Q(input_question__icontains=query) |
                Q(output_response__icontains=query) 
               
            )
        else:
            feedback_list = ChatBotResponseFeedback.objects.select_related('chatbot').all()

        paginator = Paginator(feedback_list, 5)
        page_number = request.GET.get('page')
        feedbacks = paginator.get_page(page_number)
        return render(request, self.template_name, {'feedbacks': feedbacks, 'query': query})


class ReportListView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'report_list.html'
    login_url = reverse_lazy('stealthadmin:superadmin_login')

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if not self.request.user.is_superuser:
            return redirect(self.login_url)

    def get(self, request):
        query = request.GET.get('q', '')
        if query:
            report_list = ChatBotResponseReport.objects.select_related('chatbot').filter(
                Q(chatbot__chatbot_name__icontains=query) |
                Q(input_question__icontains=query) |
                Q(output_response__icontains=query) |
                Q(report_reason__icontains=query)
            )
        else:
            report_list = ChatBotResponseReport.objects.select_related('chatbot').all()

        paginator = Paginator(report_list, 5)
        page_number = request.GET.get('page')
        reports = paginator.get_page(page_number)
        return render(request, self.template_name, {'reports': reports, 'query': query})
    

class SubsciptionListView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'subscription_list.html'
    login_url = reverse_lazy('stealthadmin:superadmin_login')

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if not self.request.user.is_superuser:
            
            return redirect(self.login_url)

    def get(self, request, *args, **kwargs):
        subscription_list = SubscriptionModel.objects.all()
        return render(request, self.template_name, {'subscription_list': subscription_list})

class AddSubscriptionView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'add_subscription.html'
    login_url = reverse_lazy('stealthadmin:superadmin_login')

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if not self.request.user.is_superuser:
            return redirect(self.login_url)

    def get(self, request, *args, **kwargs):
        form = SubscriptionForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request, *args, **kwargs):
        form = SubscriptionForm(request.POST)
        if form.is_valid():
            try:
                form.save()
                messages.success(request, 'Plan added successfully.')
                return redirect('stealthadmin:subscription_list')  # Assuming you have a URL named 'users_list'
            except IntegrityError as e:
                form.add_error(None, 'A plan with this title already exists.')
                messages.error(request, 'Error adding user. Please check the form.')
                return render(request, self.template_name, {'form': form})
        else:
            messages.error(request, 'Error adding plan. Please check the form.')
            return render(request, self.template_name, {'form': form})
        
class EditSubscriptionView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'edit_subscription.html'
    login_url = reverse_lazy('stealthadmin:superadmin_login')

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if not self.request.user.is_superuser:
            return redirect(self.login_url)

    def get(self, request, plan_id, *args, **kwargs):
        plan = get_object_or_404(SubscriptionModel, id=plan_id)
        form = SubscriptionForm(instance=plan)
        return render(request, self.template_name, {'form': form})

    def post(self, request, plan_id, *args, **kwargs):
        plan = get_object_or_404(SubscriptionModel, id=plan_id)
        form = SubscriptionForm(request.POST, instance=plan)
        if form.is_valid():
            form.save()
            messages.success(request, 'Plan updated successfully.')
            return redirect('stealthadmin:subscription_list')  # Assuming you have a URL named 'users_list'
        else:
            messages.error(request, 'Error updating plan. Please check the form.')
            return render(request, self.template_name, {'form': form})
        


class StripeView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'stripe_keys.html'
    login_url = reverse_lazy('stealthadmin:superadmin_login')
    stripe_file = 'stripe.json'

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if not self.request.user.is_superuser:
            return redirect(self.login_url)

    def get(self, request, *args, **kwargs):


        if os.path.exists(self.stripe_file):
            with open(self.stripe_file, 'r') as file:
                stripe_data = json.load(file)
        else:
            default_data = {'secret_key': '','webhook_endpoint_secret': ''}
            with open(self.stripe_file, 'w') as file:
                json.dump(default_data, file, indent=4)
            stripe_data = default_data
        
        return render(request, self.template_name, {'stripe_data': stripe_data})
    
    def post(self, request, *args, **kwargs):

        secret_key = request.POST.get('secret_key') or ''
        webhook_endpoint_secret = request.POST.get('webhook_endpoint_secret') or ''

        data = {'secret_key':secret_key,'webhook_endpoint_secret':webhook_endpoint_secret}
        with open(self.stripe_file, 'w') as file:
            json.dump(data, file, indent=4)

        messages.success(request, "Data Saved Successfully")
        return redirect(reverse('stealthadmin:stripe_crud'))
    




class KeysView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'keys.html'
    login_url = reverse_lazy('stealthadmin:superadmin_login')
    keys_file = BASE_DIR / 'keys.json'

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if not self.request.user.is_superuser:
            return redirect(self.login_url)

    def get(self, request, *args, **kwargs):
        if os.path.exists(self.keys_file):
            with open(self.keys_file) as file:
                keys_data = json.load(file)
        else:
            default_data = {
                'mistral_api_key': '',
                'openai_api_key': '',
                'serp_api_key': ''
            }
            with open(self.keys_file, 'w') as file:
                json.dump(default_data, file, indent=4)
                
            keys_data = default_data
        
        return render(request, self.template_name, {'keys_data': keys_data})
    
    def post(self, request, *args, **kwargs):
        mistral_api_key = request.POST.get('mistral_api_key') or ''
        openai_api_key = request.POST.get('openai_api_key') or ''
        serp_api_key = request.POST.get('serp_api_key') or ''

        data = {
            'mistral_api_key': mistral_api_key,
            'openai_api_key': openai_api_key,
            'serp_api_key': serp_api_key
        }
        with open(self.keys_file, 'w') as file:
            json.dump(data, file, indent=4)

        messages.success(request, "API Keys Saved Successfully")
        return redirect(reverse('stealthadmin:keys_crud'))


class DefaultModelsView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'default_keys.html'
    login_url = reverse_lazy('stealthadmin:superadmin_login')
    file = BASE_DIR / 'config.json'

    def test_func(self):
        return self.request.user.is_superuser

    def handle_no_permission(self):
        if not self.request.user.is_superuser:
            return redirect(self.login_url)

    def get(self, request, *args, **kwargs):
        default_model_data = {}
        
        if os.path.exists(self.file):
            with open(self.file) as file:
                default_model_data = json.load(file)
        else:
            messages.error(request,'Config file not found')
        
        return render(request, self.template_name, {'default_model_data': default_model_data})
    
    def post(self, request, *args, **kwargs):
        
        sqlagent_open_ai_model = request.POST.get('sqlagent_open_ai_model') or ''
        default_openai_model = request.POST.get('default_openai_model') or ''
        default_mistral_model = request.POST.get('default_mistral_model') or ''

        data = {
            "sqlagent_open_ai_model": sqlagent_open_ai_model,
            "default_openai_model": default_openai_model,
            "default_mistral_model": default_mistral_model
        }
        with open(self.file, 'w') as file:
            json.dump(data, file, indent=4)

        messages.success(request, "Deafult Models Saved Successfully")
        return redirect(reverse('stealthadmin:default_models_crud'))