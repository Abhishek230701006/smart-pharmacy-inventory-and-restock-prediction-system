from django.urls import path
from . import views
from .views import signup_view
from django.contrib.auth import views as auth_views


urlpatterns = [
    path('', views.medicine_list, name='medicine_list'),
    path('update/<int:pk>/', views.update_medicine, name='update_medicine'),
    path('add/', views.add_medicine, name='add_medicine'),
    path('delete/<int:pk>/', views.delete_medicine, name='delete_medicine'),

    path('predict/<int:pk>/', views.predict_medicine, name='predict_medicine'),  
    path('distributor/', views.distributor_dashboard, name='distributor_dashboard'),
    path('enter-sales/', views.enter_sales, name='enter_sales'),
    path('predict-sales/', views.predict_sales, name='predict_sales'),
    path("restock-recommendations/", views.restock_recommendations, name="restock_recommendations"),
    
   
]
 
''' 
path('signup/', signup_view, name='signup'),
path('login/', views.login_view, name='login'),
path('logout/', views.logout_view, name='logout'),
path('accounts/login/', auth_views.LoginView.as_view(template_name='inventory/login.html'), name='login'),
path('accounts/logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),
'''