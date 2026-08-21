from .agency import (
    AgencyCreateForm,
    AgencyProfileForm,
    LoginForm,
    PasswordChangeForm,
)
from .agent import AgentCreateForm, AgentForm, AgentProfileForm
from .blog import CommentForm, PostCategoryForm, PostForm
from .career import JobApplicationForm
from .crm import ClientForm, DealForm, MeetingForm
from .inquiry import (
    ContactForm,
    InquiryForm,
    LeadReplyForm,
    LeadStatusForm,
    VisitRequestForm,
)
from .property import PropertyForm
from .search import PropertySearchForm
from .testimonial import TestimonialForm
from .user import RegisterForm, UserAccountForm, UserProfileForm
from .valuation import PropertyValuationForm, ValuationStatusForm

__all__ = [
    'AgencyCreateForm', 'AgencyProfileForm', 'LoginForm', 'PasswordChangeForm',
    'AgentCreateForm', 'AgentForm', 'AgentProfileForm',
    'CommentForm', 'PostCategoryForm', 'PostForm',
    'JobApplicationForm',
    'ClientForm', 'DealForm', 'MeetingForm',
    'ContactForm', 'InquiryForm', 'LeadReplyForm', 'LeadStatusForm', 'VisitRequestForm',
    'PropertyForm',
    'PropertySearchForm',
    'TestimonialForm',
    'RegisterForm', 'UserAccountForm', 'UserProfileForm',
    'PropertyValuationForm', 'ValuationStatusForm',
]
