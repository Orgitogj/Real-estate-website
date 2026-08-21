from django.db.models import F

from ..models import Property, PropertyImage
from ..validators import validate_image_upload


class PropertyService:


    @staticmethod
    def save(form, agent=None, agency=None, gallery_files=None, delete_image_ids=None):
        prop = form.save(commit=False)

        if agent is not None:
            prop.agent = agent
        if agency is not None:
            prop.agency = agency
        elif prop.agent_id and prop.agent.agency_id:
            prop.agency_id = prop.agent.agency_id

        prop.save()
        form.save_m2m()

        PropertyService.sync_gallery(prop, gallery_files, delete_image_ids)
        return prop

    @staticmethod
    def sync_gallery(prop, gallery_files=None, delete_image_ids=None):
        if delete_image_ids:
            PropertyImage.objects.filter(pk__in=delete_image_ids, property=prop).delete()

        if gallery_files:
            start = prop.images.count()
            for index, image_file in enumerate(gallery_files):
                validate_image_upload(image_file)
                PropertyImage.objects.create(
                    property=prop,
                    image=image_file,
                    is_main=(start == 0 and index == 0),
                    order=start + index,
                )


    @staticmethod
    def register_view(prop):
        Property.objects.filter(pk=prop.pk).update(views_count=F('views_count') + 1)

    @staticmethod
    def similar(prop, limit=3):
        base = Property.objects.published().exclude(pk=prop.pk).with_relations()

        similar = base.filter(type=prop.type, city=prop.city)
        if similar.count() < limit:
            similar = base.filter(city=prop.city)
        if similar.count() < limit:
            similar = base
        return similar.order_by('-is_featured', '-created_at')[:limit]

    @staticmethod
    def featured(limit=6):
        featured = Property.objects.published().filter(is_featured=True).with_relations()
        if featured.exists():
            return featured[:limit]
        return Property.objects.published().with_relations().order_by('-created_at')[:limit]

    @staticmethod
    def latest(limit=8):
        return Property.objects.published().with_relations().order_by('-created_at')[:limit]
