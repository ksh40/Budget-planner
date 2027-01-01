from thrift.models import BulkBatch
from .models import FeedSubmission, ModeBatch, PaymentRequest
from .billing_models import Bill

def code_used(code):
    models = (PaymentRequest, ModeBatch, BulkBatch, FeedSubmission, Bill)
    return any(m.objects.filter(code__iexact=code).exists() for m in models)