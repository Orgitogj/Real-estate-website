from django.urls import path

from ..views import agency

app_name = 'agency'

urlpatterns = [
    path('login/', agency.agency_login, name='login'),
    path('logout/', agency.agency_logout, name='logout'),

    path('', agency.dashboard, name='dashboard'),
    path('dashboard-data/', agency.dashboard_data, name='dashboard_data'),

    path('prona/', agency.property_list, name='properties'),
    path('prona/shto/', agency.property_add, name='property_add'),
    path('prona/<int:pk>/ndrysho/', agency.property_edit, name='property_edit'),
    path('prona/<int:pk>/fshi/', agency.property_delete, name='property_delete'),
    path('prona/<int:pk>/featured/', agency.property_toggle_featured, name='property_featured'),

    path('agjente/', agency.agent_list, name='agents'),
    path('agjente/shto/', agency.agent_add, name='agent_add'),
    path('agjente/<int:pk>/ndrysho/', agency.agent_edit, name='agent_edit'),
    path('agjente/<int:pk>/toggle/', agency.agent_toggle, name='agent_toggle'),
    path('agjente/<int:pk>/fshi/', agency.agent_delete, name='agent_delete'),

    path('kerkesat/', agency.lead_list, name='leads'),
    path('kerkesat/<int:pk>/pergjigju/', agency.lead_reply, name='lead_reply'),
    path('kerkesat/<int:pk>/status/', agency.lead_status, name='lead_status'),
    path('kerkesat/<int:pk>/fshi/', agency.lead_delete, name='lead_delete'),

    path('vizitat/', agency.visit_list, name='visits'),

    path('vleresimet/', agency.valuation_list, name='valuations'),
    path('vleresimet/<int:pk>/status/', agency.valuation_status, name='valuation_status'),

    path('klientet/', agency.client_list, name='clients'),
    path('klientet/shto/', agency.client_add, name='client_add'),
    path('klientet/<int:pk>/ndrysho/', agency.client_edit, name='client_edit'),
    path('klientet/<int:pk>/fshi/', agency.client_delete, name='client_delete'),

    path('takimet/', agency.meeting_list, name='meetings'),
    path('takimet/shto/', agency.meeting_add, name='meeting_add'),
    path('takimet/<int:pk>/ndrysho/', agency.meeting_edit, name='meeting_edit'),
    path('takimet/<int:pk>/toggle/', agency.meeting_toggle, name='meeting_toggle'),
    path('takimet/<int:pk>/fshi/', agency.meeting_delete, name='meeting_delete'),

    path('marreveshjet/', agency.deal_list, name='deals'),
    path('marreveshjet/shto/', agency.deal_add, name='deal_add'),
    path('marreveshjet/<int:pk>/ndrysho/', agency.deal_edit, name='deal_edit'),
    path('marreveshjet/<int:pk>/fshi/', agency.deal_delete, name='deal_delete'),

    path('raportet/', agency.report_hub, name='reports'),
    path('raportet/<str:key>/', agency.report_detail, name='report_detail'),
    path('eksport/<str:dataset>/', agency.report_export, name='export'),

    path('llogaria/', agency.account, name='account'),
]
