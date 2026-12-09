from django.core.mail import send_mail
from django.conf import settings


def send_verification_approved_email(user):
    send_mail(
        subject='Your Evently Organiser Account Has Been Verified',
        message=f'Hi {user.username},\n\nYour organiser account has been approved. You can now create and publish events on Evently.\n\nThe Evently Team',
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


def send_verification_rejected_email(user):
    send_mail(
        subject='Evently Organiser Verification Update',
        message=f'Hi {user.username},\n\nUnfortunately your verification document was not approved. Please log in and resubmit with a valid official document.\n\nThe Evently Team',
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


def send_event_approved_email(event):
    send_mail(
        subject=f'Your Event "{event.title}" Has Been Approved',
        message=f'Hi {event.organiser.username},\n\nYour event "{event.title}" has been approved and is now live on Evently.\n\nThe Evently Team',
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[event.organiser.email],
        fail_silently=False,
    )


def send_event_rejected_email(event):
    send_mail(
        subject=f'Your Event "{event.title}" Was Not Approved',
        message=f'Hi {event.organiser.username},\n\nYour event "{event.title}" was not approved. Please log in to review the admin notes and resubmit.\n\nThe Evently Team',
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[event.organiser.email],
        fail_silently=False,
    )


def send_flag_notification_email(flag):
    from accounts.models import User
    admins = User.objects.filter(is_staff=True)
    admin_emails = [admin.email for admin in admins]
    if admin_emails:
        send_mail(
            subject=f'New Flag Submitted on Evently',
            message=f'A flag has been submitted on the event "{flag.event.title}" by {flag.user.username}.\n\nReason: {flag.reason}\n\nPlease review it at /flagging/admin/flags/\n\nThe Evently System',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=admin_emails,
            fail_silently=False,
        )

def send_welcome_email(user):
    role = user.get_role_display()
    send_mail(
        subject='Welcome to Evently!',
        message=f'Hi {user.username},\n\nWelcome to Evently! Your account has been successfully created as a {role}.\n\nYou can now log in and explore personalised events in Nairobi.\n\nThe Evently Team',
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


def send_verification_submitted_email(user):
    send_mail(
        subject='Verification Document Received - Evently',
        message=f'Hi {user.username},\n\nWe have received your verification document. Our admin team will review it shortly and notify you of the outcome.\n\nThe Evently Team',
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


def send_verification_submitted_admin_email(user):
    from accounts.models import User as UserModel
    admins = UserModel.objects.filter(is_staff=True)
    admin_emails = [admin.email for admin in admins]
    if admin_emails:
        send_mail(
            subject='New Organiser Verification Document Submitted',
            message=f'Organiser {user.username} ({user.email}) has submitted a verification document and is awaiting review.\n\nLog in to the admin panel to review it.\n\nThe Evently System',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=admin_emails,
            fail_silently=False,
        )


def send_event_submitted_admin_email(event):
    from accounts.models import User as UserModel
    admins = UserModel.objects.filter(is_staff=True)
    admin_emails = [admin.email for admin in admins]
    if admin_emails:
        send_mail(
            subject=f'New Event Submitted for Review: "{event.title}"',
            message=f'Organiser {event.organiser.username} has submitted a new event titled "{event.title}" scheduled for {event.date} in {event.location}.\n\nLog in to review it at /events/admin/pending/\n\nThe Evently System',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=admin_emails,
            fail_silently=False,
        )


#UKO NA NGAPI?????????????????????????????????????????????????????????????????????????????

def send_email_confirmation(user, email, link):
    send_mail(
        subject='Confirm your email - UkoNaNgapi',
        message=(
            f'Hi {user.username},\n\n'
            f'Confirm this email so you can use it to reset your password and sign in:\n\n'
            f'{link}\n\n'
            f'The link works for 24 hours. If you did not ask for this, you can ignore this email.\n\n'
            f'The UkoNaNgapi Team'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[email],
        fail_silently=False,
    )


def send_password_reset_email(user, email, link):
    send_mail(
        subject='Reset your UkoNaNgapi password',
        message=(
            f'Hi {user.username},\n\n'
            f'Someone asked to reset the password for your account. If that was you, choose a new password here:\n\n'
            f'{link}\n\n'
            f'The link works for a limited time. If it was not you, ignore this email and your password stays the same.\n\n'
            f'The UkoNaNgapi Team'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[email],
        fail_silently=False,
    )


def send_email_changed_notice(user, old_email, new_email_masked):
    send_mail(
        subject='Your UkoNaNgapi email was changed',
        message=(
            f'Hi {user.username},\n\n'
            f'The email on your account was changed to {new_email_masked}.\n\n'
            f'If you did this, there is nothing more to do. If you did not, sign in and change your password, '
            f'then contact the admin.\n\n'
            f'The UkoNaNgapi Team'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[old_email],
        fail_silently=False,
    )
