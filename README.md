# Wildfire Watch for eisy

NEW in 1.1: Now supports UD Mobile and Alexa direct alerts (requires the [Alexa Devices plugin](https://github.com/macjeff/alexa-devices-eisy)).

![Wildfire Watch](wildfire-watch.png)

Wildfire Watch tells you the moment a new wildfire starts or a nearby fire grows fast, and shows the three closest fires to your actual street address with miles, direction, acres, percent contained, days burning, name and county. It also rates the next 24 hours of fire weather (Low, Elevated, Critical or Extreme), shows the 7-day rain forecast, and brings Red Flag Warnings, fire weather watches and smoke advisories to your eisy. Free. No account and no key.

- Enter your street address so fires are measured from your house, or just a ZIP code
- Fire Summary: No Fires Nearby, Fires Nearby or Fire Very Close, how many fires are in range and the miles to the nearest
- Fire Activity: Quiet, New Fire or Fire Growing (held for 6 hours so your programs can act), new fires in the last 24 hours, acres burning, the biggest fire, the newest fire, and a Last Event line with name, county, miles and direction to drop into a notification
- Fire 1, 2 and 3: the three closest active fires from the National Interagency Fire Center, within the distance you choose
- Fire Weather: Low, Elevated, Critical or Extreme for the next 24 hours from National Weather Service humidity, wind and gusts, with the lowest humidity, strongest wind and gust, the direction the wind blows from, and how many of the next 48 hours are critical
- Rain Next 7 Days: inches forecast, rated Little Or No Rain, Some Rain or Good Soaking
- Three alert nodes for Red Flag Warnings, Fire Weather Watches, fire warnings, extreme fire danger and dense smoke advisories, with headline, what to do, the area and the full text in six detail boxes and on the plugin page; they clear on their own
- Up to FIVE ZIP codes: family, a second home or a cabin. Each extra ZIP gets its own Fire Summary and Fire Activity, with new-fire and growing-fire alerts. Fire weather, rain and the alert nodes follow your first ZIP code
- Checks every 15 minutes, with Update Now and Restart Plugin buttons, and works with Plugin Watch
- Alerts cover your whole county, or only the spot at your address or ZIP code if you choose

How it decides: a fire is New if it was not seen before and was discovered within the last 2 days. A fire is Growing when it gains 25 percent and at least 100 acres in a day. The first check after you install only learns what is already burning, so you do not get a flood of alerts.

Program ideas: if Fire Activity is New Fire, send a notification with Last Event; if Fire Weather is Critical or Extreme, skip burning and sprinklers; if Fire Summary is Fire Very Close, flash the lights.

Good to know: United States only. Very new fires can be missing from the fire data for a while. Wildfire Watch is a convenience, not a safety system: follow official evacuation orders and never rely on it for life safety. A street address is looked up with the free US Census Bureau service, and a ZIP code with the free zippopotam.us service, to find your map position. Data: National Interagency Fire Center and National Weather Service. Not affiliated with either.

FULLY COMPATIBLE WITH NEW EISY PLUGINS.


## Phone alerts (UD Mobile)

Supports direct UD Mobile alerts, with no program to write: a new fire near you, a fire growing, a fire very close, and fire and smoke alerts from the National Weather Service. Off until you turn them on.

1. On your phone, install the UD Mobile app, sign in to this eisy and allow notifications.
2. In this plugin's Configuration, add a custom parameter named `phone_alerts` with the value `yes`, and Save.
3. Optional: to alert one UD Mobile group only, add `alert_group` with the group's name exactly as UD Mobile shows it.
4. Optional: add `alert_skip` with the alerts you do not want, separated by commas: activity, close, alert.
5. Reload the eisy page, open the Wildfire Watch Controller node and press **Send Test Alert**.

## Alexa alerts

Supports Alexa alerts (requires the Alexa Devices plugin): your Echo or speaker group says the same alerts. Off until you turn them on.

1. Install **Alexa Devices**, version 2.1 or newer, from the eisy plugin store, and sign it in to Amazon. Page: https://github.com/macjeff/alexa-devices-eisy Forum: https://forum.universal-devices.com/topic/47873-alexa-devices-21-speaks-for-other-plugins/
2. In this plugin's Configuration, add `alexa_alerts` with the value `yes`, and Save.
3. Choose the Echo or speaker group: `alexa_device` is its number; leave it empty or 0 for All Devices. To find the number of another one: on the Alexa Devices Announcements node use Set Target to pick it, then open http://YOUR-EISY-ADDRESS/rest/nodes/NODE-ADDRESS in a web browser (NODE-ADDRESS is the address shown for that node in the Nodes list, such as n057_say) and sign in with your eisy login. On the line that names your Echo or group, the number after value= is what to type. Do not count places in the list, because numbers can be skipped. Speaker groups work too, so one group can reach many Echos.
4. Optional: `alexa_message` for your own wording, with {what} where the alert goes. Start it with `[announce]` for a chime.
5. Press **Send Test Alert**. The Echo says it within a few seconds.

`alert_skip` applies to both. Alerts are checked once a minute, starting a few minutes after the plugin starts. They are extra notice only.

## Plugin notices

The messages this plugin shows on its own page about a problem (a failed sign-in, a lost connection and the like) can also alert you. Each is a separate setting, off until you add it: add a custom parameter named `Alert on plugin problem to UD Mobile` with the value `yes`, and/or one named `Alert on plugin problem to Alexa` with the value `yes`, then Save. Optional: `notice_group` sends the UD Mobile ones to another group than `alert_group`. Each problem is sent once, when it first appears. Alexa speaks on the Echo or speaker group set in `alexa_device` (empty or 0 is All Devices) and needs the Alexa Devices plugin.

## Changelog

### 1.1.0 - December 27, 2026

- New: direct UD Mobile alerts and Alexa alerts, off until you turn them on
- New: Send Test Alert command on the controller node

1.0.2 - December 27, 2026
- A message on the plugin page asks you to type in your street address and goes away when you do. The address box is now added for people who update.

1.0.1 - December 27, 2026
- New address setting: use your actual street address instead of only a ZIP code.

1.0.0 - December 26, 2026
- First store release.
