from django.contrib import admin

from .models import Favorite, Inquiry, UserProfile


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'property', 'agency', 'agent', 'status', 'created_at']
    list_filter = ['status', 'source', 'agency', 'created_at']
    search_fields = ['name', 'email', 'phone', 'message', 'property__title']
    autocomplete_fields = []
    readonly_fields = ['created_at', 'ip_address']
    list_select_related = ['property', 'agency', 'agent']


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ['user', 'property', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'user__email', 'property__title']
    list_select_related = ['user', 'property']


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'phone', 'city', 'newsletter', 'created_at']
    list_filter = ['newsletter', 'city']
    search_fields = ['user__username', 'user__email', 'phone']
    list_select_related = ['user']
