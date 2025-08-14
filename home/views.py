from django.shortcuts import render
from django.views import View
from home.models import SubscriptionModel


# Create your views here.
class Home(View):
    def get(self, request):
        self.template = "instagen/pages/index.html"
        return render(request, self.template)


class Terms_Conditions(View):
    def get(self, request):
        self.template = "instagen/pages/termsandcondition.html"
        return render(request, self.template)


class Privacy_Policy(View):
    def get(self, request):
        self.template = "instagen/pages/privacypolicy.html"
        return render(request, self.template)


class Pricing(View):
    template_name = "instagen/pages/pricing.html"

    def get(self, request, *args, **kwargs):
        pricing_options = SubscriptionModel.objects.all().order_by("price")
        context = {"pricing_options": pricing_options}
        return render(request, self.template_name, context)


class LearnPage(View):
    template_name = "instagen/pages/learnMore.html"

    def get(self, request):
        self.template = "instagen/pages/learnMore.html"
        return render(request, self.template)


class AboutPage(View):
    def get(self, request):
        self.template = "instagen/pages/aboutus.html"
        return render(request, self.template)
