from django.urls import include, path

from . import account, agency, agent, public, superadmin

urlpatterns = [
    path('superadmin/', include((superadmin.urlpatterns, 'superadmin'), namespace='superadmin')),
    path('agjenci-panel/', include((agency.urlpatterns, 'agency'), namespace='agency')),
    path('agjent-panel/', include((agent.urlpatterns, 'agent'), namespace='agent')),
    path('llogaria/', include((account.urlpatterns, 'account'), namespace='account')),
]

urlpatterns += public.urlpatterns
