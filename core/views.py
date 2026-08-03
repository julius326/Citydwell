import json
from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django_daraja.mpesa.core import MpesaClient  # Import Daraja Client
from .forms import HouseApplicationForm, FeedbackForm, PaymentForm
from .models import Payment, House, Agent


def home(request):
    # Fetch all houses from DB
    houses = House.objects.all()
    agents = Agent.objects.all()

    if request.method == 'POST':
        form_type = request.POST.get('form_type')

        # 1. Payment Form (M-Pesa STK Push Integration)
        if form_type == 'payment':
            bill_type = request.POST.get('bill_type', 'Rent')
            house_number = request.POST.get('house_number')
            phone_number = request.POST.get('phone_number', '').strip()
            amount_raw = request.POST.get('amount')

            # Fix 1: Combine house_number and bill_type for account_reference so it is never NULL
            account_ref = f"{house_number} ({bill_type})"

            # Fix 2: Convert amount safely to integer for Daraja
            try:
                amount = int(float(amount_raw))
            except (ValueError, TypeError):
                messages.error(request, "Invalid amount entered.", extra_tags='bill_msg')
                return redirect('/#bill')

            # Fix 3: Format phone number properly (handling 07..., 01..., +254...)
            formatted_phone = phone_number
            if formatted_phone.startswith('0'):
                formatted_phone = '254' + formatted_phone[1:]
            elif formatted_phone.startswith('+'):
                formatted_phone = formatted_phone[1:]

            # Save initial pending transaction record in DB
            payment = Payment.objects.create(
                bill_type=bill_type,
                house_number=house_number,
                phone_number=formatted_phone,
                amount=amount,
                account_reference=account_ref,
                status='Pending'
            )

            # Trigger STK Push safely
            try:
                cl = MpesaClient()
                transaction_description = f"Payment for {bill_type}"
                callback_url = 'https://stopwatch-unsightly-ovary.ngrok-free.dev/api/mpesa-callback/'

                response = cl.stk_push(
                    formatted_phone,
                    amount,
                    account_ref,
                    transaction_description,
                    callback_url
                )

                # Check response safely
                response_code = getattr(response, 'response_code', None) or getattr(response, 'ResponseCode', None)

                if str(response_code) == '0':
                    messages.success(
                        request,
                        f"STK Push prompt sent to {phone_number}. Please check your phone to enter your M-Pesa PIN.",
                         extra_tags = 'bill_msg'
                    )
                else:
                    description = getattr(response, 'response_description', 'Error triggering M-Pesa prompt')
                    messages.error(request, f"Failed to initiate payment: {description}", extra_tags = 'bill_msg')

            except Exception as e:
                messages.error(request, f"Daraja connection error: {str(e)}", extra_tags = 'bill_msg')

            return redirect('/#bill')

        # 2. House Application
        elif form_type == 'house_application':
            form = HouseApplicationForm(request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, "Your house application request has been submitted successfully!", extra_tags = 'apply-house_msg')
            else:
                messages.error(request, "Please correct the error in the house application form", extra_tags = 'apply-house_msg')
            return redirect('/#apply-house')

        # 3. Feedback Form
        elif form_type == 'contact_feedback':
            form = FeedbackForm(request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, "Your feedback has been submitted successfully!", extra_tags = 'contact-us_msg')
            return redirect('/#contact-us')

    return render(request, 'home.html', {'houses': houses, 'agents': agents})


@csrf_exempt  # Required because Safaricom sends POST requests without a CSRF token
def mpesa_callback(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body.decode('utf-8'))
            stk_callback = data.get('Body', {}).get('stkCallback', {})

            result_code = stk_callback.get('ResultCode')
            checkout_request_id = stk_callback.get('CheckoutRequestID')

            # ResultCode 0 means transaction was successful
            if result_code == 0:
                meta_data = stk_callback.get('CallbackMetadata', {}).get('Item', [])

                mpesa_receipt = None
                for item in meta_data:
                    if item.get('Name') == 'MpesaReceiptNumber':
                        mpesa_receipt = item.get('Value')
                        break

                # Extract phone/account reference if needed, or update latest pending payment
                # Find the pending payment record and update it
                payment = Payment.objects.filter(status='Pending').last()
                if payment:
                    payment.transaction_id = mpesa_receipt
                    payment.status = 'Completed'
                    payment.save()

            else:
                # User cancelled or entered wrong PIN
                payment = Payment.objects.filter(status='Pending').last()
                if payment:
                    payment.status = 'Failed'
                    payment.save()

        except Exception as e:
            print("Callback processing error:", e)

    return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted"})
