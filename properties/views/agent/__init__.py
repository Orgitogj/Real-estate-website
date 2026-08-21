from .auth import agent_login, agent_logout
from .dashboard import dashboard, dashboard_data
from .leads import lead_list, lead_reply, lead_status, visit_action, visit_list
from .profile import profile
from .properties import property_add, property_delete, property_edit, property_list

__all__ = [
    'agent_login', 'agent_logout',
    'dashboard', 'dashboard_data',
    'property_list', 'property_add', 'property_edit', 'property_delete',
    'lead_list', 'lead_reply', 'lead_status', 'visit_list', 'visit_action',
    'profile',
]
