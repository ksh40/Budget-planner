from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from notifications.services import notify_staff
from recipes.forms import check_photos

from .massposting import SECTIONS


def own_post(request, section, pk):
    if section not in SECTIONS:
        raise Http404
    label, model, columns = SECTIONS[section]
    # only the owner's own post can be found
    return get_object_or_404(model.objects, pk=pk, batch__user=request.user), label, model, columns


@login_required(login_url="wangapi_login")
def edit_post(request, section, pk):
    item, label, model, columns = own_post(request, section, pk)
    Form = forms.modelform_factory(model, fields=[*columns, "image"])
    files, photo_error = None, ""
    if request.method == "POST" and request.FILES.get("image"):
        try:
            files = {"image": check_photos([request.FILES["image"]])[0]}
        except ValidationError as error:
            photo_error = error.messages[0]

    form = Form(request.POST or None, files, instance=item)
    if "event_date" in form.fields:
        form.fields["event_date"].widget = forms.DateInput(
            attrs={"type": "date"}, format="%Y-%m-%d")

    if request.method == "POST" and form.is_valid() and not photo_error:
        form.save()
        notify_staff(f"{request.user.username} edited “{item.name}” in {label}.",
                     reverse(f"admin:{model._meta.app_label}_{model._meta.model_name}_change",
                             args=[item.pk]))
        messages.success(request, "Post updated.")
        return redirect("business", username=request.user.username)

    return render(request, "plan/edit_post.html",
                  {"form": form, "label": label, "photo_error": photo_error})


@require_POST
@login_required(login_url="wangapi_login")
def delete_post(request, section, pk):
    item = own_post(request, section, pk)[0]
    item.delete()
    messages.success(request, "Post deleted.")
    return redirect("business", username=request.user.username)
