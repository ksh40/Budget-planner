import re

from django import forms

from .codes import code_used
from .models import PaymentRequest, IntegrationBooking, FeedSubmission


class PaymentForm(forms.ModelForm):
    class Meta:
        model = PaymentRequest
        fields = ["phone", "code"]

    def clean_phone(self):
        phone = self.cleaned_data["phone"].replace(" ", "")
        if not re.fullmatch(r"(\+?254|0)[17]\d{8}", phone):
            raise forms.ValidationError("Enter a valid phone number, e.g. 0712345678.")
        return phone

    def clean_code(self):
        code = self.cleaned_data["code"].strip().upper()
        if not re.fullmatch(r"[A-Z0-9]{10}", code):
            raise forms.ValidationError("The M-Pesa code is 10 letters and numbers.")
        if code_used(code):
            raise forms.ValidationError("That M-Pesa code has already been used.")
        return code


class FeedForm(PaymentForm):
    class Meta:
        model = FeedSubmission
        fields = ["section", "link", "phone", "code"]

    def __init__(self, *args, free=False, **kwargs):
        super().__init__(*args, **kwargs)
        if free:
            del self.fields["phone"], self.fields["code"]
        else:
            self.fields["phone"].required = True
            self.fields["code"].required = True 


class BookingForm(forms.ModelForm):
    class Meta:
        model = IntegrationBooking
        fields = ["business", "website", "contact_via", "contact", "section", "notes"]


class FeaturedForm(PaymentForm):
    class Meta(PaymentForm.Meta):
        fields = ["phone", "code"]
        labels = {
            "phone": "M-Pesa number you paid from",
            "code": "M-Pesa code",
        }