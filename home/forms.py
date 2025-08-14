from django import forms

class RegistrationForm(forms.Form):
    name = forms.CharField(max_length=100, label='Name')
    email = forms.EmailField(label='Email')
    job_title = forms.CharField(max_length=100, label='Job Title')
    company_name = forms.CharField(max_length=100, label='Company Name')

