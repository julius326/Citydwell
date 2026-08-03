from django import forms
from .models import HouseApplication, Feedback, Payment


class HouseApplicationForm(forms.ModelForm):
    class Meta:
        model = HouseApplication
        fields = ['name', 'phone', 'apartment_type', 'preferred_date', 'application_details']

class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ['name', 'phone', 'help_type', 'feedback_details']

class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ['phone_number', 'amount', 'account_reference']