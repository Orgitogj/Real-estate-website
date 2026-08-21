from django.db import IntegrityError

from ..models import Favorite, Property


class FavoriteService:

    @staticmethod
    def toggle(user, prop):
        existing = Favorite.objects.filter(user=user, property=prop).first()
        if existing:
            existing.delete()
            return False
        try:
            Favorite.objects.create(user=user, property=prop)
        except IntegrityError:
            return True
        return True

    @staticmethod
    def add(user, prop):
        Favorite.objects.get_or_create(user=user, property=prop)

    @staticmethod
    def remove(user, prop):
        Favorite.objects.filter(user=user, property=prop).delete()

    @staticmethod
    def list_for(user):
        return (
            Property.objects
            .filter(favorited_by__user=user)
            .with_relations()
            .order_by('-favorited_by__created_at')
        )

    @staticmethod
    def ids_for(user):
        if not user or not user.is_authenticated:
            return set()
        return set(
            Favorite.objects.filter(user=user).values_list('property_id', flat=True)
        )

    @staticmethod
    def count_for(user):
        if not user or not user.is_authenticated:
            return 0
        return Favorite.objects.filter(user=user).count()
