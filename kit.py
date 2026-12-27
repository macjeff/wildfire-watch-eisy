"""Shared helpers: web requests, ZIP lookup, the plugin page message, long text."""
import datetime
import json
import math
import os
import re
import threading
import time
import urllib.parse
import urllib.request

import udi_interface

LOGGER = udi_interface.LOGGER
LOCK = threading.RLock()
ZIP_URL = 'https://api.zippopotam.us/us/%s'
ADDRESS_URL = ('https://geocoding.geo.census.gov/geocoder/locations/onelineaddress'
               '?benchmark=Public_AR_Current&format=json&address=%s')
AGENT = 'eisy-plugin'


def fetch(url, timeout=40, agent=AGENT):
    req = urllib.request.Request(url, headers={'User-Agent': agent} if agent else {})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read(20000000).decode('utf-8', 'replace')


def fetch_json(url, agent=AGENT):
    return json.loads(fetch(url, agent=agent))


def miles(a, b):
    lat1, lon1, lat2, lon2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 3958.8 * 2 * math.asin(min(1.0, math.sqrt(h)))


def stamp(text):
    """ISO time -> seconds. A time with no offset is UTC."""
    when = datetime.datetime.fromisoformat(text.replace('Z', '+00:00'))
    if when.tzinfo is None:
        when = when.replace(tzinfo=datetime.timezone.utc)
    return when.timestamp()


def number(value, default, low, high):
    try:
        return min(high, max(low, float(value)))
    except (TypeError, ValueError):
        return default


def find_address(persist_dir, address):
    """Position and state of a street address (US Census), remembered once found."""
    path = os.path.join(persist_dir, 'address.json')
    try:
        with open(path) as f:
            place = json.load(f)
    except (OSError, ValueError):
        place = {}
    if place.get('address') != address:
        reply = fetch_json(ADDRESS_URL % urllib.parse.quote(address))
        matches = reply['result']['addressMatches']
        if not matches:
            return None
        found = matches[0]
        place = {'address': address, 'lat': round(float(found['coordinates']['y']), 4),
                 'lon': round(float(found['coordinates']['x']), 4), 'state': found['addressComponents']['state']}
        os.makedirs(persist_dir, exist_ok=True)
        with open(path, 'w') as f:
            json.dump(place, f)
    return place


def try_address(persist_dir, params):
    """(address, place or None, what went wrong)"""
    address = ' '.join(str(params.get('address') or '').split())
    if not address:
        return address, None, ''
    try:
        place = find_address(persist_dir, address)
        return address, place, '' if place else 'was not found'
    except Exception as ex:
        LOGGER.warning('Address lookup failed: %s', type(ex).__name__)
        return address, None, 'could not be looked up'


def location(ctl, params):
    """((lat, lon), state) from the ZIP code, or from latitude and longitude."""
    lat, lon = str(params.get('latitude') or '').strip(), str(params.get('longitude') or '').strip()
    zip_code = str(params.get('zip_code') or '').strip()[:5]
    place = {}
    ctl._warn = ''
    address, found, why = ('', None, '') if (lat and lon) else try_address(ctl.persist_dir, params)
    if found:
        return (found['lat'], found['lon']), found['state']
    if address:
        if not re.fullmatch(r'\d{5}', zip_code):
            raise ValueError('your address %s; check it or enter a zip_code' % why)
        ctl._warn = 'Your address %s, so the ZIP code is being used. Include street, town and state.' % why
    if re.fullmatch(r'\d{5}', zip_code):
        path = os.path.join(ctl.persist_dir, 'location.json')
        try:
            with open(path) as f:
                place = json.load(f)
        except (OSError, ValueError):
            place = {}
        if place.get('zip') != zip_code:
            found = fetch_json(ZIP_URL % zip_code)['places'][0]
            place = {'zip': zip_code, 'lat': float(found['latitude']), 'lon': float(found['longitude']),
                     'state': found['state abbreviation']}
            with open(path, 'w') as f:
                json.dump(place, f)
    if lat or lon:
        return (float(lat), float(lon)), place.get('state', '')
    if not place:
        raise ValueError('enter your address or 5 digit ZIP code in the settings')
    return (place['lat'], place['lon']), place['state']


def notice(ctl, text):
    ctl._note = text
    import alerts
    alerts.page(ctl)


def mark_poll(ctl):
    """The time of the last good update, which Plugin Watch can read."""
    try:
        with open(os.path.join(ctl.persist_dir, 'last_poll_ok'), 'w') as f:
            f.write(str(int(time.time())))
    except OSError as ex:
        LOGGER.warning('Cannot write last_poll_ok: %s', ex)


def start_nodes(ctl, nodes):
    ctl._note = ''
    ctl._page_shown = None
    ctl._alerts = None
    ctl._last = 0
    ctl._fails = 0
    ctl._nodes = {}
    notice(ctl, '')
    for cls, address, name in nodes:
        ctl._nodes[address] = cls(ctl.poly, ctl.address, address, name)
        ctl.poly.addNode(ctl._nodes[address])
    time.sleep(3)
    ctl._ready = True


def run(ctl, title, work):
    """One update. work(params) raises on failure; the page message waits for 3 failures in a row."""
    if not getattr(ctl, '_ready', False):
        return
    with LOCK:
        ctl._last = time.time()
        params = getattr(ctl, '_params', {}) or {}
        try:
            work(params)
        except ValueError as ex:
            ctl._fails += 1
            ctl.setDriver('ST', 0)
            LOGGER.warning('%s: %s', title, ex)
            notice(ctl, '%s: %s.' % (title, ex))
        except Exception as ex:
            ctl._fails += 1
            LOGGER.warning('%s: %s', title, ex)
            if ctl._fails >= 3:
                ctl.setDriver('ST', 0)
                notice(ctl, '%s cannot read its data. Values may be old.' % title)
        else:
            ctl._fails = 0
            mark_poll(ctl)
            ctl.setDriver('ST', 1)
            notice(ctl, getattr(ctl, '_warn', ''))
