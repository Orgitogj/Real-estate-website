from .auth import account_login, account_logout, account_register
from .dashboard import dashboard, dashboard_data
from .favorites import favorite_list, favorite_remove, favorite_toggle
from .inquiries import inquiry_list, visit_list
from .profile import profile

__all__ = [
    'account_login', 'account_logout', 'account_register',
    'dashboard', 'dashboard_data',
    'favorite_list', 'favorite_toggle', 'favorite_remove',
    'inquiry_list', 'visit_list',
    'profile',
]
