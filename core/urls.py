
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    # M-Pesa
    path('api/mpesa-callback/', views.mpesa_callback, name='mpesa_callback'),
    path(
        'api/payment-status/<int:payment_id>/',
        views.payment_status,
        name='payment_status'
    ),

    # Tenant authentication
    path('tenant/register/', views.tenant_register, name='tenant_register'),
    path(
        'tenant/login/',
        auth_views.LoginView.as_view(
            template_name='login.html',
            redirect_authenticated_user=True,
            next_page='tenant_dashboard'
        ),
        name='tenant_login'
    ),
    path(
        'tenant/logout/',
        auth_views.LogoutView.as_view(next_page='home'),
        name='tenant_logout'
    ),

    # Tenant dashboard
    path('tenant/dashboard/', views.tenant_dashboard, name='tenant_dashboard'),
    path(
        'tenant/edit-profile/',
        views.tenant_edit_profile,
        name='tenant_edit_profile'
    ),

    path(
        'tenant/submit-request/',
        views.tenant_submit_request,
        name='tenant_submit_request'
    ),

    path(
        'management/dashboard/',
        views.management_dashboard,
        name='management_dashboard'
    ),

    path(
        'management/tenants/',
        views.tenant_management,
        name='tenant_management'
    ),

    path(
        'management/tenants/<int:tenant_id>/',
        views.tenant_detail,
        name='tenant_detail'
    ),
    path(
        'management/tenants/<int:tenant_id>/edit/',
        views.management_edit_tenant,
        name='management_edit_tenant'
    ),
]


