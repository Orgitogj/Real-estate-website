from django.urls import path

from ..views import superadmin

app_name = 'superadmin'

urlpatterns = [
    path('login/', superadmin.superadmin_login, name='login'),
    path('logout/', superadmin.superadmin_logout, name='logout'),

    path('', superadmin.dashboard, name='dashboard'),
    path('dashboard-data/', superadmin.dashboard_data, name='dashboard_data'),

    path('agjenci/', superadmin.agency_list, name='agencies'),
    path('agjenci/shto/', superadmin.agency_add, name='agency_add'),
    path('agjenci/<int:pk>/pezullo/', superadmin.agency_suspend, name='agency_suspend'),

    path('agjenci/<int:pk>/', superadmin.agency_overview, name='agency_overview'),
    path('agjenci/<int:pk>/prona/', superadmin.agency_properties, name='agency_properties'),
    path('agjenci/<int:pk>/agjente/', superadmin.agency_agents, name='agency_agents'),
    path('agjenci/<int:pk>/kerkesat/', superadmin.agency_leads, name='agency_leads'),
    path('agjenci/<int:pk>/vizitat/', superadmin.agency_visits, name='agency_visits'),
    path('agjenci/<int:pk>/vleresimet/', superadmin.agency_valuations, name='agency_valuations'),
    path('agjenci/<int:pk>/klientet/', superadmin.agency_clients, name='agency_clients'),
    path('agjenci/<int:pk>/marreveshjet/', superadmin.agency_deals, name='agency_deals'),
    path('agjenci/<int:pk>/raportet/', superadmin.agency_reports, name='agency_reports'),
    path('agjenci/<int:pk>/eksport/<str:dataset>/', superadmin.agency_export, name='agency_export'),

    path('prona/', superadmin.property_list, name='properties'),
    path('agjente/', superadmin.agent_list, name='agents'),
    path('perdorues/', superadmin.user_list, name='users'),
    path('kerkesat/', superadmin.lead_list, name='leads'),
    path('raportet/', superadmin.reports, name='reports'),

    path('faqja/', superadmin.hub, name='site'),
    path('faqja/mesazhet/', superadmin.contact_messages, name='messages'),
    path('faqja/mesazhet/<int:pk>/status/', superadmin.contact_message_status, name='message_status'),
    path('faqja/pershtypjet/', superadmin.testimonials, name='testimonials'),
    path('faqja/pershtypjet/<int:pk>/<str:action>/', superadmin.testimonial_action, name='testimonial_action'),
    path('faqja/komentet/', superadmin.comments, name='comments'),
    path('faqja/komentet/<int:pk>/<str:action>/', superadmin.comment_action, name='comment_action'),
    path('faqja/aplikimet/', superadmin.applications, name='applications'),
    path('faqja/aplikimet/<int:pk>/status/', superadmin.application_status, name='application_status'),
    path('faqja/vleresimet/', superadmin.valuations, name='valuations'),
    path('faqja/vleresimet/<int:pk>/status/', superadmin.valuation_status, name='valuation_status'),

    path('faqja/blog/kategorite/', superadmin.blog_categories, name='blog_categories'),
    path('faqja/blog/kategorite/<int:pk>/fshi/', superadmin.blog_category_delete, name='blog_category_delete'),
    path('faqja/blog/artikujt/', superadmin.blog_posts, name='blog_posts'),
    path('faqja/blog/artikujt/shto/', superadmin.blog_post_add, name='blog_post_add'),
    path('faqja/blog/artikujt/<int:pk>/ndrysho/', superadmin.blog_post_edit, name='blog_post_edit'),
    path('faqja/blog/artikujt/<int:pk>/fshi/', superadmin.blog_post_delete, name='blog_post_delete'),
]
