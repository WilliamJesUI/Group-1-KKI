from django.contrib import admin

from accounts.models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "location", "favorite_plant", "growing_style", "avatar_color", "created_at")
<<<<<<< HEAD
    search_fields = ("user__username", "user__email", "location", "favorite_plant__name")
=======
    search_fields = ("user__username", "user__email", "location", "favorite_plant")
>>>>>>> f805ebd8c86fe4dec50bdc09a9154d4fae159c3b
    list_filter = ("growing_style",)
