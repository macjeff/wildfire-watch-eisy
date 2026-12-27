"""Which node values send a phone or Alexa alert."""
TITLE = 'Wildfire Watch'
QUIET = ('activity:', 'alert:')
TEXT = {'activity:': 'GV5', 'alert:': 'GV2'}
# (nodedef, driver, label, bad values or 'count' or 'new', words, good values)
RULES = [
    ('activity', 'ST', 'activity:', {1, 2}, {1: 'new fire', 2: 'fire growing'}, (0,)),
    ('summary', 'ST', 'close:', {2}, {2: 'a fire is very close'}, (0, 1)),
    ('alert', 'ST', 'alert:', set(range(1, 7)), {1: 'Fire Warning', 2: 'Red Flag Warning', 3: 'Fire Weather Watch', 4: 'extreme fire danger', 5: 'Dense Smoke Advisory', 6: 'special weather statement'}, (0,)),
]
