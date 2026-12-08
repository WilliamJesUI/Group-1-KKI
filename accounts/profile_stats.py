from django.conf import settings


# Keep demo values in one place so the website and API show the same numbers.
DEMO_STATS = {
    "garden_posts": 12,
    "appreciations": 1200,
    "achievements": 8,
    "plants_growing": 6,
}


def get_profile_stats_data(user):
    """Return raw integer profile statistics shared by HTML views and the API."""
    if getattr(settings, "PROFILE_DEMO_DATA", False):
        return DEMO_STATS.copy()

    # Import lazily to avoid coupling account startup to the Garden/Achievements apps.
    from achievements.models import ClaimedBadge
    from garden.models import Post

    return {
        "garden_posts": Post.objects.filter(author=user).count(),
        "appreciations": Post.likes.through.objects.filter(post__author=user).count(),
        "achievements": ClaimedBadge.objects.filter(user=user, status="APPROVED").count(),
        # The Plants module is not connected to profile statistics yet.
        "plants_growing": 0,
    }
