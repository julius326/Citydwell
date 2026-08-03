from django.contrib import admin
from .models import HouseApplication, Feedback, House, Agent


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