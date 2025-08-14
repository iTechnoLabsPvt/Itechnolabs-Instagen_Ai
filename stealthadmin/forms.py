from django import forms
from django.contrib.auth.models import User
from home.models import UserModel , SubscriptionModel
from dashboard.models import LLMModels

class UserForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(UserForm, self).__init__(*args, **kwargs)
        self.fields['name'].required = True
        self.fields['email'].required = True
        self.fields['password'].required = True
        self.fields['stripe_id'].disabled = True
        self.fields['stripe_subscription_id'].disabled = True

    class Meta:
        model = UserModel
        fields = ['name', 'email_verified','password', 'job_title', 'company_name', 'have_subscription', 'stripe_id', 'stripe_subscription_id','email']

        error_messages = {
            'name': {
                'required': 'Name is required.',
            },
            'email': {
                'required': 'Email is required.',
            },
            'password': {
                'required': 'Password is required.',
            },
           
        }

class SubscriptionForm(forms.ModelForm):

    class Meta:
        model = SubscriptionModel
        fields = ['title', 'price', 'description','features','no_of_runs','no_of_chatbots']

        error_messages = {
            'tile': {
                'required': 'Product title is required.',
            },
            'price': {
                'required': 'Product Price is required.',
            },
            'no_of_chatbots': {
                'required': 'No of chatbots is required.',
            },            
            'no_of_runs': {
                'required': 'No of runs is required.',
            }
        }

class LLMModelForm(forms.ModelForm):
    class Meta:
        model = LLMModels
        fields = ['name', 'api_name', 'provider']

    name = forms.CharField(
        max_length=50, 
        required=True, 
        widget=forms.TextInput(attrs={'placeholder': 'Enter model name'})
    )
    
    api_name = forms.CharField(
        max_length=50, 
        required=True, 
        widget=forms.TextInput(attrs={'placeholder': 'Enter API name'})
    )
    




