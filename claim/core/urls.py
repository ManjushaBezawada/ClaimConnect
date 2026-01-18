# core/urls.py
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Auth URLs
    path('register/', views.user_register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='core/login.html'), name='login'),
    path('logout/', views.logout_view, name='logout'),       
     
    # Core App URLs
    path('dashboard/', views.dashboard, name='dashboard'),
    path('post/', views.post_item, name='post_item'),
    path('lost-items/', views.lost_items, name='lost_items'),
    path('found-items/', views.found_items, name='found_items'),
    path('profile/', views.user_profile, name='user_profile'),
    
    # Item Detail and Action URLs
    path('item/<int:item_id>/', views.item_detail, name='item_detail'),
    path('item/<int:item_id>/resolve/', views.mark_as_resolved, name='mark_as_resolved'),

    # Notifications
    path('notifications/', views.notifications_list, name='notifications'),
    path('notifications/<int:notification_id>/read/', views.mark_notification_read, name='notification_read'),
    path('notifications/read-all/', views.mark_all_notifications_read, name='notifications_read_all'),




]

