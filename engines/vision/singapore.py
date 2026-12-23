"""One-shot facility counts. Never convert to individual slot states."""
import json
from datetime import datetime, timezone, timedelta
from urllib.request import urlopen

URL = 'https://api.data.gov.sg/v1/transport/carpark-availability'
SG = timezone(timedelta(hours=8))


def parse(payload, received, max_age=timedelta(minutes=10)):
    if received.utcoffset() is None:
        raise ValueError('Require aware retrieval time')
    records = {}
    for item in payload['items']:
        for park in item['carpark_data']:
            try:
                key = park['carpark_number'].strip()
                if not key:
                    continue
                t = datetime.fromisoformat(park['update_datetime'])
                if t.tzinfo is None:
                    t = t.replace(tzinfo=SG)
                cars = [r for r in park['carpark_info'] if r['lot_type'] == 'C']
                if len(cars) != 1:
                    continue
                available, total = (int(cars[0][k]) for k in ('lots_available', 'total_lots'))
                if not (0 <= available <= total and total > 0):
                    continue
            except (KeyError, TypeError, ValueError, AttributeError):
                continue
            if key in records and datetime.fromisoformat(records[key]['updated']) >= t:
                continue
            records[key] = dict(source='SG-HDB', facility=key, available=available,
                                total=total, updated=t.isoformat(), received=received.isoformat(),
                                recent=timedelta(0) <= received-t <= max_age)
    return list(records.values())


if __name__ == '__main__':
    with urlopen(URL, timeout=20) as response:
        payload = json.load(response)
    for record in parse(payload, datetime.now(timezone.utc)):
        print(json.dumps(record))
