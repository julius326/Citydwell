from django import forms
from .models import (
    HouseApplication,
    Feedback,
    Payment,
    MaintenanceRequest,
    House,
    TenantProfile
)
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.db.models import Q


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


User = get_user_model()


class TenantRegistrationForm(UserCreationForm):

    phone_number = forms.CharField(
        max_length=15,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '0712345678'
        })
    )

    first_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'First name'
        })
    )

    last_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Last name'
        })
    )

    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email address'
        })
    )

    class Meta:
        model = User
        fields = [
            'username',
            'first_name',
            'last_name',
            'email',
            'password1',
            'password2'
        ]

        widgets = {
            'username': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Choose a username'
            })
        }

    def clean_email(self):
        email = self.cleaned_data['email'].lower()

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                'An account with this email already exists.'
            )

        return email


class TenantProfileUpdateForm(forms.Form):

    first_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'First name'
        })
    )

    last_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Last name'
        })
    )

    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email address'
        })
    )

    phone_number = forms.CharField(
        max_length=15,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '0712345678'
        })
    )

    def __init__(self, *args, user=None, profile=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.user = user
        self.profile = profile

        if user and profile:
            self.fields['first_name'].initial = user.first_name
            self.fields['last_name'].initial = user.last_name
            self.fields['email'].initial = user.email
            self.fields['phone_number'].initial = profile.phone_number

    def clean_email(self):
        email = self.cleaned_data['email'].lower()

        existing_email = User.objects.filter(
            email__iexact=email
        ).exclude(
            pk=self.user.pk
        ).exists()

        if existing_email:
            raise forms.ValidationError(
                'This email address is already registered.'
            )

        return email

class ManagementTenantUpdateForm(forms.Form):

    first_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control'
        })
    )

    last_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control'
        })
    )

    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control'
        })
    )

    phone_number = forms.CharField(
        max_length=15,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control'
        })
    )

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.tenant = tenant

        if tenant and not self.is_bound:
            self.initial.update({
                'first_name': tenant.user.first_name,
                'last_name': tenant.user.last_name,
                'email': tenant.user.email,
                'phone_number': tenant.phone_number,
            })

    def clean_email(self):
        email = self.cleaned_data['email'].lower()

        existing_email = User.objects.filter(
            email__iexact=email
        ).exclude(
            pk=self.tenant.user.pk
        ).exists()

        if existing_email:
            raise forms.ValidationError(
                'This email address is already registered.'
            )

        return email

class MaintenanceRequestForm(forms.ModelForm):

    class Meta:
        model = MaintenanceRequest

        fields = [
            'request_type',
            'subject',
            'description'
        ]

        widgets = {
            'request_type': forms.Select(attrs={
                'class': 'form-select'
            }),

            'subject': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. Leaking kitchen pipe'
            }),

            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': 'Describe your complaint or maintenance issue...'
            }),
        }

class TenantHouseAssignmentForm(forms.Form):

    house = forms.ModelChoiceField(
        queryset=House.objects.none(),
        required=False,
        empty_label="Unassigned",
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        label="Select Apartment"
    )

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.tenant = tenant

        if tenant:
            available_houses = House.objects.filter(
                Q(tenants__isnull=True) |
                Q(pk=tenant.house_id)
            ).distinct().order_by('house_number')

            self.fields['house'].queryset = available_houses

            if not self.is_bound:
                self.fields['house'].initial = tenant.house_id

    def clean_house(self):
        house = self.cleaned_data.get('house')

        if house:
            already_assigned = TenantProfile.objects.filter(
                house=house
            ).exclude(
                pk=self.tenant.pk
            ).exists()

            if already_assigned:
                raise forms.ValidationError(
                    "This apartment is already assigned to another tenant."
                )

        return house
