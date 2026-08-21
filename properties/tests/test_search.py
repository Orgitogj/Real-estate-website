from django.test import TestCase

from properties.filters import PropertyFilters
from properties.services import SearchService
from properties.tests.factories import make_agency, make_agent, make_property


class PropertyFiltersTests(TestCase):

    def test_empty_query_produces_no_filters(self):
        filters = PropertyFilters.from_query({})
        self.assertTrue(filters.is_empty)
        self.assertEqual(filters.sort, 'newest')

    def test_invalid_values_are_dropped(self):
        filters = PropertyFilters.from_query({
            'min_price': 'abc',
            'bedrooms': '-4',
            'type': 'spaceship',
            'transaction': 'barter',
            'sort': 'drop table',
        })
        self.assertIsNone(filters.min_price)
        self.assertIsNone(filters.bedrooms)
        self.assertEqual(filters.type, '')
        self.assertEqual(filters.transaction, '')
        self.assertEqual(filters.sort, 'newest')

    def test_inverted_ranges_are_swapped(self):
        filters = PropertyFilters.from_query({
            'min_price': '500000', 'max_price': '100000',
            'min_area': '300', 'max_area': '50',
        })
        self.assertEqual(int(filters.min_price), 100000)
        self.assertEqual(int(filters.max_price), 500000)
        self.assertEqual(filters.min_area, 50)
        self.assertEqual(filters.max_area, 300)

    def test_querystring_preserves_active_filters(self):
        filters = PropertyFilters.from_query({'city': 'Tiranë', 'type': 'apartment'})
        query = filters.querystring()
        self.assertIn('city=Tiran', query)
        self.assertIn('type=apartment', query)


class SearchServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.agency = make_agency('Alpha')
        cls.agent = make_agent(cls.agency, 'Ana Test')

        cls.sale_flat = make_property(
            cls.agency, cls.agent, title='Apartament në Bllok', transaction='sale',
            type='apartment', city='Tiranë', price=120000, area_m2=95, bedrooms=2,
            elevator=True, parking=True,
        )
        cls.rent_flat = make_property(
            cls.agency, cls.agent, title='Apartament me qira', transaction='rent',
            type='apartment', city='Tiranë', price=600, area_m2=70, bedrooms=1,
        )
        cls.villa = make_property(
            cls.agency, cls.agent, title='Vilë me pamje deti', transaction='sale',
            type='villa', city='Vlorë', price=350000, area_m2=240, bedrooms=5,
            sea_view=True, pool=True,
        )
        cls.hidden = make_property(
            cls.agency, cls.agent, title='Pronë e fshehur', available=False, city='Durrës',
        )

    def search(self, params):
        filters = PropertyFilters.from_query(params)
        return list(SearchService.search(filters))

    def test_unavailable_properties_are_never_returned(self):
        self.assertNotIn(self.hidden, self.search({}))

    def test_transaction_filter(self):
        self.assertEqual(self.search({'transaction': 'rent'}), [self.rent_flat])

    def test_type_and_city_combined(self):
        results = self.search({'type': 'apartment', 'city': 'Tiranë'})
        self.assertCountEqual(results, [self.sale_flat, self.rent_flat])

    def test_full_advanced_combination(self):
        results = self.search({
            'transaction': 'sale',
            'type': 'apartment',
            'city': 'Tiranë',
            'min_price': '100000',
            'max_price': '250000',
            'min_area': '80',
            'max_area': '150',
            'bedrooms': '2',
        })
        self.assertEqual(results, [self.sale_flat])

    def test_features_are_and_combined(self):
        both = self.search({'features': ['sea_view', 'pool']})
        self.assertEqual(both, [self.villa])

        impossible = self.search({'features': ['sea_view', 'elevator']})
        self.assertEqual(impossible, [])

    def test_feature_shorthand_params(self):
        self.assertEqual(self.search({'parking': '1'}), [self.sale_flat])

    def test_bedrooms_is_minimum(self):
        results = self.search({'bedrooms': '2'})
        self.assertCountEqual(results, [self.sale_flat, self.villa])

    def test_text_search_matches_title_and_city(self):
        self.assertEqual(self.search({'q': 'pamje deti'}), [self.villa])
        self.assertCountEqual(self.search({'q': 'Tiranë'}), [self.sale_flat, self.rent_flat])

    def test_text_search_matches_listing_reference(self):
        self.assertEqual(self.search({'q': self.villa.reference}), [self.villa])
        self.assertEqual(self.search({'q': str(self.villa.pk)}), [self.villa])

    def test_sorting_price(self):
        asc = self.search({'transaction': 'sale', 'sort': 'price_asc'})
        self.assertEqual(asc, [self.sale_flat, self.villa])

        desc = self.search({'transaction': 'sale', 'sort': 'price_desc'})
        self.assertEqual(desc, [self.villa, self.sale_flat])

    def test_sorting_area(self):
        asc = self.search({'sort': 'area_asc'})
        self.assertEqual(asc[0], self.rent_flat)
        self.assertEqual(asc[-1], self.villa)

        desc = self.search({'sort': 'area_desc'})
        self.assertEqual(desc[0], self.villa)

    def test_sorting_oldest_and_newest(self):
        newest = self.search({'sort': 'newest'})
        oldest = self.search({'sort': 'oldest'})
        self.assertEqual(newest, list(reversed(oldest)))

    def test_bbox_filters_to_visible_area(self):
        self.villa.latitude, self.villa.longitude = 40.4667, 19.4897
        self.villa.save(update_fields=['latitude', 'longitude'])

        inside = self.search({'bbox': '40.0,19.0,41.0,20.0'})
        self.assertEqual(inside, [self.villa])

        outside = self.search({'bbox': '10.0,10.0,11.0,11.0'})
        self.assertEqual(outside, [])

    def test_facets_come_from_database(self):
        facets = SearchService.facets()
        self.assertIn('Tiranë', facets['cities'])
        self.assertIn('Vlorë', facets['cities'])
        self.assertNotIn('Durrës', facets['cities'])

    def test_pagination(self):
        page = SearchService.paginate(SearchService.search(PropertyFilters()), 1, page_size=2)
        self.assertEqual(len(page.object_list), 2)
        self.assertTrue(page.has_next())
