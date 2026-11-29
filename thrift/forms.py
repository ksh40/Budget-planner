from django import forms

from .models import ThriftItem, ThriftReport


class ThriftForm(forms.ModelForm):
    class Meta:
        model = ThriftItem
        fields = ["name", "category", "gender", "size", "description", "price", "link"]
        labels = {
            "name": "Product name",
            "gender": "Gender (optional)",
            "size": "Size (optional)",
            "description": "Description (optional)",
            "price": "Price (KSH)",
            "link": "Link to the item (optional)",
        }
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g Akalas"}),
            "size": forms.TextInput(attrs={"placeholder": "42, M or L"}),
            "description": forms.Textarea(attrs={"rows": 3}),
            "price": forms.NumberInput(attrs={"min": 0, "inputmode": "numeric", "placeholder": "1200"}),
            "link": forms.URLInput(attrs={"placeholder": "https://SocialMediaOrWebsite.com/p/..."}),
        }


class ThriftReportForm(forms.ModelForm):
    class Meta:
        model = ThriftReport
        fields = ["reason", "details"]
        labels = {"reason": "Why are you reporting this?", "details": "Anything else we should know? (optional)"}
        widgets = {"details": forms.Textarea(attrs={"rows": 3, "maxlength": 255})}
