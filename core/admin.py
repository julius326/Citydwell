
from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError
from .models import MaintenanceRequest

from .models import (
    HouseApplication,
    Feedback,
    House,
    Agent,
    Payment,
    TenantProfile
)


# Prevent assigning one apartment to multiple tenants
class TenantProfileAdminForm(forms.ModelForm):

    class Meta:
        model = TenantProfile
        fields = '__all__'

    def clean_house(self):
        house = self.cleaned_data.get('house')

        if house:
            existing_tenant = TenantProfile.objects.filter(
                house=house
            ).exclude(
                pk=self.instance.pk
            ).exists()

            if existing_tenant:
                raise ValidationError(
                    'This apartment is already assigned to another tenant.'
                )

        return house


@admin.register(HouseApplication)
class HouseApplicationAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'phone',
        'apartment_type',
        'preferred_date',
        'created_at'
    )
    list_filter = ('apartment_type', 'preferred_date')
    search_fields = ('name', 'phone')


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'phone',
        'help_type',
        'created_at'
    )
    list_filter = ('help_type', 'created_at')
    search_fields = ('name', 'phone', 'feedback_details')


@admin.register(House)
class HouseAdmin(admin.ModelAdmin):
    list_display = (
        'house_number',
        'apartment_type',
        'price',
        'occupancy_status'
    )

    list_filter = ('apartment_type',)

    search_fields = ('house_number', 'description')

    @admin.display(description='Occupancy')
    def occupancy_status(self, obj):
        if obj.tenants.exists():
            return 'Occupied'
        return 'Available'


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

    form = TenantProfileAdminForm

    list_display = (
        'user',
        'phone_number',
        'house',
        'date_registered'
    )

    search_fields = (
        'user__username',
        'user__email',
        'phone_number',
        'house__house_number'
    )

    list_filter = ('date_registered',)

    list_select_related = ('user', 'house')


@admin.register(MaintenanceRequest)
class MaintenanceRequestAdmin(admin.ModelAdmin):

    list_display = (
        'tenant',
        'request_type',
        'subject',
        'status',
        'created_at',
    )

    list_filter = (
        'request_type',
        'status',
        'created_at',
    )

    search_fields = (
        'tenant__user__username',
        'tenant__user__email',
        'subject',
        'description',
    )

    readonly_fields = (
        'tenant',
        'created_at',
        'updated_at',
    )

    ordering = ('-created_at',)

