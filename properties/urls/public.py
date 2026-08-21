from django.urls import path

from ..views import public

urlpatterns = [
    path('', public.home, name='home'),

    path('prona/', public.property_list, name='property_list'),
    path('prona/harta/', public.property_map, name='property_map'),
    path('prona/harta/data/', public.property_map_data, name='property_map_data'),
    path('prona/<slug:slug>/', public.property_detail, name='property_detail'),
    path('prona/<slug:slug>/kerkese/', public.property_inquiry, name='property_inquiry'),
    path('prona/<slug:slug>/vizite/', public.visit_request, name='visit_request'),

    path('agjente/', public.agent_list, name='agent_list'),
    path('agjente/<int:pk>/', public.agent_detail, name='agent_detail'),

    path('agjenci/', public.agency_list, name='agency_list'),
    path('agjenci/<slug:slug>/', public.agency_detail, name='agency_detail'),

    path('rreth-nesh/', public.about, name='about'),
    path('kontakt/', public.contact, name='contact'),
    path('karriera/', public.careers, name='careers'),
    path('vleresim-prone/', public.valuation, name='valuation'),
    path('pershtypje/', public.testimonial_submit, name='testimonial_submit'),
    path('privatesia/', public.privacy_policy, name='privacy_policy'),
    path('kushtet/', public.terms_of_use, name='terms_of_use'),

    path('blog/', public.blog_list, name='blog'),
    path('blog/kategoria/<slug:slug>/', public.blog_category, name='blog_category'),
    path('blog/<slug:slug>/', public.blog_detail, name='blog_detail'),
]
