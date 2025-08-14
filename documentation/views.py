from django.shortcuts import render
from django.http import Http404
from django.views import View
from django.shortcuts import render, get_object_or_404
from home.models import Topic,Content
from django.db.models import Prefetch

class Documentation(View):
    template_name = "doc.html"
    
    def get(self, request):
        # Retrieve all topics, prefetch related content
        topic_list = Topic.objects.filter(is_shown=True).prefetch_related(
            Prefetch('content_set', queryset=Content.objects.filter(is_shown=True).order_by('pk'))
        ).order_by('pk')
        
        context = {
            'topic_list': topic_list,
        }
        return render(request, self.template_name, context)
    
class ContentView(View):
    template_name = "content.html"
    
    def get(self, request, slug):
        # Retrieve all topics from the database
        topic_list = Topic.objects.filter(is_shown=True).prefetch_related(
            Prefetch('content_set', queryset=Content.objects.filter(is_shown=True).order_by('pk'))
        ).order_by('pk')
        
        # Get the content based on the slug
        try:
            content = Content.objects.get(slug=slug)
        except Content.DoesNotExist:
            raise Http404
        
        # Pass the topic list and content to the template context
        context = {
            'topic_list': topic_list,
            'content': content
        }

        # Render the template with the provided context
        return render(request, self.template_name, context) 
     
class TopicView(View):
    template_name = "topic.html"
    
    def get(self, request, slug):
        # Retrieve all topics from the database
        topic_list = Topic.objects.filter(is_shown=True).prefetch_related(
            Prefetch('content_set', queryset=Content.objects.filter(is_shown=True).order_by('pk'))
        ).order_by('pk')

        
        # Get the content based on the slug
        try:
            topic = Topic.objects.get(slug=slug)
        except Topic.DoesNotExist:
            raise Http404
            
        content_data = Content.objects.filter(topic=topic)
        
        # Pass the topic list and content to the template context
        context = {
            'topic_list': topic_list,
            'content_data': content_data,
            'topic' : topic
        }
        # Render the template with the provided context
        return render(request, self.template_name, context) 