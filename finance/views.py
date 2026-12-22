import hmac
import json
import logging
import uuid

from django.conf import settings
from django.core.cache import cache
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django_ratelimit.decorators import ratelimit
from core.utils.request import ratelimit_client_ip

from .services import MpesaService
from .models import Donation
from core.utils.validators import validate_kenyan_phone_number

logger = logging.getLogger(__name__)


@ratelimit(key=ratelimit_client_ip, rate='10/m', method='POST', block=True)
def donate(request):
    if request.method == "POST":
        if not settings.TESTING:
            return JsonResponse({"status": "error", "message": "Online donations are unavailable."}, status=503)
        phone_raw = request.POST.get('phone')
        amount_raw = request.POST.get('custom_amount') or request.POST.get('amount')
        try:
            phone = validate_kenyan_phone_number(phone_raw)
        except Exception:
            return JsonResponse({'status': 'error', 'message': 'Please provide a valid Kenyan phone number.'}, status=400)
        
        # Validate amount
        try:
            from decimal import Decimal, InvalidOperation
            amount = Decimal(amount_raw)
            if amount <= 0:
                raise ValueError("Amount must be positive")
        except (InvalidOperation, ValueError, TypeError):
            return JsonResponse({'status': 'error', 'message': 'Please provide a valid donation amount.'}, status=400)
        if amount > Decimal('250000'):
            return JsonResponse({'status': 'error', 'message': 'Donation amount is above the allowed limit.'}, status=400)
        
        # Trigger STK Push (Mock)
        reference = f"UKWELI-{uuid.uuid4().hex[:16].upper()}"
        success = MpesaService.trigger_stk_push(phone, amount, reference)
        
        if success:
            from django.db import transaction
            try:
                with transaction.atomic():
                    Donation.objects.create(
                        phone_number=phone,
                        amount=amount,
                        transaction_reference=reference,
                        status='PENDING' # In real life, we'd update this on callback
                    )
            except Exception:
                 logger.exception("Donation creation failed for reference %s", reference)
                 return JsonResponse({'status': 'error', 'message': 'Transaction failed internally.'}, status=500)
            
            return JsonResponse({'status': 'success', 'message': 'STK Push Sent! Check your phone.'})
        else:
            return JsonResponse({'status': 'error', 'message': 'Failed to initiate payment.'}, status=400)
            
    return render(request, 'finance/donate.html', {'online_payments_available': settings.TESTING})


@csrf_exempt
@require_POST
def mpesa_callback(request):
    if not settings.TESTING:
        return JsonResponse({'status': 'error', 'message': 'Online donations are unavailable.'}, status=503)
    configured_token = getattr(settings, 'MPESA_CALLBACK_TOKEN', '')
    if not configured_token:
        return JsonResponse({'status': 'error', 'message': 'Callback token not configured.'}, status=503)

    provided_token = request.headers.get('X-Ukweli-Callback-Token') or ''
    if not hmac.compare_digest(provided_token, configured_token):
        return JsonResponse({'status': 'error', 'message': 'Unauthorized callback.'}, status=403)

    try:
        payload = json.loads(request.body.decode('utf-8'))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON.'}, status=400)

    if not isinstance(payload, dict):
        return JsonResponse({'status': 'error', 'message': 'Expected a JSON object.'}, status=400)
    reference = payload.get('transaction_reference') or payload.get('reference')
    status = payload.get('status')
    if not isinstance(reference, str) or not isinstance(status, str):
        return JsonResponse({'status': 'error', 'message': 'Invalid callback fields.'}, status=400)
    status = status.upper()
    if status not in {'COMPLETED', 'FAILED'}:
        return JsonResponse({'status': 'error', 'message': 'Invalid donation status.'}, status=400)

    donation = Donation.objects.filter(transaction_reference=reference).first()
    if not donation:
        return JsonResponse({'status': 'error', 'message': 'Donation not found.'}, status=404)

    if donation.status != 'PENDING':
        return JsonResponse({'status': 'success', 'message': 'Already processed.'})

    updated = Donation.objects.filter(pk=donation.pk, status='PENDING').update(status=status)
    if updated and status == 'COMPLETED':
        cache.delete('dashboard:stats:v1')

    return JsonResponse({'status': 'success'})
