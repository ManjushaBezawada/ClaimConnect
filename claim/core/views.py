from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q

from .models import LostFoundItem
from .models import LostFoundItem as Item 

from .forms import LostFoundItemForm, UserRegistrationForm

from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.db.models import Count
from .models import LostFoundItem
from .models import Profile
from .models import Notification


# --- Authentication Views ---

def welcome(request):
    return render(request, 'core/welcome.html') 

def logout_view(request):
    logout(request)
    return render(request, 'core/welcome.html')
    

def user_register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            # Save user and profile automatically
            user = form.save()  # form.save() now handles User + Profile
            messages.success(request, "Registration successful! Please log in to continue.")
            return redirect('login')  # Go to login page after registration
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = UserRegistrationForm()

    return render(request, 'core/register.html', {'form': form})


# --- Core App Views ---

@login_required
def dashboard(request):
  
    query = request.GET.get('q')
    
    # Base querysets
    lost_items_qs = LostFoundItem.objects.filter(type='Lost', is_resolved=False)
    found_items_qs = LostFoundItem.objects.filter(type='Found', is_resolved=False)

    if query:
        # Define the common search filter
        search_filter = (
            Q(title__icontains=query) | 
            Q(category__icontains=query) |
            Q(description__icontains=query)
        )
        
        # Apply the filter and limit to 3 for the dashboard
        recent_lost = lost_items_qs.filter(search_filter).order_by('-posted_at')[:3]
        recent_found = found_items_qs.filter(search_filter).order_by('-posted_at')[:3]
        
    else:
        # If no query, just get the 3 most recent items
        recent_lost = lost_items_qs.order_by('-posted_at')[:3]
        recent_found = found_items_qs.order_by('-posted_at')[:3]
        
    context = {
        'recent_lost': recent_lost,
        'recent_found': recent_found,
        'query': query, # Pass the query back to the template
    }
    return render(request, 'core/dashboard.html', context)


@login_required
def post_item(request):
    """Post Lost/Found Item view (Screenshot 1)"""
    if request.method == 'POST':
        form = LostFoundItemForm(request.POST, request.FILES)
        if form.is_valid():
            item = form.save(commit=False)
            item.user = request.user
            item.save()
            messages.success(request, f"Your {item.type} item '{item.title}' has been posted!")
            return redirect('dashboard')
    else:
        form = LostFoundItemForm()
    return render(request, 'core/post_item.html', {'form': form})

@login_required
def lost_items(request):
    """List all lost items (Screenshot 4)"""
    items = LostFoundItem.objects.filter(type='Lost', is_resolved=False)
    return render(request, 'core/lost_items.html', {'items': items, 'title': 'Lost Items'})

@login_required
def found_items(request):
    """List all found items (Screenshot 5)"""
    items = LostFoundItem.objects.filter(type='Found', is_resolved=False)
    return render(request, 'core/found_items.html', {'items': items, 'title': 'Found Items'})

@login_required
def item_detail(request, item_id):
    """Detail view for a single item, including image and 'Mark as Resolved' button."""
    item = get_object_or_404(LostFoundItem, id=item_id)
    # The 'Mark as Resolved' button logic will be handled in the template
    return render(request, 'core/item_detail.html', {'item': item})

@login_required
def mark_as_resolved(request, item_id):
    """Endpoint to mark a user's item as resolved/deleted."""
    item = get_object_or_404(LostFoundItem, id=item_id)
    
    # Crucial Security Check: Only the user who posted can resolve it.
    if item.user != request.user:
        messages.error(request, "You are not authorized to resolve this item.")
        return redirect('item_detail', item_id=item_id)
        
    # Mark the item as resolved (effectively removing it from public lists)
    item.is_resolved = True
    item.save()
    
    messages.success(request, f"Item '{item.title}' marked as resolved and removed from the list.")
    return redirect('user_profile') # Redirect to the user's profile/items list

@login_required
def user_profile(request):
    """User profile and their posted items (Screenshot 2)"""
    user_items = LostFoundItem.objects.filter(user=request.user, is_resolved=False)
    lost_count = user_items.filter(type='Lost').count()
    found_count = user_items.filter(type='Found').count()
    
    context = {
        'lost_count': lost_count,
        'found_count': found_count,
        'user_items': user_items,
    }
    return render(request, 'core/user_profile.html', context)


# A helper function to apply the search logic
def search_items(request, item_type):
    # Get all items of the specified type (Lost or Found)
    items = Item.objects.filter(type=item_type, is_resolved=False).order_by('-date')
    
    # 1. Get the search query from the URL (e.g., ?q=wallet)
    query = request.GET.get('q')

    if query:
        # 2. Build the complex search query using Q objects (OR logic)
        items = items.filter(
            Q(title__icontains=query) | 
            Q(category__icontains=query) |
            Q(description__icontains=query)
        )
    
    # Pass the filtered (or unfiltered) list to the template
    context = {'items': items, 'query': query}
    
    # Select the correct template
    template_name = 'core/lost_items.html' if item_type == 'Lost' else 'core/found_items.html'
    
    return render(request, template_name, context)


def lost_items(request):
    # Call the helper function for Lost items
    return search_items(request, item_type='Lost')

def found_items(request):
    # Call the helper function for Found items
    return search_items(request, item_type='Found')



@staff_member_required # Restricts access to admin/staff users
def stats_dashboard_view(request):
    """Calculates and displays key application metrics."""
    User = get_user_model()

    # Key Metrics
    total_posts = LostFoundItem.objects.count()
    total_users = User.objects.count()
    resolved_posts = LostFoundItem.objects.filter(is_resolved=True).count()
    unresolved_posts = LostFoundItem.objects.filter(is_resolved=False).count()
    
    # Lost/Found Counts
    lost_count = LostFoundItem.objects.filter(type='Lost').count()
    found_count = LostFoundItem.objects.filter(type='Found').count()

    # Posts by Category
    category_counts = LostFoundItem.objects.values('category').annotate(count=Count('category')).order_by('-count')

    context = {
        'total_posts': total_posts,
        'total_users': total_users,
        'resolved_posts': resolved_posts,
        'unresolved_posts': unresolved_posts,
        'lost_count': lost_count,
        'found_count': found_count,
        'category_counts': category_counts,
        'title': 'Application Statistics Dashboard', # Title for the admin header
    }
    # Renders the custom template we'll create next
    #return render(request, 'admin/stats_dashboard.html', context)


@login_required
def notifications_list(request):
    """List notifications for the current user, unread first."""
    notifications = (
        Notification.objects
        .filter(recipient=request.user)
        .order_by('is_read', '-created_at')
    )
    return render(request, 'core/notifications.html', { 'notifications': notifications })


@login_required
def mark_notification_read(request, notification_id):
    """Mark a single notification as read for current user."""
    notif = get_object_or_404(Notification, id=notification_id, recipient=request.user)
    if not notif.is_read:
        notif.is_read = True
        notif.save(update_fields=['is_read'])
    return redirect('notifications')


@login_required
def mark_all_notifications_read(request):
    """Mark all notifications as read for current user."""
    Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    return redirect('notifications')