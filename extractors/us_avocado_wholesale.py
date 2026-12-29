"""Source-native USDA fruit terminal quotes; analytics belong to the dashboard."""
import pandas as pd
import os
from import_utils import _ensure_utils_import
from produce_sources.ams import collect
from produce_sources.common import publish, numeric

REPORTS = ('2277', '2281', '2285', '2290', '2302', '2306', '2310', '2314', '2318')
STEM = 'US_AVOCADO_WHOLESALE_DAILY'
KEYS = ['DATE', 'slug_id', 'SOURCE_ROW']
METRICS = ['low_price', 'high_price', 'mostly_low_price', 'mostly_high_price']


def parse_quotes(records):
    """Retain every API field and the reported price ranges, without midpoints."""
    frame = pd.DataFrame(records)
    if frame.empty or not {'report_date', 'commodity', 'slug_id'}.issubset(frame):
        raise ValueError('USDA avocado quote schema changed or source is empty')
    if frame.commodity.ne('Avocados').any():
        raise ValueError('USDA avocado source returned another commodity')
    frame['DATE'] = frame.report_date
    # Several source rows can share specifications: a priced row followed by
    # an unpriced lot comment is not a replacement quote. Preserve both.
    frame['SOURCE_ROW'] = frame.groupby(['report_date', 'slug_id'], dropna=False).cumcount()
    for column in METRICS:
        if column not in frame:
            frame[column] = None
        frame[column] = frame[column].map(numeric)
    return frame


def run():
    frame = parse_quotes(collect(REPORTS, STEM, crops=('Avocados',), default='2023-01-01',
                                 start=pd.Timestamp(os.getenv('PRODUCE_START_DATE', '2023-01-01')).date()))
    # Rebuild from cached historical source responses plus refreshed recent
    # windows, so deleted/reordered source rows cannot survive an overlap merge.
    return publish(frame, STEM, keys=KEYS, numeric=METRICS, merge=False, retain_unpriced=True,
                   source='USDA AMS',
                   note='Nine terminal fruit reports; source-native API fields and price ranges retained. No calculated midpoint, USD/lb conversion, weekly aggregation or city weighting. Analytics belong to industry-dashboard. Boston uses Everett; New York uses Bronx.')


if __name__ == '__main__':
    run()
