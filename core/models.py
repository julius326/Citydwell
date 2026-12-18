from django.db import models
from django.conf import settings

class HouseApplication(models.Model):
    APARTMENT_TYPES = [
        ('Bedsitter', 'Bedsitter Apartment'),
        ('1-Bedroom', '1-Bedroom Apartment'),
    ]

    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=10)
    apartment_type = models.CharField(max_length=20, choices=APARTMENT_TYPES)
    preferred_date = models.DateField()
    application_details = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.apartment_type} ({self.preferred_date})"

class Feedback(models.Model):
    HELP_TYPES = [
        ('General Feedback', 'Submit General Feedback/Suggestion'),
        ('Formal Complaint', 'Lodge a Formal Complaint'),
    ]

    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=10)
    help_type = models.CharField(max_length=50, choices=HELP_TYPES)
    feedback_details = models.TextField(blank=False, null=False)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return f"{self.name} - {self.help_type} ({self.feedback_details})"

class Payment(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='payments'
    )
    BILL_TYPES = [
        ('Rent', 'Rent'),
        ('Water', 'Water'),
    ]

    bill_type = models.CharField(max_length=20, choices=BILL_TYPES, default='Rent')
    house_number = models.CharField(max_length=50)
    phone_number = models.CharField(max_length=15)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    account_reference = models.CharField(max_length=100)
    transaction_id = models.CharField(max_length=100, blank=True, null=True)
    status = models.CharField(max_length=20, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)

    checkout_request_id = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True
    )

    merchant_request_id = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    result_code = models.CharField(
        max_length=10,
        null=True,
        blank=True
    )

    result_description = models.TextField(
        blank=True,
        null=True
    )

    def __str__(self):
        return f"{self.house_number} - {self.bill_type} - KSH {self.amount} ({self.status})"

class House(models.Model):

    APARTMENT_TYPES = [
        ('Bedsitter', 'Bedsitter'),
        ('1-Bedroom', '1-Bedroom'),
    ]

    house_number = models.CharField(max_length=50)

    apartment_type = models.CharField(
        max_length=20,
        choices=APARTMENT_TYPES,
        default='Bedsitter'
    )

    description = models.TextField()

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    image = models.ImageField(upload_to='houses/')

    def __str__(self):
        return f"{self.house_number} - {self.apartment_type}"

class TenantProfile(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='tenant_profile'
    )

    house = models.ForeignKey(
        House,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tenants'
    )

    phone_number = models.CharField(
        max_length=15,
        blank=True
    )

    date_registered = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.user.username} - {self.house.house_number if self.house else 'Unassigned'}"

class Agent(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone_number = models.CharField(max_length=15)
    photo = models.ImageField(upload_to='agents/', blank=True, null=True)

    def __str__(self):
        return self.name



class MaintenanceRequest(models.Model):

    REQUEST_TYPES = [
        ('Maintenance', 'Maintenance'),
        ('Complaint', 'Complaint'),
        ('Other', 'Other'),
    ]

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('In Progress', 'In Progress'),
        ('Resolved', 'Resolved'),
    ]

    tenant = models.ForeignKey(
        TenantProfile,
        on_delete=models.PROTECT,
        related_name='requests'
    )

    request_type = models.CharField(
        max_length=20,
        choices=REQUEST_TYPES
    )

    subject = models.CharField(max_length=150)

    description = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.tenant.user.username} - {self.subject}"
