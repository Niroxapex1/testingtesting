from django.urls import path
from apps.account import views

app_name = 'accounts'

urlpatterns = [
    path('signup/', views.SignUpView.as_view(), name='signup'),
    path('signin/', views.SignInView.as_view(), name='login'),  # Using 'login' to match template
    path('logout/', views.LogoutView.as_view(), name='logout'),
]
