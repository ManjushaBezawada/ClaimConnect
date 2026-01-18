from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin
from django.urls import path
from django.db.models import Count
from .models import LostFoundItem, Profile
from .views import stats_dashboard_view 

# --- 1. Custom AdminSite to add 'Stats' URL ---
class LostFoundAdminSite(admin.AdminSite):
    site_header = "ClaimConnect Administration" 
    site_title = "ClaimConnect"
    index_title = "Dashboard"

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('stats/', self.admin_view(stats_dashboard_view), name='stats_dashboard'),
        ]
        return custom_urls + urls

admin.site = LostFoundAdminSite() 


# --- 2. Posts Table Customization (LostFoundItem) ---
@admin.register(LostFoundItem, site=admin.site)
class LostFoundItemAdmin(admin.ModelAdmin):

    list_display = (
        'title', 
        'type', 
        'category',
        'is_resolved',
        'user', 
        'location', 
        'posted_at',
    )
    
    # Quick filtering of posts
    list_filter = ('type', 'category', 'is_resolved', 'posted_at')
    search_fields = ('title', 'description', 'location', 'user__username')
    date_hierarchy = 'posted_at'
    
    # Actions for bulk management
    actions = ['mark_resolved', 'mark_unresolved']

    def mark_resolved(self, request, queryset):
        queryset.update(is_resolved=True)
    mark_resolved.short_description = "Mark selected posts as Resolved"

    def mark_unresolved(self, request, queryset):
        queryset.update(is_resolved=False)
    mark_unresolved.short_description = "Mark selected posts as Unresolved"


# --- 3. Users Table Customization (Optional Enhancement) ---
# To show more user fields on the Users Table list view
# The default User model doesn't have 'full_name', 'phone_number', etc., 
# unless you added them to the User model, but we can enhance what's available.
#admin.site.unregister(User) # Unregister the default UserAdmin

class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_name_plural = 'Profile Information'
    fields = ('full_name', 'phone_number', 'college_institution') 


@admin.register(User, site=admin.site)
class CustomUserAdmin(UserAdmin):
    
    # 1. Define methods to access the Profile fields for the list display
    def user_full_name(self, obj):
        return obj.profile.full_name
    user_full_name.short_description = 'Full Name'
    
    def mobile_number(self, obj):
        return obj.profile.phone_number
    mobile_number.short_description = 'Mobile' 
    
    def college(self, obj):
        return obj.profile.college_institution
    college.short_description = 'College/Institution'

    # 2. Update list_display to include the new methods
    list_display = (
        'username', 
        'user_full_name',       
        'mobile_number',        
        'college',              
        'email', 
        'is_staff', 
        'last_login'
    )
    
    # 3. Add search fields for the Profile model
    search_fields = (
        'username', 
        'email',
        'profile__full_name',
        'profile__phone_number',
        'profile__college_institution',
    )
    
    # 4. Add the inline to show profile fields on the User detail page
    inlines = [ProfileInline]
    
    # Optional: Customize the fields shown on the User detail page
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        (('Personal info'), {'fields': ('first_name', 'last_name', 'email')}), 
        (('Permissions'), {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        (('Important dates'), {'fields': ('last_login', 'date_joined')}),
    )