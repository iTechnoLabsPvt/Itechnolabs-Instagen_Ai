from django.db import models
from dashboard.models import ChatBotModel
class ChatBotResponseFeedback(models.Model):
    chatbot = models.ForeignKey(ChatBotModel, on_delete=models.CASCADE)
    input_question = models.TextField(blank=True)
    output_response = models.TextField(blank=True)
    is_positive_feedback = models.BooleanField(default=False)  # Adjust default based on your use case
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Feedback on '{self.input_question[:50]}...' ({'Positive' if self.is_positive_feedback else 'Negative'})"

class ChatBotResponseReport(models.Model):
    chatbot = models.ForeignKey(ChatBotModel, on_delete=models.CASCADE)
    input_question = models.TextField(blank=True)
    output_response = models.TextField(blank=True)
    report_reason = models.TextField(blank=True)
    reported_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Report on response: '{self.input_question[:50]}...' ({self.report_reason})"