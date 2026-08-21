from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.test import TestCase

from properties.permissions import (
    AgencyAccess,
    Role,
    can_export_agency_data,
    can_modify_agency,
    can_modify_property,
    can_view_agency,
    get_role,
)
from properties.tests.factories import make_agency, make_agent, make_customer, make_property, make_superadmin


class RoleResolutionTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.superadmin = make_superadmin()
        cls.agency = make_agency('Alpha')
        cls.agent = make_agent(cls.agency, 'Ana Test')
        cls.customer = make_customer()

    def test_roles(self):
        self.assertEqual(get_role(AnonymousUser()), Role.ANONYMOUS)
        self.assertEqual(get_role(self.superadmin), Role.SUPERADMIN)
        self.assertEqual(get_role(self.agency.owner), Role.AGENCY)
        self.assertEqual(get_role(self.agent.user), Role.AGENT)
        self.assertEqual(get_role(self.customer), Role.USER)


class AccessRuleTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.superadmin = make_superadmin()
        cls.alpha = make_agency('Alpha')
        cls.beta = make_agency('Beta')
        cls.alpha_agent = make_agent(cls.alpha, 'Ana Alpha')
        cls.customer = make_customer()
        cls.alpha_property = make_property(cls.alpha, cls.alpha_agent)

    def test_superadmin_can_view_but_never_modify(self):
        self.assertTrue(can_view_agency(self.superadmin, self.alpha))
        self.assertTrue(can_export_agency_data(self.superadmin, self.alpha))
        self.assertFalse(can_modify_agency(self.superadmin, self.alpha))
        self.assertFalse(can_modify_property(self.superadmin, self.alpha_property))

    def test_owner_can_view_and_modify_own_agency_only(self):
        owner = self.alpha.owner
        self.assertTrue(can_view_agency(owner, self.alpha))
        self.assertTrue(can_modify_agency(owner, self.alpha))
        self.assertFalse(can_view_agency(owner, self.beta))
        self.assertFalse(can_modify_agency(owner, self.beta))

    def test_agent_can_view_own_agency_but_not_modify_it(self):
        user = self.alpha_agent.user
        self.assertTrue(can_view_agency(user, self.alpha))
        self.assertFalse(can_modify_agency(user, self.alpha))
        self.assertTrue(can_modify_property(user, self.alpha_property))

    def test_agent_cannot_modify_other_agents_property(self):
        other_agent = make_agent(self.alpha, 'Beni Alpha')
        other_property = make_property(self.alpha, other_agent)
        self.assertFalse(can_modify_property(other_agent.user, self.alpha_property))
        self.assertTrue(can_modify_property(other_agent.user, other_property))

    def test_customer_has_no_agency_access(self):
        self.assertFalse(can_view_agency(self.customer, self.alpha))
        self.assertFalse(can_modify_agency(self.customer, self.alpha))
        self.assertFalse(can_modify_property(self.customer, self.alpha_property))


class AgencyAccessTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.superadmin = make_superadmin()
        cls.alpha = make_agency('Alpha')

    def test_superadmin_context_is_readonly(self):
        access = AgencyAccess(self.superadmin, self.alpha)
        self.assertTrue(access.can_view)
        self.assertTrue(access.can_export)
        self.assertFalse(access.can_modify)
        self.assertTrue(access.is_readonly)
        self.assertEqual(access.mode, 'readonly')

    def test_owner_context_is_full(self):
        access = AgencyAccess(self.alpha.owner, self.alpha)
        self.assertTrue(access.can_modify)
        self.assertFalse(access.is_readonly)
        self.assertEqual(access.mode, 'full')

    def test_assert_can_modify_raises_for_superadmin(self):
        access = AgencyAccess(self.superadmin, self.alpha)
        access.assert_can_view()
        with self.assertRaises(PermissionDenied):
            access.assert_can_modify()
