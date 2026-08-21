from django.urls import path

from ..views import account

app_name = 'account'

urlpatterns = [
    path('login/', account.account_login, name='login'),
    path('regjistrohu/', account.account_register, name='register'),
    path('dil/', account.account_logout, name='logout'),

    path('', account.dashboard, name='dashboard'),
    path('dashboard-data/', account.dashboard_data, name='dashboard_data'),
    path('te-preferuarat/', account.favorite_list, name='favorites'),
    path('te-preferuarat/<int:pk>/toggle/', account.favorite_toggle, name='favorite_toggle'),
    path('te-preferuarat/<int:pk>/hiq/', account.favorite_remove, name='favorite_remove'),
    path('kerkesat/', account.inquiry_list, name='inquiries'),
    path('vizitat/', account.visit_list, name='visits'),
    path('profili/', account.profile, name='profile'),
]
