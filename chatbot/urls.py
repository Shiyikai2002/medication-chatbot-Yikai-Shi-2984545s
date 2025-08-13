from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('home/', views.home_view, name='home'),
    path('drug_risk_verification/', views.drug_risk_verification_view, name='drug_risk_verification'),
    path('chatbot/', views.chatbot_view, name='chatbot'),
    path('drug_information/', views.drug_information_view, name='drug_information'),
    path('chatbot/api/', views.chatbot_api_view, name='chatbot_api'), 
]
