from django.core.management.base import BaseCommand
from dashboard.models import ChatBotModel

class Command(BaseCommand):
    """
    Command to reset no of runs of each chatbot.
    """
    help = 'Update loan amount every month'

    def handle(self, *args, **options):
        """
        Reset the number of runs of every chatbot to zero.
        """

        ChatBotModel.objects.all().update(no_of_runs=0)