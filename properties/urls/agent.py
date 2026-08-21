from django.urls import path

from ..views import agent

app_name = 'agent'

urlpatterns = [
    path('login/', agent.agent_login, name='login'),
    path('logout/', agent.agent_logout, name='logout'),

    path('', agent.dashboard, name='dashboard'),
    path('dashboard-data/', agent.dashboard_data, name='dashboard_data'),

    path('prona/', agent.property_list, name='properties'),
    path('prona/shto/', agent.property_add, name='property_add'),
    path('prona/<int:pk>/ndrysho/', agent.property_edit, name='property_edit'),
    path('prona/<int:pk>/fshi/', agent.property_delete, name='property_delete'),

    path('kerkesat/', agent.lead_list, name='leads'),
    path('kerkesat/<int:pk>/pergjigju/', agent.lead_reply, name='lead_reply'),
    path('kerkesat/<int:pk>/status/', agent.lead_status, name='lead_status'),

    path('vizitat/', agent.visit_list, name='visits'),
    path('vizitat/<int:pk>/<str:action>/', agent.visit_action, name='visit_action'),

    path('profili/', agent.profile, name='profile'),
]
