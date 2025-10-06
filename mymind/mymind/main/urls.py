from django.urls import path
from django.contrib.auth import views as auth_views
from django.contrib.auth.views import LogoutView
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('idea/add/', views.add_idea, name='add_idea'),
    path('idea/<int:idea_id>/', views.detail, name='detail'),
    path('idea/<int:idea_id>/delete/', views.delete_idea, name='delete_idea'),
    path('comment/<int:comment_id>/delete/', views.delete_comment, name='delete_comment'),
    path('signup/', views.signup, name='signup'),
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', LogoutView.as_view(next_page='index'), name='logout'),
    path('like/<int:idea_id>/<str:value>/', views.like_idea, name='like_idea'),

    # -> важно: конкретный путь должен быть выше общего
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('profile/<str:username>/', views.profile_view, name='profile'),
]
