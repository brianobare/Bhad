# URLS for the bhad app - NFT Minting Platform
from django.urls import path
from . import views
from . import auth_views

urlpatterns = [
    # Authentication
    path('login/', auth_views.login_view, name='login'),
    path('signup/', auth_views.signup_view, name='signup'),
    path('logout/', auth_views.logout_view, name='logout'),
    
    # Public pages
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    
    # NFT Minting
    path('mint/', views.mint_view, name='mint'),
    
    # User profile and social
    path('profile/', views.profile_view, name='profile'),
    path('profile/<str:username>/', views.profile_view, name='profile_detail'),
    
    # Messaging
    path('messages/', views.messages_view, name='messages'),
    
    # Notifications
    path('notifications/', views.notifications_view, name='notifications'),
]