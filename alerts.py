"""National Weather Service alerts for one subject, shown on three alert nodes and on the plugin page."""
import html
import json
import os
import time
import urllib.parse

import udi_interface

import kit
import wordbook

LOGGER = udi_interface.LOGGER
POINTS = 'https://api.weather.gov/points/%.4f,%.4f'
POINT_ALERTS = 'https://api.weather.gov/alerts/active?point=%.4f,%.4f'
ZONE_ALERTS = 'https://api.weather.gov/alerts/active?zone=%s'
DETAIL_BOXES = ('GV3', 'GV4', 'GV5', 'GV6', 'GV7', 'GV8')
BOX = 220
MORE = ' ... (more at weather.gov)'


class Alert(udi_interface.Node):
    id = 'alert'
    drivers = [
        {'driver': 'ST', 'value': 0, 'uom': 25, 'name': 'Alert'},
        {'driver': 'GV1', 'value': 0, 'uom': 45, 'name': 'Minutes Left'},
        {'driver': 'GV2', 'value': 0, 'uom': 25, 'name': 'Headline'},
        {'driver': 'GV9', 'value': 0, 'uom': 25, 'name': 'What To Do'},
        {'driver': 'GV10', 'value': 0, 'uom': 25, 'name': 'Area'},
    ] + [{'driver': d, 'value': 0, 'uom': 25, 'name': 'Details %d' % (i + 1)} for i, d in enumerate(DETAIL_BOXES)]
    commands = {}


def kind_of(props, subject):
    """Alert number for this subject, or None. A statement counts only when its words are about the subject."""
    event = str(props.get('event') or '')
    if event in subject.EVENTS:
        return subject.EVENTS[event]
    if event == 'Special Weather Statement':
        words = ' '.join(str(props.get(k) or '') for k in ('headline', 'description', 'instruction'))
        words += ' ' + ' '.join((props.get('parameters') or {}).get('NWSheadline') or [])
        if subject.WORDS.search(words):
            return subject.STATEMENT
    return None


def parse(data, subject, now):
    out = []
    for f in data.get('features') or []:
        props = f.get('properties') or {}
        kind = kind_of(props, subject)
        if kind is None:
            continue
        ends = props.get('ends') or props.get('expires')
        until = kit.stamp(ends) if ends else 0
        if until and until <= now:
            continue
        head = ' '.join((props.get('parameters') or {}).get('NWSheadline') or []) or str(props.get('headline') or '')
        item = {'kind': kind, 'until': until, 'head': head, 'event': str(props.get('event') or 'Alert'),
                'full': [str(props.get(k) or '').strip() for k in ('areaDesc', 'description', 'instruction')]}
        for key, name in (('details', 'description'), ('todo', 'instruction'), ('area', 'areaDesc')):
            item[key] = ' '.join(str(props.get(name) or '').split())
        if all(o['kind'] != kind or o['head'] != head for o in out):
            out.append(item)
    return sorted(out, key=lambda a: subject.ORDER.index(a['kind']))


def pieces(text, count, size=BOX):
    """Long text over several boxes, cut between words."""
    text, out = str(text or '').strip(), []
    while text and len(out) < count:
        if len(text.encode('utf-8')) <= size:
            out.append(text)
            text = ''
            break
        cut = text.rfind(' ', 0, size + 1)
        cut = cut if cut > 0 else size
        out.append(text[:cut])
        text = text[cut:].lstrip()
    if text and out:
        last = out[-1][:size - len(MORE)]
        out[-1] = (last[:last.rfind(' ')] if ' ' in last else last) + MORE
    return out + [''] * (count - len(out))


def show(node, a, editor, now):
    a = a or {}
    node.setDriver('ST', a.get('kind', 0))
    node.setDriver('GV1', min(100000, int((a['until'] - now) // 60)) if a.get('until') else 0)
    wordbook.show(node, 'GV2', editor, a.get('head', ''))
    wordbook.show(node, 'GV9', editor, pieces(a.get('todo'), 1)[0])
    wordbook.show(node, 'GV10', editor, pieces(a.get('area'), 1)[0])
    for driver, text in zip(DETAIL_BOXES, pieces(a.get('details'), len(DETAIL_BOXES))):
        wordbook.show(node, driver, editor, text)


def test_alerts(ctl, now):
    """Developer test only: persist/test_alert.json holds one made-up alert with an end time."""
    try:
        with open(os.path.join(ctl.persist_dir, 'test_alert.json')) as f:
            item = json.load(f)
        return [item] if item['until'] > now else []
    except (OSError, ValueError, KeyError, TypeError):
        return []


def draw(ctl, editor):
    """Drop alerts whose end time has passed, then fill the alert nodes and the plugin page."""
    if ctl._alerts is None:
        return
    now = time.time()
    ctl._alerts = [a for a in ctl._alerts if not a.get('test') and (not a['until'] or a['until'] > now)]
    ctl._alerts = test_alerts(ctl, now) + ctl._alerts
    for n in (1, 2, 3):
        show(ctl._nodes['alert%d' % n], ctl._alerts[n - 1] if len(ctl._alerts) >= n else None, editor, now)
    page(ctl)


def page(ctl):
    """The problem message, then the full text of each alert."""
    wanted = {}
    if getattr(ctl, '_note', ''):
        wanted['msg'] = ctl._note
    params = getattr(ctl, '_params', {}) or {}
    if str(params.get('full_text_on_dashboard', 'yes')).strip().lower() not in ('no', 'false', '0'):
        for i, a in enumerate((getattr(ctl, '_alerts', None) or [])[:3]):
            body = '<br><br>'.join(html.escape(x).replace('\n', '<br>') for x in a['full'] if x)
            wanted['alert%d' % (i + 1)] = '<b>%s</b><br>%s' % (html.escape(a['head'] or a['event']), body)
    if not str((getattr(ctl, '_params', {}) or {}).get('address') or '').strip():
        wanted['address'] = '<b>Wildfire Watch: type in your street address</b><br>Open Configuration, type your street address in <b>address</b> (for example 100 Main St, Springfield, IL) and press Save Changes. This message goes away when you do.'
    if wanted == getattr(ctl, '_page_shown', None):
        return
    ctl._page_shown = wanted
    try:
        ctl.poly.Notices.clear()
        for key, value in wanted.items():
            ctl.poly.Notices[key] = value
    except Exception as ex:
        LOGGER.warning('Notice failed: %s', ex)


def url(here, params):
    """Alerts for the whole county and its zones, or only for the exact spot (area = zip)."""
    if str(params.get('area') or '').strip().lower() in ('zip', 'point'):
        return POINT_ALERTS % here
    props = kit.fetch_json(POINTS % here)['properties']
    zones = sorted({str(props.get(k) or '').rsplit('/', 1)[-1]
                    for k in ('forecastZone', 'county', 'fireWeatherZone')} - {''})
    return ZONE_ALERTS % ','.join(zones) if zones else POINT_ALERTS % here


def update(ctl, subject, editor, here, params):
    """Read and show this subject's alerts. A failure is logged and leaves the old alerts to expire."""
    try:
        ctl._alerts = parse(kit.fetch_json(url(here, params)), subject, time.time())
    except Exception as ex:
        LOGGER.warning('Weather alerts: %s', ex)
    draw(ctl, editor)


def tick(ctl, editor):
    if not getattr(ctl, '_ready', False) or not kit.LOCK.acquire(False):
        return
    try:
        draw(ctl, editor)
    finally:
        kit.LOCK.release()
