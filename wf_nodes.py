"""Wildfire Watch: current wildfires from the National Interagency Fire Center (WFIGS),
new-fire and growing-fire alerts, fire weather and rain from the National Weather Service."""
import datetime
import json
import math
import os
import re
import time
import urllib.parse

import udi_interface

import alerts
import kit
import wordbook

LOGGER = udi_interface.LOGGER
API = ('https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/'
       'WFIGS_Incident_Locations_Current/FeatureServer/0/query?')
FIELDS = ('IncidentName,IncidentSize,DiscoveryAcres,PercentContained,FireDiscoveryDateTime,'
          'POOCounty,POOState,FireOutDateTime')

TEXT = 'wf_text'
POINTS = 'https://api.weather.gov/points/%.4f,%.4f'
DIRS = ('', 'N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW')
KMH_TO_MPH = 0.621371
EVENT_HOURS = 6          # how long Fire Activity stays on New Fire / Fire Growing
NEW_WITHIN_HOURS = 48    # a fire first seen now counts as new only if it was discovered this recently
GROW_PERCENT = 25        # grown by this much ...
GROW_ACRES = 100         # ... and by at least this many acres since the last reference point
MAX_PLACES = 5           # the main ZIP code plus zip_code_2 ... zip_code_5
REF_HOURS = 24           # the reference size is renewed after this long


class Rain(udi_interface.Node):
    id = 'rain'
    drivers = [
        {'driver': 'ST', 'value': 0, 'uom': 25, 'name': 'Rain'},
        {'driver': 'GV1', 'value': 0, 'uom': 105, 'name': 'Rain Next 7 Days'},
    ]
    commands = {}


class Weather(udi_interface.Node):
    id = 'weather'
    drivers = [
        {'driver': 'ST', 'value': 0, 'uom': 25, 'name': 'Fire Weather'},
        {'driver': 'GV1', 'value': 0, 'uom': 22, 'name': 'Lowest Humidity'},
        {'driver': 'GV2', 'value': 0, 'uom': 48, 'name': 'Strongest Wind'},
        {'driver': 'GV3', 'value': 0, 'uom': 48, 'name': 'Strongest Gust'},
        {'driver': 'GV4', 'value': 0, 'uom': 25, 'name': 'Wind From'},
        {'driver': 'GV5', 'value': 0, 'uom': 56, 'name': 'Critical Hours'},
    ]
    commands = {}


class Activity(udi_interface.Node):
    id = 'activity'
    drivers = [
        {'driver': 'ST', 'value': 0, 'uom': 25, 'name': 'Fire Activity'},
        {'driver': 'GV1', 'value': 0, 'uom': 56, 'name': 'New Fires 24 Hours'},
        {'driver': 'GV2', 'value': 0, 'uom': 56, 'name': 'Acres Burning'},
        {'driver': 'GV3', 'value': 0, 'uom': 56, 'name': 'Biggest Fire'},
        {'driver': 'GV4', 'value': 0, 'uom': 25, 'name': 'Newest Fire'},
        {'driver': 'GV5', 'value': 0, 'uom': 25, 'name': 'Last Event'},
        {'driver': 'GV6', 'value': 0, 'uom': 56, 'name': 'Contained This Week'},
    ]
    commands = {}


def period_hours(duration):
    m = re.fullmatch(r'P(?:(\d+)D)?(?:T(?:(\d+)H)?)?', duration)
    return max(1, int(m.group(1) or 0) * 24 + int(m.group(2) or 0)) if m else 1


def forecast_inches(periods, today):
    """NWS grid rain periods (millimetres) -> inches falling today and the next 6 days, split by hour."""
    total = 0.0
    for v in periods:
        begin, duration = v['validTime'].split('/')
        hours = period_hours(duration)
        start = kit.stamp(begin)
        for h in range(hours):
            if 0 <= (datetime.date.fromtimestamp(start + h * 3600) - today).days < 7:
                total += float(v['value'] or 0) / hours / 25.4
    return total


def hourly(periods, start, count, scale=1.0):
    """NWS grid periods -> `count` hourly values from `start` (epoch seconds, on the hour); None where unknown."""
    out = [None] * count
    for v in periods:
        if v.get('value') is None:
            continue
        begin, duration = v['validTime'].split('/')
        first = kit.stamp(begin)
        for h in range(period_hours(duration)):
            i = int((first + h * 3600 - start) // 3600)
            if 0 <= i < count:
                out[i] = float(v['value']) * scale
    return out


def danger(humidity, wind):
    """0 Low, 1 Elevated, 2 Critical, 3 Extreme, from humidity (%) and wind or gust (mph)."""
    if humidity is None or wind is None:
        return 0
    if humidity <= 15 and wind >= 25:
        return 3
    if humidity <= 25 and wind >= 20:
        return 2
    if humidity <= 30 and wind >= 15:
        return 1
    return 0


def compass(degrees):
    """1 = North ... 8 = Northwest, for the direction the wind blows from."""
    return int((float(degrees) % 360 + 22.5) // 45) % 8 + 1


def top(a, b):
    vals = [x for x in (a, b) if x is not None]
    return max(vals) if vals else None


def weather_update(ctl, grid, now=None):
    start = int((now or time.time()) // 3600 * 3600)
    props = lambda name: (grid.get(name) or {}).get('values') or []
    rh = hourly(props('relativeHumidity'), start, 48)
    wind = hourly(props('windSpeed'), start, 48, KMH_TO_MPH)
    gust = hourly(props('windGust'), start, 48, KMH_TO_MPH)
    way = hourly(props('windDirection'), start, 48)
    strong = [top(gust[i], wind[i]) for i in range(48)]
    levels = [danger(rh[i], strong[i]) for i in range(48)]
    node = ctl._nodes['weather']
    day = range(24)
    if all(x is None for x in rh[:24]) and all(x is None for x in strong[:24]):
        return
    lows = [rh[i] for i in day if rh[i] is not None]
    winds = [wind[i] for i in day if wind[i] is not None]
    gusts = [strong[i] for i in day if strong[i] is not None]
    node.setDriver('ST', max(levels[:24]))
    node.setDriver('GV1', round(min(lows)) if lows else 0)
    node.setDriver('GV2', round(max(winds)) if winds else 0)
    node.setDriver('GV3', round(max(gusts)) if gusts else 0)
    peak = max((i for i in day if strong[i] is not None), key=lambda i: strong[i], default=None)
    node.setDriver('GV4', compass(way[peak]) if peak is not None and way[peak] is not None else 0)
    node.setDriver('GV5', sum(1 for x in levels if x >= 2))


def grid_for(here):
    props = kit.fetch_json(POINTS % here)['properties']
    return kit.fetch_json(props['forecastGridData'])['properties']


def rain_update(ctl, grid):
    inches = forecast_inches(grid['quantitativePrecipitation']['values'], datetime.date.today())
    node = ctl._nodes['rain']
    node.setDriver('ST', 2 if inches >= 1.5 else (1 if inches >= 0.5 else 0))
    node.setDriver('GV1', round(inches, 2))


class Subject:
    """Fire and smoke alerts."""
    EVENTS = {'Fire Warning': 1, 'Red Flag Warning': 2, 'Fire Weather Watch': 3, 'Extreme Fire Danger': 4,
              'Dense Smoke Advisory': 5}
    STATEMENT = 6
    ORDER = (1, 2, 4, 3, 5, 6)
    WORDS = re.compile(r'\b(wild ?fires?|brush fires?|grass fires?|fire danger|fire weather|fire spread|'
                       r'spread of (any )?fires?|outdoor burning|burn bans?|smoke)\b', re.I)


class Fire(udi_interface.Node):
    id = 'fire'
    drivers = [
        {'driver': 'ST', 'value': 0, 'uom': 25, 'name': 'Fire'},
        {'driver': 'GV1', 'value': 0, 'uom': 116, 'name': 'Miles Away'},
        {'driver': 'GV4', 'value': 0, 'uom': 25, 'name': 'Direction'},
        {'driver': 'GV2', 'value': 0, 'uom': 56, 'name': 'Acres'},
        {'driver': 'GV3', 'value': 0, 'uom': 51, 'name': 'Contained'},
        {'driver': 'GV7', 'value': 0, 'uom': 56, 'name': 'Days Burning'},
        {'driver': 'GV5', 'value': 0, 'uom': 25, 'name': 'Name'},
        {'driver': 'GV6', 'value': 0, 'uom': 25, 'name': 'County'},
    ]
    commands = {}


class Summary(udi_interface.Node):
    id = 'summary'
    drivers = [
        {'driver': 'ST', 'value': 0, 'uom': 25, 'name': 'Wildfires'},
        {'driver': 'GV1', 'value': 0, 'uom': 56, 'name': 'Fires In Range'},
        {'driver': 'GV2', 'value': 0, 'uom': 116, 'name': 'Nearest Fire'},
        {'driver': 'GV3', 'value': 0, 'uom': 25, 'name': 'Direction of Nearest'},
        {'driver': 'GV4', 'value': 100000, 'uom': 10, 'name': 'Days Since Newest Fire'},
    ]
    commands = {}


def setup(ctl):
    kit.start_nodes(ctl, [(Summary, 'summary', 'Fire Summary'), (Activity, 'activity', 'Fire Activity'),
                          (Weather, 'weather', 'Fire Weather'), (Rain, 'rain', 'Rain Next 7 Days')] +
                    [(Fire, 'fire%d' % n, 'Fire %d' % n) for n in (1, 2, 3)] +
                    [(alerts.Alert, 'alert%d' % n, 'Fire Alert %d' % n) for n in (1, 2, 3)])


def query(here, radius):
    lat, lon = here
    return API + urllib.parse.urlencode({
        'where': "IncidentTypeCategory='WF' AND FireOutDateTime IS NULL", 'geometry': '%.4f,%.4f' % (lon, lat),
        'geometryType': 'esriGeometryPoint', 'inSR': 4326, 'distance': '%d' % radius,
        'units': 'esriSRUnit_StatuteMile', 'outSR': 4326, 'outFields': FIELDS, 'f': 'json'})


def direction(a, b):
    """1 = North ... 8 = Northwest, from a to b."""
    lat1, lon1, lat2, lon2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    x = math.sin(lon2 - lon1) * math.cos(lat2)
    y = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(lon2 - lon1)
    return int((math.degrees(math.atan2(x, y)) % 360 + 22.5) // 45) % 8 + 1


def state_of(contained):
    if contained is None:
        return 5
    if contained >= 100:
        return 4
    if contained >= 75:
        return 3
    return 2 if contained > 0 else 1


def fires(data, here, min_acres, now):
    if 'features' not in data:
        raise RuntimeError('fire service error: %s' % str(data.get('error'))[:200])
    out = []
    for f in data['features']:
        a, g = f.get('attributes') or {}, f.get('geometry') or {}
        acres = a.get('IncidentSize') if a.get('IncidentSize') is not None else a.get('DiscoveryAcres')
        acres = float(acres or 0)
        if acres < min_acres or a.get('FireOutDateTime') or g.get('x') is None:
            continue
        spot = (float(g['y']), float(g['x']))
        contained = a.get('PercentContained')
        found = a.get('FireDiscoveryDateTime')
        name = str(a.get('IncidentName') or '').strip().title()
        place = ', '.join(x for x in (str(a.get('POOCounty') or ''), str(a.get('POOState') or '')[-2:]) if x)
        out.append({'ST': state_of(contained), 'GV1': round(kit.miles(here, spot), 1), 'GV4': direction(here, spot),
                    'GV2': int(round(acres)), 'GV3': int(contained or 0),
                    'GV7': max(0, int((now - found / 1000.0) // 86400)) if found else 0,
                    'age_h': (now - found / 1000.0) / 3600.0 if found else 99999.0,
                    'key': '%s|%s' % (name, place), 'name': name, 'place': place})
    return sorted(out, key=lambda x: x['GV1'])


def test_fires(ctl, now):
    """Developer test only: persist/test_fire.json holds one made-up fire with an end time."""
    try:
        with open(os.path.join(ctl.persist_dir, 'test_fire.json')) as f:
            item = json.load(f)
        if item['until'] <= now:
            return []
        item.setdefault('key', '%s|%s' % (item.get('name', ''), item.get('place', '')))
        item.setdefault('age_h', 0.0)
        return [item]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def describe(f):
    bits = [f['name'] or 'Unnamed', f['place'], '%d mi %s' % (round(f['GV1']), DIRS[f['GV4']])]
    return ', '.join(b for b in bits if b)


def activity_update(ctl, node, found, now, tag=''):
    """Fire Activity: New Fire when a fire appears that was not seen before, Fire Growing when one
    grows fast. The state holds for EVENT_HOURS. The first check only learns what is burning."""
    path = os.path.join(ctl.persist_dir, 'seen%s.json' % tag)
    try:
        with open(path) as f:
            book = json.load(f)
    except (OSError, ValueError):
        book = {}
    seen = book.get('seen') or {}
    learned = bool(book.get('learned'))
    kind, when, text = int(book.get('kind', 0)), float(book.get('ts', 0)), str(book.get('text', ''))
    new_fire, grown = None, None
    for f in found:
        old = seen.get(f['key'])
        if old is None:
            if learned and f['age_h'] <= NEW_WITHIN_HOURS and new_fire is None:
                new_fire = f
            seen[f['key']] = {'acres': f['GV2'], 'ref_ts': now, 'ts': now}
            continue
        if f['GV2'] >= old['acres'] * (1 + GROW_PERCENT / 100.0) and f['GV2'] - old['acres'] >= GROW_ACRES:
            if grown is None:
                grown = (f, old['acres'])
            old['acres'], old['ref_ts'] = f['GV2'], now
        elif now - old.get('ref_ts', now) > REF_HOURS * 3600:
            old['acres'], old['ref_ts'] = f['GV2'], now
        old['ts'] = now
    current = set(f['key'] for f in found)
    for k in [k for k, v in seen.items() if k not in current and now - v.get('ts', 0) > 14 * 86400]:
        del seen[k]
    prefix = 'ZIP %s - ' % tag if tag else ''
    event = 0
    if new_fire is not None:
        event, when = 1, now
        text = '%sNew fire - %s, %s acres' % (prefix, describe(new_fire), format(new_fire['GV2'], ','))
    elif grown is not None:
        event, when = 2, now
        text = '%sFire growing - %s, %s to %s acres' % (prefix, describe(grown[0]), format(int(grown[1]), ','),
                                                          format(grown[0]['GV2'], ','))
    if event:
        kind = event
    status = kind if now - when <= EVENT_HOURS * 3600 else 0
    if event and node.getDriver('ST') == status:
        # a second event while one is showing: drop to quiet for a moment so a program sees it again
        node.setDriver('ST', 0)
        time.sleep(2)
    node.setDriver('ST', status)
    fresh = [f for f in found if f['age_h'] <= 24]
    node.setDriver('GV1', len(fresh))
    node.setDriver('GV2', sum(f['GV2'] for f in found))
    node.setDriver('GV3', max([f['GV2'] for f in found] or [0]))
    newest = min(found, key=lambda f: f['age_h']) if found else {}
    wordbook.show(node, 'GV4', TEXT, newest.get('name', ''))
    wordbook.show(node, 'GV5', TEXT, text)
    try:
        with open(path, 'w') as f:
            json.dump({'seen': seen, 'learned': True, 'kind': kind, 'ts': when, 'text': text}, f)
    except OSError as ex:
        LOGGER.warning('Fire list not saved: %s', ex)


def zip_spot(ctl, zip_code, filename):
    path = os.path.join(ctl.persist_dir, filename)
    try:
        with open(path) as f:
            place = json.load(f)
    except (OSError, ValueError):
        place = {}
    if place.get('zip') != zip_code:
        found = kit.fetch_json(kit.ZIP_URL % zip_code)['places'][0]
        place = {'zip': zip_code, 'lat': float(found['latitude']), 'lon': float(found['longitude'])}
        with open(path, 'w') as f:
            json.dump(place, f)
    return (place['lat'], place['lon'])


def extra_places(ctl, params, radius, close, smallest, now):
    """Optional ZIP codes 2 to 5 (zip_code_2 ... zip_code_5): each has its own Fire Summary and Fire Activity."""
    for n in range(2, MAX_PLACES + 1):
        try:
            one_place(ctl, params, n, radius, close, smallest, now)
        except Exception as ex:
            LOGGER.warning('Wildfire Watch ZIP %d: %s', n, ex)


def one_place(ctl, params, n, radius, close, smallest, now):
    zip_n = str(params.get('zip_code_%d' % n) or '').strip()[:5]
    if not re.fullmatch(r'\d{5}', zip_n):
        return
    here = zip_spot(ctl, zip_n, 'location%d.json' % n)
    found = fires(kit.fetch_json(query(here, radius)), here, smallest, now)
    if 'summary%d' % n not in ctl._nodes:
        for cls, address, name in ((Summary, 'summary%d' % n, 'Fire Summary %d' % n),
                                   (Activity, 'activity%d' % n, 'Fire Activity %d' % n)):
            ctl._nodes[address] = cls(ctl.poly, ctl.address, address, name)
            ctl.poly.addNode(ctl._nodes[address])
        time.sleep(3)
    top = ctl._nodes['summary%d' % n]
    top.setDriver('ST', 0 if not found else (2 if found[0]['GV1'] <= close else 1))
    top.setDriver('GV1', len(found))
    top.setDriver('GV2', found[0]['GV1'] if found else 0)
    activity_update(ctl, ctl._nodes['activity%d' % n], found, now, str(n))


def refresh_now(ctl):
    def work(params):
        here, _state = kit.location(ctl, params)
        alerts.update(ctl, Subject, TEXT, here, params)
        radius = kit.number(params.get('radius_miles'), 100, 1, 500)
        close = kit.number(params.get('close_miles'), 20, 1, 500)
        smallest = kit.number(params.get('min_acres'), 10, 0, 1000000)
        now = time.time()
        found = fires(kit.fetch_json(query(here, radius)), here, smallest, now)
        found = test_fires(ctl, now) + found
        for n in (1, 2, 3):
            node = ctl._nodes['fire%d' % n]
            a = found[n - 1] if len(found) >= n else {}
            for d in ('ST', 'GV1', 'GV4', 'GV2', 'GV3', 'GV7'):
                node.setDriver(d, a.get(d, 0))
            wordbook.show(node, 'GV5', 'wf_text', a.get('name', ''))
            wordbook.show(node, 'GV6', 'wf_text', a.get('place', ''))
        top = ctl._nodes['summary']
        top.setDriver('ST', 0 if not found else (2 if found[0]['GV1'] <= close else 1))
        top.setDriver('GV1', len(found))
        top.setDriver('GV2', found[0]['GV1'] if found else 0)
        top.setDriver('GV3', found[0]['GV4'] if found else 0)
        top.setDriver('GV4', int(min(f['age_h'] for f in found) // 24) if found else 100000)
        activity_update(ctl, ctl._nodes['activity'], found, now)
        extra_places(ctl, params, radius, close, smallest, now)
        grid = grid_for(here)
        rain_update(ctl, grid)
        try:
            weather_update(ctl, grid)
        except Exception as ex:
            LOGGER.warning('Wildfire Watch fire weather: %s', ex)
        try:
            import wf_alerts
            wf_alerts.after(ctl, found)
            ctl._nodes['activity'].setDriver('GV6', wf_alerts.week_contained(ctl))
        except Exception as ex:
            LOGGER.warning('Wildfire Watch: extra alerts failed: %s', ex)
    kit.run(ctl, 'Wildfire Watch', work)
