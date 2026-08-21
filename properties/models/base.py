from django.utils.text import slugify


def unique_slug(model_cls, value, instance=None, field='slug', max_length=220):
    base = slugify(value)[:max_length - 6] or 'item'
    candidate = base
    counter = 1

    qs = model_cls.objects.all()
    if instance is not None and instance.pk:
        qs = qs.exclude(pk=instance.pk)

    while qs.filter(**{field: candidate}).exists():
        candidate = f'{base}-{counter}'
        counter += 1

    return candidate
