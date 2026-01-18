from django.db import models
from django.contrib.auth.models import User
from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver        
import urllib.parse

class LostFoundItem(models.Model):

    ITEM_TYPES = [
        ('Lost', 'Lost Item'),
        ('Found', 'Found Item'),
    ]
    
    ITEM_CATEGORIES = [
        ('Electronics', 'Electronics'),
        ('Accessories', 'Accessories'),
        ('Valuables', 'Valuables'),
        ('Bags', 'Bags'),
        ('Documents', 'Documents'),
        ('Other', 'Other'),
    ]

    # Links to the user who posted the item
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    
    # Form fields
    title = models.CharField(max_length=100)
    type = models.CharField(max_length=10, choices=ITEM_TYPES) # Lost or Found
    description = models.TextField()
    category = models.CharField(max_length=20, choices=ITEM_CATEGORIES)
    date = models.DateField()
    location = models.CharField(max_length=255, help_text="Where did you lose/find this item?")
    contact_email = models.EmailField()
    
    # Image upload (Optional)
    image = models.ImageField(upload_to='item_images/', blank=True, null=True, help_text="Upload a photo to help identify the item better")

    # Mark as Resolved feature
    is_resolved = models.BooleanField(default=False)
    
    # Timestamp for ordering
    posted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.type}: {self.title}"

    def get_gmail_compose_url(self):
        """Generate a Gmail compose URL with pre-filled subject and body"""
        subject = f"Regarding your {self.type.lower()} item: {self.title}"
        
        if self.type == 'Lost':

            body = f"""Hi {self.user.first_name or self.user.username},

I saw your lost item post on ClaimConnect and I believe I may have found your item!

Item Details from your post:
- Title: {self.title}
- Category: {self.category}
- Date Lost: {self.date}
- Location: {self.location}

I found an item that matches this description. Please let me know:
1. Can you provide additional details to verify this is your item?
2. When and where would be convenient for you to meet for pickup?

Looking forward to helping you recover your item!

Best regards"""
        else:  # Found item

            body = f"""Hi {self.user.first_name or self.user.username},

I saw your found item post on ClaimConnect and I believe this might be my lost item!

Item Details from your post:
- Title: {self.title}
- Category: {self.category}
- Date Found: {self.date}
- Location Found: {self.location}

I lost an item matching this description. To verify ownership, I can provide:
- Additional details about the item's appearance
- Proof of purchase or ownership if needed
- Any unique identifying features

Could we arrange a time to meet so I can identify and claim the item if it's mine?

Thank you so much for posting this!

Best regards"""
        
        # URL encode the parameters
        subject_encoded = urllib.parse.quote(subject)
        body_encoded = urllib.parse.quote(body)
        to_encoded = urllib.parse.quote(self.contact_email)
        
        # Gmail compose URL
        gmail_url = f"https://mail.google.com/mail/?view=cm&fs=1&to={to_encoded}&su={subject_encoded}&body={body_encoded}"
        
        return gmail_url

    class Meta:
        ordering = ['-posted_at']


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=15)
    college_institution = models.CharField(max_length=255)

    def __str__(self):
        return self.user.username

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Creates a Profile object when a new User is created."""
    if created:
        # Create the profile with default empty values for required fields
        Profile.objects.create(
            user=instance,
            # It's safer to ensure required CharFields have a value upon creation
            full_name='',
            phone_number='',
            college_institution=''
        )

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """Saves the Profile object when the User object is saved."""
    # Check if the instance actually has a profile before trying to save it.
    if hasattr(instance, 'profile'):
        instance.profile.save()

class Notification(models.Model):
    """Notification for users when a new lost/found item is posted."""
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    item = models.ForeignKey(LostFoundItem, on_delete=models.CASCADE, related_name='notifications')
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"To {self.recipient.username}: {self.message[:40]}..."


@receiver(post_save, sender=LostFoundItem)
def create_item_post_notifications(sender, instance, created, **kwargs):
    """Create a notification for all users except the poster when an item is posted."""
    if not created:
        return
    # Avoid notifying the poster
    from django.contrib.auth import get_user_model
    UserModel = get_user_model()
    # Build a concise message
    verb = 'lost' if instance.type == 'Lost' else 'found'
    message = f"New {instance.type.lower()} item posted: {instance.title} ({verb} at {instance.location})"
    recipients = UserModel.objects.exclude(id=instance.user_id)
    bulk_notifications = [
        Notification(recipient=user, item=instance, message=message)
        for user in recipients
    ]
    if bulk_notifications:
        Notification.objects.bulk_create(bulk_notifications, ignore_conflicts=True)