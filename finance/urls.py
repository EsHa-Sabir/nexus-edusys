from django.urls import path
from . import views

app_name = 'finance'

urlpatterns = [
    # Student Fees URLs
    path('fees/', views.fee_list_view, name='fee_list'),
    path('fees/create/', views.create_update_fee_view, name='create_fee'),
    path('fees/update/<int:fee_id>/', views.create_update_fee_view, name='update_fee'),
    path('fees/delete/<int:fee_id>/', views.delete_fee_action, name='delete_fee'),
    path('fees/pay/<int:fee_id>/', views.pay_fee_action, name='pay_fee'),

    # Teacher Salary URLs
    path('salaries/', views.salary_list_view, name='salary_list'),
    path('salaries/create/', views.create_update_salary_view, name='create_salary'),
    path('salaries/update/<int:salary_id>/', views.create_update_salary_view, name='update_salary'),
    path('salaries/delete/<int:salary_id>/', views.delete_salary_action, name='delete_salary'),
    path('salaries/pay/<int:salary_id>/', views.pay_salary_action, name='pay_salary'),
]