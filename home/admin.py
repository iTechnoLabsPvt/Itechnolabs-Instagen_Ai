from django.contrib import admin
from .models import UserModel,SubscriptionModel,Content,Topic

@admin.register(UserModel)
class UserModelAdmin(admin.ModelAdmin):

    list_display = (
        "username",
        "name",
        "email_verified",
    )

    list_filter = ("email_verified", "username", "name")

    class Meta:
        ordering = ("name", "email_verified")

    pass


# Register your models here.
admin.site.register(SubscriptionModel)
admin.site.register(Content)
admin.site.register(Topic)
