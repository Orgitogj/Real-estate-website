from decimal import Decimal, InvalidOperation

from .models import Property


def _clean_str(value, max_length=120):
    if not value:
        return ''
    return str(value).strip()[:max_length]


def _clean_int(value, minimum=0, maximum=100_000_000):
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        return None
    if number < minimum or number > maximum:
        return None
    return number


def _clean_decimal(value, minimum=0, maximum=Decimal('999999999')):
    try:
        number = Decimal(str(value).strip().replace(' ', '').replace(',', ''))
    except (TypeError, ValueError, InvalidOperation):
        return None
    if number < minimum or number > maximum:
        return None
    return number


def _clean_choice(value, choices):
    value = _clean_str(value, 40)
    valid = {key for key, _label in choices}
    return value if value in valid else ''


class PropertyFilters:

    SORT_OPTIONS = [
        ('newest',     'Më të rejat'),
        ('oldest',     'Më të vjetrat'),
        ('price_asc',  'Çmimi: i ulët → i lartë'),
        ('price_desc', 'Çmimi: i lartë → i ulët'),
        ('area_asc',   'Sipërfaqja: e vogël → e madhe'),
        ('area_desc',  'Sipërfaqja: e madhe → e vogël'),
        ('featured',   'Të zgjedhurat'),
    ]

    FEATURE_KEYS = [field for field, _label, _icon in Property.FEATURE_FIELDS]

    def __init__(self, **kwargs):
        self.q            = kwargs.get('q', '')
        self.transaction  = kwargs.get('transaction', '')
        self.type         = kwargs.get('type', '')
        self.status       = kwargs.get('status', '')
        self.city         = kwargs.get('city', '')
        self.neighborhood = kwargs.get('neighborhood', '')
        self.min_price    = kwargs.get('min_price')
        self.max_price    = kwargs.get('max_price')
        self.min_area     = kwargs.get('min_area')
        self.max_area     = kwargs.get('max_area')
        self.bedrooms     = kwargs.get('bedrooms')
        self.bathrooms    = kwargs.get('bathrooms')
        self.furnishing   = kwargs.get('furnishing', '')
        self.features     = kwargs.get('features', [])
        self.agency       = kwargs.get('agency')
        self.agent        = kwargs.get('agent')
        self.sort         = kwargs.get('sort', 'newest')
        self.bbox         = kwargs.get('bbox')


    @classmethod
    def from_query(cls, query_dict):
        get = query_dict.get

        min_price = _clean_decimal(get('min_price'))
        max_price = _clean_decimal(get('max_price'))
        min_area  = _clean_int(get('min_area'))
        max_area  = _clean_int(get('max_area'))

        if min_price is not None and max_price is not None and min_price > max_price:
            min_price, max_price = max_price, min_price
        if min_area is not None and max_area is not None and min_area > max_area:
            min_area, max_area = max_area, min_area

        sort = _clean_str(get('sort'), 20)
        if sort not in {key for key, _ in cls.SORT_OPTIONS}:
            sort = 'newest'

        if hasattr(query_dict, 'getlist'):
            raw_features = query_dict.getlist('features')
        else:
            raw_value = get('features')
            if isinstance(raw_value, (list, tuple, set)):
                raw_features = list(raw_value)
            elif raw_value:
                raw_features = [raw_value]
            else:
                raw_features = []

        features = [key for key in raw_features if key in cls.FEATURE_KEYS]

        for key in cls.FEATURE_KEYS:
            if key not in features and str(get(key, '')).strip() in ('1', 'on', 'true'):
                features.append(key)

        return cls(
            q            = _clean_str(get('q'), 120),
            transaction  = _clean_choice(get('transaction'), Property.TRANSACTION_CHOICES),
            type         = _clean_choice(get('type'), Property.TYPE_CHOICES),
            status       = _clean_choice(get('status'), Property.STATUS_CHOICES),
            city         = _clean_str(get('city'), 100),
            neighborhood = _clean_str(get('neighborhood'), 100),
            min_price    = min_price,
            max_price    = max_price,
            min_area     = min_area,
            max_area     = max_area,
            bedrooms     = _clean_int(get('bedrooms'), maximum=50),
            bathrooms    = _clean_int(get('bathrooms'), maximum=50),
            furnishing   = _clean_choice(get('furnishing'), Property.FURNISHING_CHOICES),
            features     = features,
            agency       = _clean_int(get('agency')),
            agent        = _clean_int(get('agent')),
            sort         = sort,
            bbox         = _parse_bbox(get('bbox')),
        )


    def as_dict(self):
        data = {}
        for key in ('q', 'transaction', 'type', 'status', 'city', 'neighborhood',
                    'furnishing', 'min_price', 'max_price', 'min_area', 'max_area',
                    'bedrooms', 'bathrooms', 'agency', 'agent'):
            value = getattr(self, key)
            if value not in (None, '', []):
                data[key] = value
        if self.sort and self.sort != 'newest':
            data['sort'] = self.sort
        if self.features:
            data['features'] = list(self.features)
        return data

    def querystring(self, **overrides):
        from urllib.parse import urlencode
        data = self.as_dict()
        data.update({k: v for k, v in overrides.items() if v not in (None, '')})
        features = data.pop('features', [])
        pairs = [(k, v) for k, v in data.items()]
        pairs += [('features', f) for f in features]
        return urlencode(pairs)

    @property
    def active_count(self):
        data = self.as_dict()
        count = len(data.get('features', []))
        count += len([k for k in data if k not in ('sort', 'features')])
        return count

    @property
    def is_empty(self):
        return self.active_count == 0

    def has_feature(self, key):
        return key in self.features


def _parse_bbox(raw):
    if not raw:
        return None
    parts = str(raw).split(',')
    if len(parts) != 4:
        return None
    try:
        sw_lat, sw_lng, ne_lat, ne_lng = (float(p) for p in parts)
    except (TypeError, ValueError):
        return None
    if not (-90 <= sw_lat <= 90 and -90 <= ne_lat <= 90):
        return None
    if not (-180 <= sw_lng <= 180 and -180 <= ne_lng <= 180):
        return None
    return (sw_lat, sw_lng, ne_lat, ne_lng)
