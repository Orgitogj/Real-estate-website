"""Upload validation.

Django only verifies that an upload is a real image inside `forms.ImageField`.
Anything that writes to a model's ImageField directly — `Model.objects.create(
image=uploaded_file)` — skips that entirely, because model `save()` does not run
field validators. The gallery upload path does exactly that, so the checks live
here and are applied explicitly at both the form and model layer.
"""

from django.core.exceptions import ValidationError
from django.template.defaultfilters import filesizeformat
from django.utils.translation import gettext_lazy as _

MAX_IMAGE_SIZE = 5 * 1024 * 1024

ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}

ALLOWED_IMAGE_FORMATS = {'JPEG', 'PNG', 'WEBP', 'GIF'}

ALLOWED_DOCUMENT_EXTENSIONS = {'.pdf', '.doc', '.docx', '.png', '.jpg', '.jpeg'}
MAX_DOCUMENT_SIZE = 5 * 1024 * 1024


def _extension(name):
    _, _, ext = (name or '').rpartition('.')
    return f'.{ext.lower()}' if ext else ''


def validate_image_upload(upload):
    """Reject anything that is not a real raster image we are happy to serve."""
    if not upload:
        return upload

    if not hasattr(upload, 'file') or getattr(upload, '_committed', False):
        return upload

    size = getattr(upload, 'size', None)
    if size is not None and size > MAX_IMAGE_SIZE:
        raise ValidationError(
            _('Fotoja "%(name)s" është %(size)s. Maksimumi i lejuar është %(max)s.'),
            code='image_too_large',
            params={
                'name': upload.name,
                'size': filesizeformat(size),
                'max': filesizeformat(MAX_IMAGE_SIZE),
            },
        )

    extension = _extension(getattr(upload, 'name', ''))
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(
            _('Formati "%(ext)s" nuk pranohet. Përdorni JPG, PNG, WEBP ose GIF.'),
            code='image_bad_extension',
            params={'ext': extension or '—'},
        )

    from PIL import Image

    try:
        position = upload.tell() if hasattr(upload, 'tell') else 0
        upload.seek(0)
        image = Image.open(upload)
        image.verify()
        image_format = (image.format or '').upper()
    except ValidationError:
        raise
    except Exception:
        raise ValidationError(
            _('Fajlli "%(name)s" nuk është një imazh i vlefshëm.'),
            code='image_invalid',
            params={'name': getattr(upload, 'name', '—')},
        )
    finally:
        try:
            upload.seek(position)
        except Exception:  # pragma: no cover - non-seekable stream
            pass

    if image_format not in ALLOWED_IMAGE_FORMATS:
        raise ValidationError(
            _('Formati i imazhit "%(format)s" nuk pranohet.'),
            code='image_bad_format',
            params={'format': image_format or '—'},
        )

    return upload


def validate_document_upload(upload):
    """Size and extension check for CVs and similar attachments."""
    if not upload:
        return upload

    size = getattr(upload, 'size', None)
    if size is not None and size > MAX_DOCUMENT_SIZE:
        raise ValidationError(
            _('Fajlli nuk mund të jetë më i madh se %(max)s.'),
            code='document_too_large',
            params={'max': filesizeformat(MAX_DOCUMENT_SIZE)},
        )

    if _extension(getattr(upload, 'name', '')) not in ALLOWED_DOCUMENT_EXTENSIONS:
        raise ValidationError(
            _('Formati i fajllit nuk pranohet. Përdorni PDF, DOC ose imazh.'),
            code='document_bad_extension',
        )

    return upload
