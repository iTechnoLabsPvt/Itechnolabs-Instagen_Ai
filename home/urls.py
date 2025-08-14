from django.urls import path
from home import views,auth,api
from django.conf import settings
from django.conf.urls.static import static

app_name = "home"

# Auth Urls
urlpatterns = [
     path('', views.Home.as_view(), name='home'),
    path('register/', auth.Register.as_view(), name='register'),
    path('login/', auth.LoginView.as_view(), name='login'),
    path('verify-email/<uuid>/', auth.VerifyEmail.as_view(), name='verify_email'),
    path('forget-password/', auth.ForgetPassword.as_view(), name='forget_password'),
    path('reset-password/<uuid>/', auth.ResetPassword.as_view(), name='reset_password'),
    path('logout/', auth.Logout.as_view(), name='logout'),
    path('termandcondition/',  views.Terms_Conditions.as_view(), name='termandcondition'),
    path('privacypolicy/',  views.Privacy_Policy.as_view(), name='privacypolicy'),
    path('pricing/',  views.Pricing.as_view(), name='pricing'),
    path('learnpage/',  views.LearnPage.as_view(), name='learnpage'),
    path('aboutpage/',  views.AboutPage.as_view(), name='aboutpage'),
]
urlpatterns += [
    path('api/subscribe/', api.Subscribe.as_view(), name='subscribe'),
]

# google Auth Urls
urlpatterns += [
    path('login/google/', auth.GoogleLoginView.as_view(), name='google_login'),
    path('auth/complete/google/', auth.GoogleCallbackView.as_view(), name='google_auth_complete'),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
