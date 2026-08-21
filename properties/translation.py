from modeltranslation.translator import register, TranslationOptions
from .models import (
    Agent,
    Property,
    PropertyImage,
    PostCategory,
    Post,
    Testimonial,
)


@register(Agent)
class AgentTranslationOptions(TranslationOptions):
    fields = ('bio', 'role')


@register(Property)
class PropertyTranslationOptions(TranslationOptions):
    fields = ('title', 'description', 'location', 'neighborhood')
    required_languages = {'sq': ('title',)}


@register(PropertyImage)
class PropertyImageTranslationOptions(TranslationOptions):
    fields = ('caption',)


@register(PostCategory)
class PostCategoryTranslationOptions(TranslationOptions):
    fields = ('name',)


@register(Post)
class PostTranslationOptions(TranslationOptions):
    fields = ('title', 'body', 'excerpt')
    required_languages = {'sq': ('title', 'body')}


@register(Testimonial)
class TestimonialTranslationOptions(TranslationOptions):
    fields = ('message', 'message_short')