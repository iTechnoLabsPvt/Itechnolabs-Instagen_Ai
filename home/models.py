from django.db import models
from django.contrib.auth.models import User, AbstractUser
import uuid
import stripe
# from dashboard.models import ChatBotModel
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from stealth_ai.settings import STRIPE_SECRET_KEY
stripe.api_key = STRIPE_SECRET_KEY
# # Create your models here.
from django.utils.text import slugify


class BaseClass(models.Model):
    created_date_time = models.DateTimeField(auto_now_add=True)
    updated_date_time = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class SubscriptionModel(models.Model):
    title = models.CharField(unique=True, max_length=100)
    price = models.DecimalField(default=0, max_digits=10, decimal_places=2)
    description = models.TextField(blank=True, help_text='Description of subscription')
    features = models.TextField(blank=True, help_text='HTML code of features')
    stripe_product_id = models.CharField(max_length=255, blank=True, null=True)
    stripe_price_id = models.CharField(max_length=255, blank=True, null=True)
    no_of_runs = models.PositiveBigIntegerField(default=100)
    no_of_chatbots = models.PositiveIntegerField(default=1)

    def save(self, *args, **kwargs):
        if self.stripe_price_id and self.stripe_product_id:
            stripe_price_obj = stripe.Price.retrieve(self.stripe_price_id)
                        
            if int(self.price * 100) != int(stripe_price_obj['unit_amount']):
                stripe_price = stripe.Price.create(
                    currency="usd",
                    unit_amount=int(self.price * 100),
                    recurring={"interval": "month"},
                    product = self.stripe_product_id,
                )
                self.stripe_price_id = stripe_price.id
        super().save(*args, **kwargs)
        
    def __str__(self):
        return self.title

@receiver(post_save, sender=SubscriptionModel)
def create_or_update_stripe_product(sender, instance, created, **kwargs):
    if created:
        create_data = {
            'name':instance.title,
            'type':'service'
        }

        if instance.description:
            create_data['description'] = instance.description
        stripe_product = stripe.Product.create(**create_data)

        instance.stripe_product_id = stripe_product.id
        instance.save()
                
        stripe_price = stripe.Price.create(
            currency="usd",
            unit_amount=int(instance.price * 100),
            recurring={"interval": "month"},
            product = instance.stripe_product_id,
        )
        instance.stripe_price_id = stripe_price.id
        instance.save()
        
    else: # on update
        
        if instance.stripe_product_id:
            update_data = {
                'id' : instance.stripe_product_id,
                'name': instance.title,
            }

            if instance.description:
                update_data['description'] = instance.description

            stripe.Product.modify(**update_data)

class UserModel(AbstractUser):
    name = models.CharField(max_length=255, blank=True, help_text="Name of the user")
    email_verified = models.BooleanField(
        default=False, help_text="weather user email is verified or not"
    )
    chatbot_uuid = models.UUIDField(
        default=uuid.uuid4,
        help_text="Unique string for verifing user email",
        blank=True,
        null=True,
        editable=False
    )
    uuid = models.UUIDField(
        default=uuid.uuid4,
        help_text="Unique string for verifing chatbot",
        blank=True,
        null=True,
    )
    job_title= models.CharField(max_length=250,blank=True, null=True)
    company_name= models.CharField(max_length=100,blank=True, null=True)
    have_subscription=models.BooleanField(default=False)
    subscription=models.ForeignKey(SubscriptionModel,on_delete=models.SET_NULL,null=True,blank=True)
    stripe_id = models.CharField(max_length=255, blank=True, null=True)
    stripe_subscription_id = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self) -> str:

        if self.name is not None and isinstance(self.name, str) and len(self.name) > 2:
            return self.name

        else:
            return self.username

    def save(self, *args, **kwargs):
        if self.name:
            if " " in self.name:
                self.first_name, self.last_name = self.name.split(maxsplit=1)
            else:
                self.first_name = self.name
                self.last_name = ""
        super().save(*args, **kwargs)
    
class Topic(models.Model):
    topic = models.CharField(max_length=255, null=True, blank=True)
    slug = models.SlugField(unique=True, blank=True, null=True, help_text="Unique identifier for the Topic")
    is_shown=models.BooleanField(
        default=False, help_text="title shown on the  documentation page "
    )
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.topic)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.topic
class Content(models.Model):
    slug = models.SlugField(unique=True, blank=True, null=True, help_text="Unique identifier for the content, automatically generated from the title if left blank.")
    name = models.CharField(max_length=255, null=True, blank=True, help_text="The name of the content.")
    title = models.CharField(max_length=255, null=True, blank=True, help_text="The title of the content.")
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, blank=True, null=True,help_text="The topic related to this content. Optional.")
    content = models.TextField(help_text="The main body of the content.")
    created_at = models.DateTimeField(auto_now_add=True, help_text="The timestamp when the content was created.")
    is_shown=models.BooleanField(
            default=False, help_text="title shown on the  documentation page "
        )
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title