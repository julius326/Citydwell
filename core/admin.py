from django.contrib import admin
from .models import (
    HouseApplication,
    Feedback,
    House,
    Agent,
    Payment,
    TenantProfile
)


@admin.register(HouseApplication)
class HouseApplicationAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'apartment_type', 'preferred_date', 'created_at')
    list_filter = ('apartment_type', 'preferred_date')
    search_fields = ('name', 'phone')

@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'help_type', 'created_at')
    list_filter = ('help_type', 'created_at')
    search_fields = ('name', 'phone', 'feedback_details')

@admin.register(House)
class HouseAdmin(admin.ModelAdmin):
    list_display = ('house_number', 'price')
    search_fields = ('house_number', 'description')

@admin.register(Agent)
class AgentAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone_number', 'email')
    search_fields = ('name', 'phone_number', 'email')

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'house_number',
        'bill_type',
        'phone_number',
        'amount',
        'transaction_id',
        'status',
        'created_at'
    )

    list_filter = (
        'bill_type',
        'status',
        'created_at'
    )

    search_fields = (
        'house_number',
        'phone_number',
        'transaction_id',
        'account_reference',
        'checkout_request_id'
    )

    readonly_fields = (
        'checkout_request_id',
        'merchant_request_id',
        'transaction_id',
        'result_code',
        'result_description',
        'created_at'
    )

    ordering = ('-created_at',)

@admin.register(TenantProfile)
class TenantProfileAdmin(admin.ModelAdmin):

    list_display = (
        'user',
        'phone_number',
        'house',
        'date_registered',
    )

    search_fields = (
        'user__username',
        'user__email',
        'phone_number',
    )

    list_filter = ('date_registered',)


