from .blog import blog_category, blog_detail, blog_list
from .directory import agency_detail, agency_list, agent_detail, agent_list
from .home import home
from .i18n import set_language
from .pages import (
    about,
    careers,
    contact,
    privacy_policy,
    terms_of_use,
    testimonial_submit,
    valuation,
)
from .properties import (
    property_detail,
    property_inquiry,
    property_list,
    property_map,
    property_map_data,
    visit_request,
)

__all__ = [
    'home',
    'property_list', 'property_detail', 'property_map', 'property_map_data',
    'property_inquiry', 'visit_request',
    'agent_list', 'agent_detail', 'agency_list', 'agency_detail',
    'about', 'contact', 'careers', 'valuation', 'privacy_policy', 'terms_of_use',
    'testimonial_submit',
    'blog_list', 'blog_detail', 'blog_category',
    'set_language',
]
