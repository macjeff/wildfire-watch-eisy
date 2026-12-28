"""Extra Wildfire Watch alerts. alert_skip names: fire weather, fire contained, fire closer, fire data.
wildfire_group sends them to another UD Mobile group than alert_group. closer_miles turns on fire closer."""
import json
import logging
import os
import threading
import time

LOGGER = logging.getLogger('udi_interface')
DIRS = ('', 'North', 'Northeast', 'East', 'Southeast', 'South', 'Southwest', 'West', 'Northwest')
STALE_HOURS = 24
WEEK = 7 * 86400


def skipped(p, name):
    return name in [x.strip().lower() for x in str(p.get('alert_skip', '')).split(',') if x.strip()]


def settings(ctl):
    import phone_alerts
    return phone_alerts.local(ctl, dict(getattr(ctl, '_params', {}) or {}))


def _tell(ctl, p, title, words):
    import phone_alerts
    import say_alerts
    spoken = say_alerts.say(ctl, p, 'Wildfire Watch', '%s. %s' % (title, words))
    group = str(p.get('wildfire_group', '')).strip() or str(p.get('alert_group', '')).strip()
    sent = phone_alerts.send(ctl, title, words, dict(p, alert_group=group)) if phone_alerts.enabled(p) else False
    return bool(sent or spoken)


def _load(ctl):
    path = os.path.join(ctl.persist_dir, 'wf_alert_state.json')
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return path, json.load(f)
    except Exception:
        return path, {}


def _save(path, state):
    try:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(state, f)
    except OSError as ex:
        LOGGER.warning('Wildfire Watch: could not save alert state: %s', ex)


def _closer(p):
    try:
        v = float(str(p.get('closer_miles', '')).strip())
        return v if v > 0 else None
    except ValueError:
        return None


def week_contained(ctl):
    path, state = _load(ctl)
    now = time.time()
    return sum(1 for t in state.get('done', {}).values() if now - t < WEEK)


def after(ctl, found, now=None):
    """Called after every good check with the fires in range."""
    import phone_alerts
    p = settings(ctl)
    now = now or time.time()
    path, state = _load(ctl)
    before = json.dumps(state, sort_keys=True)
    was_stale = state.get('stale')
    state['ok_at'] = now
    if was_stale:
        state['stale'] = False
        if not skipped(p, 'fire data'):
            _tell(ctl, p, 'Fire data is back', 'Wildfire data is coming in again.')
    open_now, done = state.setdefault('open', []), state.setdefault('done', {})
    seen_open = set(open_now)
    keys = set()
    closer = _closer(p)
    told = state.setdefault('closer', [])
    for f in found:
        keys.add(f['key'])
        if f['GV3'] >= 100:
            if f['key'] in seen_open and f['key'] not in done:
                done[f['key']] = now
                if not skipped(p, 'fire contained'):
                    _tell(ctl, p, 'Fire contained', '%s%s is now fully contained.' % (f['name'] or 'A fire', (' (' + f['place'] + ')') if f['place'] else ''))
        else:
            seen_open.add(f['key'])
        if closer and f['GV1'] <= closer and f['GV3'] < 100 and f['key'] not in told and not skipped(p, 'fire closer'):
            if _tell(ctl, p, 'Fire within %.0f miles' % closer, '%s is %.1f miles away to the %s, %d acres, %d%% contained.' % (
                    f['name'] or 'A fire', f['GV1'], DIRS[min(f['GV4'], 8)], f['GV2'], f['GV3'])):
                told.append(f['key'])
    state['open'] = sorted(k for k in seen_open if k in keys)
    state['done'] = {k: t for k, t in done.items() if now - t < 30 * 86400}
    state['closer'] = [k for k in told if k in keys][-50:]
    # critical fire weather, once per episode
    node = ctl._nodes.get('weather')
    level = phone_alerts._number(node, 'ST') if node is not None else None
    if level is not None and level >= 2:
        if not state.get('fw') and not skipped(p, 'fire weather'):
            hum, wind, gust = (phone_alerts._number(node, d) for d in ('GV1', 'GV2', 'GV3'))
            words = 'Fire weather is %s in the next 24 hours: humidity down to %s%%, wind up to %s mph, gusts to %s mph.' % (
                'extreme' if level >= 3 else 'critical', hum, wind, gust)
            if _tell(ctl, p, 'Critical fire weather', words):
                state['fw'] = now
    elif level is not None:
        state['fw'] = 0
    ctl._wf_last = found
    if json.dumps(state, sort_keys=True) != before:
        _save(path, state)


def _stale_check(ctl):
    p = settings(ctl)
    path, state = _load(ctl)
    if not state.get('ok_at'):
        state['ok_at'] = time.time()
        _save(path, state)
        return
    hours = (time.time() - state['ok_at']) / 3600.0
    if hours >= STALE_HOURS and not state.get('stale') and not skipped(p, 'fire data'):
        if _tell(ctl, p, 'Fire data stopped', 'No new wildfire data for %d hours.' % hours):
            state['stale'] = True
            _save(path, state)


def _run(ctl):
    time.sleep(300)
    while True:
        try:
            _stale_check(ctl)
        except Exception as ex:
            LOGGER.warning('Wildfire Watch data check failed: %s', ex)
        time.sleep(600)


def watch(ctl):
    if not getattr(ctl, '_wf_alert_thread', None):
        ctl._wf_alert_thread = threading.Thread(target=_run, args=(ctl,), daemon=True)
        ctl._wf_alert_thread.start()
