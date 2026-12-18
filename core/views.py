import json
import logging
import re
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django_daraja.mpesa.core import MpesaClient  # Import Daraja Client

from .forms import HouseApplicationForm, FeedbackForm, PaymentForm
from .models import Payment, House, Agent, TenantProfile
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.csrf import ensure_csrf_cookie
from .forms import TenantRegistrationForm
from django.contrib.auth.views import LoginView
from django.shortcuts import get_object_or_404
from .forms import TenantProfileUpdateForm
from .forms import MaintenanceRequestForm
from .models import MaintenanceRequest
from django.http import HttpResponseForbidden
from django.db.models import Sum, Q
from .forms import TenantHouseAssignmentForm
from .forms import ManagementTenantUpdateForm



def format_mpesa_phone(phone):
    phone = re.sub(r'[\s\-]', '', phone)

    if phone.startswith('+254'):
        phone = phone[1:]

    elif phone.startswith('0') and len(phone) == 10:
        phone = '254' + phone[1:]

    if not re.fullmatch(r'254[17]\d{8}', phone):
        raise ValueError("Enter a valid Kenyan Safaricom phone number.")

    return phone


def home(request):
    # Fetch all houses from DB
    houses = House.objects.all()
    agents = Agent.objects.all()

    if request.method == 'POST':
        form_type = request.POST.get('form_type')

        # 1. Payment Form (M-Pesa STK Push Integration)
        if form_type == 'payment':

            bill_type = request.POST.get('bill_type', 'Rent')
            house_number = request.POST.get('house_number', '').strip()
            phone_number = request.POST.get('phone_number', '').strip()
            amount_raw = request.POST.get('amount')

            # Validate bill type
            if bill_type not in dict(Payment.BILL_TYPES):
                messages.error(
                    request,
                    "Invalid bill type.",
                    extra_tags='bill_msg'
                )
                return redirect('/#bill')

            # Validate house number
            if not house_number:
                messages.error(
                    request,
                    "Please enter your house number.",
                    extra_tags='bill_msg'
                )
                return redirect('/#bill')

            # Validate phone number
            try:
                formatted_phone = format_mpesa_phone(phone_number)
            except ValueError as e:
                messages.error(
                    request,
                    str(e),
                    extra_tags='bill_msg'
                )
                return redirect('/#bill')

            # Validate amount without silently rounding it
            try:
                amount_decimal = Decimal(amount_raw)

                if (
                        not amount_decimal.is_finite()
                        or amount_decimal <= 0
                        or amount_decimal != amount_decimal.to_integral_value()
                ):
                    raise ValueError

                amount = int(amount_decimal)

            except (InvalidOperation, ValueError, TypeError):
                messages.error(
                    request,
                    "Enter a valid positive whole-number amount.",
                    extra_tags='bill_msg'
                )
                return redirect('/#bill')

            # Create the pending payment first
            payment = Payment.objects.create(
                user=request.user if request.user.is_authenticated else None,
                bill_type=bill_type,
                house_number=house_number,
                phone_number=formatted_phone,
                amount=amount,
                account_reference=f"TEMP-{house_number}",
                status='Pending'
            )

            # Generate a short reference for Daraja
            account_ref = f"CDW{payment.pk}"

            payment.account_reference = account_ref
            payment.save(update_fields=['account_reference'])

            try:
                callback_url = getattr(settings, 'MPESA_CALLBACK_URL', '')

                if not callback_url:
                    raise ValueError("M-Pesa callback URL is not configured.")

                cl = MpesaClient()

                response = cl.stk_push(
                    formatted_phone,
                    amount,
                    account_ref,
                    "CityDwells Bill",
                    callback_url
                )

                response_code = getattr(response, 'response_code', None)
                checkout_id = getattr(response, 'checkout_request_id', None)
                merchant_id = getattr(response, 'merchant_request_id', None)
                response_description = getattr(
                    response, 'response_description',
                    'Unable to initiate payment.'
                )

                if str(response_code) == '0' and checkout_id:

                    payment.checkout_request_id = checkout_id
                    payment.merchant_request_id = merchant_id
                    payment.result_description = response_description

                    payment.save(update_fields=[
                        'checkout_request_id',
                        'merchant_request_id',
                        'result_description'
                    ])

                    messages.info(
                        request,
                        f"M-Pesa payment request sent to {phone_number}. "
                        "Please enter your PIN to complete the payment.",
                        extra_tags='bill_msg'
                    )

                else:

                    payment.status = 'Failed'
                    payment.result_description = response_description

                    payment.save(update_fields=[
                        'status',
                        'result_description'
                    ])

                    messages.error(
                        request,
                        f"Payment initiation failed: {response_description}",
                        extra_tags='bill_msg'
                    )

            except Exception as e:

                payment.status = 'Failed'
                payment.result_description = str(e)

                payment.save(update_fields=[
                    'status',
                    'result_description'
                ])

                logging.exception("M-Pesa STK Push initiation failed")

                messages.error(
                    request,
                    "Unable to initiate payment. Please try again later.",
                    extra_tags='bill_msg'
                )

            return redirect('/#bill')

        # 2. House Application
        elif form_type == 'house_application':
            form = HouseApplicationForm(request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, "Your house application request has been submitted successfully!", extra_tags='apply-house_msg')
            else:
                messages.error(request, "Please correct the error in the house application form", extra_tags='apply-house_msg')
            return redirect('/#apply-house')

        # 3. Feedback Form
        elif form_type == 'contact_feedback':
            form = FeedbackForm(request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, "Your feedback has been submitted successfully!", extra_tags='contact-us_msg')
            return redirect('/#contact-us')

    return render(request, 'home.html', {'houses': houses, 'agents': agents})


@csrf_exempt
@require_POST
def mpesa_callback(request):

    try:
        data = json.loads(request.body.decode('utf-8'))

        stk_callback = data.get('Body', {}).get('stkCallback', {})

        checkout_request_id = stk_callback.get('CheckoutRequestID')
        result_code = stk_callback.get('ResultCode')
        result_description = stk_callback.get('ResultDesc', '')

        if not checkout_request_id:
            return JsonResponse({
                "ResultCode": 0,
                "ResultDesc": "Accepted"
            })

        with transaction.atomic():

            payment = Payment.objects.select_for_update().filter(
                checkout_request_id=checkout_request_id
            ).first()

            if payment is None:
                logging.warning(
                    "No payment found for checkout ID: %s",
                    checkout_request_id
                )

                return JsonResponse({
                    "ResultCode": 0,
                    "ResultDesc": "Accepted"
                })

            # Prevent duplicate callbacks from changing a completed payment
            if payment.status == 'Completed':
                return JsonResponse({
                    "ResultCode": 0,
                    "ResultDesc": "Accepted"
                })

            payment.result_code = str(result_code)
            payment.result_description = result_description

            if str(result_code) == '0':

                metadata = stk_callback.get(
                    'CallbackMetadata', {}
                ).get('Item', [])

                mpesa_receipt = None

                for item in metadata:

                    if item.get('Name') == 'MpesaReceiptNumber':
                        mpesa_receipt = item.get('Value')
                        break

                # A successful result must contain an M-Pesa receipt number
                if mpesa_receipt:

                    payment.transaction_id = str(mpesa_receipt)
                    payment.status = 'Completed'

                else:
                    logging.error(
                        "Successful callback missing M-Pesa receipt: %s",
                        checkout_request_id
                    )

            else:
                payment.status = 'Failed'

            payment.save()

        return JsonResponse({
            "ResultCode": 0,
            "ResultDesc": "Accepted"
        })

    except Exception:

        logging.exception("M-Pesa callback processing error")

        return JsonResponse({
            "ResultCode": 0,
            "ResultDesc": "Accepted"
        })


@login_required
def payment_status(request, payment_id):

    payment = get_object_or_404(
        Payment,
        pk=payment_id,
        user=request.user
    )

    return JsonResponse({
        'status': payment.status,
        'transaction_id': payment.transaction_id or '',
        'result_description': payment.result_description or ''
    })


@ensure_csrf_cookie
def tenant_register(request):

    if request.user.is_authenticated:
        return redirect('tenant_dashboard')

    if request.method == 'POST':
        form = TenantRegistrationForm(request.POST)

        if form.is_valid():

            user = form.save()

            TenantProfile.objects.create(
                user=user,
                phone_number=form.cleaned_data['phone_number']
            )

            login(request, user)

            messages.success(
                request,
                'Your CityDwells account has been created successfully.'
            )

            return redirect('tenant_dashboard')

    else:
        form = TenantRegistrationForm()

    return render(
        request,
        'register.html',
        {'form': form}
    )

@login_required
def tenant_dashboard(request):
    profile = TenantProfile.objects.filter(
        user=request.user
    ).select_related('house').first()

    if profile is None:
        return render(request, 'customer_dashboard.html', {
            'profile': None,
            'payments': Payment.objects.none(),
            'requests': MaintenanceRequest.objects.none(),
            'error': 'Your tenant profile has not been created yet.'
        })

    payments = Payment.objects.filter(
        user=request.user
    ).order_by('-created_at')

    requests = MaintenanceRequest.objects.filter(
        tenant=profile
    ).order_by('-created_at')

    context = {
        'profile': profile,
        'payments': payments,
        'requests': requests,
    }

    return render(request, 'customer_dashboard.html', context)

@login_required
def tenant_management(request):
    if not request.user.is_staff:
        return HttpResponseForbidden(
            "You are not authorized to access this page."
        )

    search_query = request.GET.get('q', '').strip()

    tenants = TenantProfile.objects.select_related(
        'user',
        'house'
    ).all().order_by('user__first_name', 'user__last_name')

    if search_query:
        tenants = tenants.filter(
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(user__username__icontains=search_query) |
            Q(user__email__icontains=search_query) |
            Q(phone_number__icontains=search_query) |
            Q(house__house_number__icontains=search_query)
        ).distinct()

    context = {
        'tenants': tenants,
        'search_query': search_query,
        'total_tenants': TenantProfile.objects.count(),
    }

    return render(request, 'tenant_management.html', context)

@login_required
def tenant_detail(request, tenant_id):
    if not request.user.is_staff:
        return HttpResponseForbidden(
            "You are not authorized to access this page."
        )

    tenant = get_object_or_404(
        TenantProfile.objects.select_related('user', 'house'),
        pk=tenant_id
    )

    if request.method == 'POST':
        form = TenantHouseAssignmentForm(
            request.POST,
            tenant=tenant
        )

        if form.is_valid():
            selected_house = form.cleaned_data['house']

            with transaction.atomic():
                locked_tenant = TenantProfile.objects.select_for_update().get(
                    pk=tenant.pk
                )

                if selected_house:
                    locked_house = House.objects.select_for_update().get(
                        pk=selected_house.pk
                    )

                    already_assigned = TenantProfile.objects.filter(
                        house=locked_house
                    ).exclude(
                        pk=locked_tenant.pk
                    ).exists()

                    if already_assigned:
                        form.add_error(
                            'house',
                            'This apartment has already been assigned to another tenant.'
                        )
                    else:
                        locked_tenant.house = locked_house
                        locked_tenant.save(update_fields=['house'])
                else:
                    locked_tenant.house = None
                    locked_tenant.save(update_fields=['house'])

            if not form.errors:
                messages.success(
                    request,
                    'Tenant apartment allocation updated successfully.'
                )
                return redirect(
                    'tenant_detail',
                    tenant_id=tenant.pk
                )

    else:
        form = TenantHouseAssignmentForm(tenant=tenant)

    tenant.refresh_from_db()

    payments = Payment.objects.filter(
        user=tenant.user
    ).order_by('-created_at')

    requests = MaintenanceRequest.objects.filter(
        tenant=tenant
    ).order_by('-created_at')

    context = {
        'tenant': tenant,
        'payments': payments,
        'requests': requests,
        'assignment_form': form,
    }

    return render(request, 'tenant_detail.html', context)

@login_required
def management_edit_tenant(request, tenant_id):
    if not request.user.is_staff:
        return HttpResponseForbidden(
            "You are not authorized to access this page."
        )

    tenant = get_object_or_404(
        TenantProfile.objects.select_related('user'),
        pk=tenant_id
    )

    if request.method == 'POST':
        form = ManagementTenantUpdateForm(
            request.POST,
            tenant=tenant
        )

        if form.is_valid():
            with transaction.atomic():
                tenant.user.first_name = form.cleaned_data['first_name']
                tenant.user.last_name = form.cleaned_data['last_name']
                tenant.user.email = form.cleaned_data['email']

                tenant.user.save(update_fields=[
                    'first_name',
                    'last_name',
                    'email'
                ])

                tenant.phone_number = form.cleaned_data['phone_number']
                tenant.save(update_fields=['phone_number'])

            messages.success(
                request,
                'Tenant information updated successfully.'
            )

            return redirect(
                'tenant_detail',
                tenant_id=tenant.pk
            )

    else:
        form = ManagementTenantUpdateForm(tenant=tenant)

    return render(request, 'management_edit_tenant.html', {
        'tenant': tenant,
        'form': form,
    })

@login_required
def tenant_edit_profile(request):

    profile = get_object_or_404(
        TenantProfile,
        user=request.user
    )

    if request.method == 'POST':
        form = TenantProfileUpdateForm(
            request.POST,
            user=request.user,
            profile=profile
        )

        if form.is_valid():
            request.user.first_name = form.cleaned_data['first_name']
            request.user.last_name = form.cleaned_data['last_name']
            request.user.email = form.cleaned_data['email']

            request.user.save()

            profile.phone_number = form.cleaned_data['phone_number']
            profile.save()

            messages.success(
                request,
                'Your profile has been updated successfully.'
            )

            return redirect('tenant_edit_profile')

    else:
        form = TenantProfileUpdateForm(
            user=request.user,
            profile=profile
        )

    return render(
        request,
        'tenant_edit_profile.html',
        {'form': form, 'profile': profile}
    )



@login_required
def tenant_submit_request(request):

    profile = TenantProfile.objects.filter(
        user=request.user
    ).first()

    if profile is None:
        messages.error(
            request,
            'Your tenant profile has not been created. '
            'Please contact CityDwells management.'
        )
        return redirect('tenant_dashboard')

    if request.method == 'POST':
        form = MaintenanceRequestForm(request.POST)

        if form.is_valid():
            maintenance_request = form.save(commit=False)
            maintenance_request.tenant = profile
            maintenance_request.save()

            messages.success(
                request,
                'Your request has been submitted successfully.'
            )

            return redirect('tenant_submit_request')

    else:
        form = MaintenanceRequestForm()

    return render(
        request,
        'tenant_submit_request.html',
        {
            'form': form,
            'profile': profile
        }
    )


@login_required
def management_dashboard(request):

    # Only staff members can access management information.
    if not request.user.is_staff:
        return HttpResponseForbidden(
            "You are not authorized to access this page."
        )

    # Property statistics
    total_houses = House.objects.count()

    occupied_houses = House.objects.filter(
        tenants__isnull=False
    ).distinct().count()

    available_houses = House.objects.exclude(
        tenants__isnull=False
    ).count()

    # Tenant statistics
    total_tenants = TenantProfile.objects.count()

    unassigned_tenants = TenantProfile.objects.filter(
        house__isnull=True
    ).count()

    # Payment statistics
    completed_payments = Payment.objects.filter(
        status='Completed'
    )

    total_payments_received = completed_payments.aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')

    pending_payments = Payment.objects.filter(
        status='Pending'
    ).count()

    # Maintenance statistics
    pending_requests = MaintenanceRequest.objects.filter(
        status='Pending'
    ).count()

    in_progress_requests = MaintenanceRequest.objects.filter(
        status='In Progress'
    ).count()

    resolved_requests = MaintenanceRequest.objects.filter(
        status='Resolved'
    ).count()

    # Recent activity
    recent_payments = Payment.objects.order_by(
        '-created_at'
    )[:5]

    recent_requests = MaintenanceRequest.objects.select_related(
        'tenant__user'
    ).order_by('-created_at')[:5]

    context = {
        'total_houses': total_houses,
        'occupied_houses': occupied_houses,
        'available_houses': available_houses,
        'total_tenants': total_tenants,
        'unassigned_tenants': unassigned_tenants,
        'total_payments_received': total_payments_received,
        'pending_payments': pending_payments,
        'pending_requests': pending_requests,
        'in_progress_requests': in_progress_requests,
        'resolved_requests': resolved_requests,
        'recent_payments': recent_payments,
        'recent_requests': recent_requests,
    }

    return render(
        request,
        'management_dashboard.html',
        context
    )
