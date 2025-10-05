from django.urls import path
from apps.account import views

app_name = 'accounts'

urlpatterns = [
    path('signup/', views.SignUpView.as_view(), name='signup'),
    path('login/', views.SignInView.as_view(), name='login'),  # Using 'login' to match Django default
    path('logout/', views.LogoutView.as_view(), name='logout'),
]
