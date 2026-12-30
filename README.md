## Wildfire Watch

NEW in 1.2: Critical fire weather, fire contained, fire closer and fire data alerts, new fields and an optional daily report.

NEW in 1.1: Now supports UD Mobile and Alexa direct alerts (requires the [Alexa Devices plugin](https://github.com/macjeff/alexa-devices-eisy)).

Watches for wildfires near your home and tells you when a new fire starts or one grows, and shows the fire weather and smoke alerts for your area.

**Area covered:** Alerts cover your whole county (**area** = county, the default). To get only alerts for the spot your address or ZIP code points to, set **area** to zip. Fires are the ones within **radius_miles** of your address or ZIP code.

### Set it up
1. Type your street address in **address** (for example 100 Main St, Springfield, IL) and your 5 digit ZIP code in **zip_code**.
2. Press **Save Changes**, then wait a minute.

No account or key is needed.

### What you will see
- **Fire Summary**: No Fires Nearby, Fires Nearby or Fire Very Close, how many fires are in range and the miles to the nearest.
- **Fire Activity**: Quiet, New Fire or Fire Growing. New Fire shows when a fire appears that was not burning before and was found in the last 2 days. Fire Growing shows when a fire grows by a quarter and by at least 100 acres in a day. The state holds for 6 hours so a program can tell you. It also shows the new fires of the last 24 hours, the acres burning, the biggest fire, the newest fire and a Last Event line with name, county, miles and direction, ready to put in a message. The first check after you install only learns what is already burning.
- **Fire Weather**: Low, Elevated, Critical or Extreme for the next 24 hours, worked out from the National Weather Service forecast of humidity, wind and gusts. It shows the lowest humidity, the strongest wind and gust, the direction the wind blows from and how many of the next 48 hours are Critical or worse. Dry air with strong wind is what makes a fire spread.
- **Rain Next 7 Days**: the rain forecast at your home for the next 7 days, today included. Little Or No Rain is under half an inch, Some Rain is up to 1.5 inches, Good Soaking is 1.5 inches or more.
- **Fire 1 to 3**: the three closest fires: how contained, miles, direction, acres, percent contained, days burning, name and county.
- **Fire Alert 1 to 3**: Red Flag Warnings, Fire Weather Watches, fire warnings and dense smoke advisories, with headline, what to do, area and the full text in Details 1 to 6. Special Weather Statements appear only when they are about fire or smoke.

### Buttons on the controller
- **Update Now**: check again right away. It checks by itself every 15 minutes.
- **Restart Plugin**: restarts the plugin if it stops updating.

### If it stops updating
Press **Restart Plugin**. The plugin also writes the time of each good update to persist/last_poll_ok, which a watch plugin can read.

### Make alert programs
- **If** Fire Summary Wildfires is Fire Very Close, **Then** send your notification.
- **If** Fire Activity is New Fire, **Then** send your notification with **Last Event** in the message.
- **If** Fire Activity is Fire Growing, **Then** send your notification with **Last Event** in the message.
- **If** Fire Weather is Critical or Extreme, **Then** send your notification, or skip burning and sprinklers.
- **If** Fire Alert 1 Alert is not No Fire Alert, **Then** send your notification.

### Settings
- **address**: your U.S. street address with town and state. It is used instead of the ZIP code, so results are for your house. Fill in both: the address is used, and the ZIP code is the backup if it is not found. The address is sent to the free US Census Bureau lookup to find the map position, and stays in your plugin settings.
- **zip_code**: your U.S. ZIP code. It is sent once to the free zippopotam.us service to find your map position.
- **latitude**, **longitude**: optional. Fill both to use an exact spot.
- **zip_code_2** to **zip_code_5**: optional extra ZIP codes, for family, a second home or a cabin. Each one adds its own **Fire Summary** and **Fire Activity** (numbered 2 to 5), with new fire and growing fire alerts for that place. Fire weather, rain and the three fire and alert nodes are for the first ZIP code only.
- **radius_miles**: how far to look for fires. Default 100.
- **close_miles**: a fire this near counts as Very Close. Default 20.
- **min_acres**: smaller fires are left out. Default 10.
- **area**: zip shows only alerts for the spot your address or ZIP code points to. county (default) shows alerts anywhere in your county, which includes that spot. both means your spot and the whole county, the same list as county.
- **full_text_on_dashboard**: yes (default) puts the whole text of each alert on the page of this plugin. no leaves the page clear. An alert and its text are removed on their own when the alert ends.

United States only. Data: National Interagency Fire Center and National Weather Service. Very new fires can be missing. Not for life safety decisions: follow official orders.

## Extra alerts and the daily report (new in 1.2)

Each can be turned off by name with **alert_skip**, a comma list such as `fire weather, fire data`. Optional **wildfire_group** sends these extra alerts to another UD Mobile group than alert_group.

- **Critical fire weather** (on): once when Fire Weather turns Critical or Extreme, with the lowest humidity, wind and gusts. alert_skip name: `fire weather`.

- **Fire contained** (on): one message when a fire in range reaches 100 percent contained. alert_skip name: `fire contained`.

- **closer_miles**: add a number such as 10. When a fire that is not contained comes within that many miles you get one message with its direction, acres and containment. Off if empty. This is separate from the older close_miles Fire Very Close alert. alert_skip name: `fire closer`.

- **Fire data stopped** (on): if no wildfire data comes for 24 hours you get one message, and one more when it returns. alert_skip name: `fire data`.

- New fields: **Direction of Nearest** and **Days Since Newest Fire** on Fire Summary, **Contained This Week** on Fire Activity.

- **report_time**: add a time such as 7:00 AM to get one message a day with the fires in range, the nearest fire, fire weather and rain. Optional **report_group** sends it to another UD Mobile group. Press Send Test Alert to send it now.

## Phone alerts (UD Mobile)

Supports direct UD Mobile alerts, with no program to write: a new fire near you, a fire growing, a fire very close, and fire and smoke alerts from the National Weather Service. Off until you turn them on.

1. On your phone, install the UD Mobile app, sign in to this eisy and allow notifications.
2. In this plugin's Configuration, add a custom parameter named `phone_alerts` with the value `yes`, and Save.
3. Optional: to alert one UD Mobile group only, add `alert_group` with the group's name exactly as UD Mobile shows it.
4. Optional: add `alert_skip` with the alerts you do not want, separated by commas: activity, close, alert.
5. Reload the eisy page, open the Wildfire Watch Controller node and press **Send Test Alert**.

## Alexa alerts

Supports Alexa alerts (requires the Alexa Devices plugin): your Echo or speaker group says the same alerts. Off until you turn them on.

1. Install **Alexa Devices**, version 2.2 or newer, from the eisy plugin store, and sign it in to Amazon. Page: https://github.com/macjeff/alexa-devices-eisy Forum: https://forum.universal-devices.com/topic/47873-alexa-devices-21-speaks-for-other-plugins/
2. In this plugin's Configuration, add `alexa_alerts` with the value `yes`, and Save.
3. Choose the Echo or speaker group: which Echo or speaker group speaks. Leave it empty and every Echo speaks. To use one, type its **name** (for example `Kitchen`) or its **number** (for example `5`). Capitals, spaces and apostrophes do not matter: `Jeffs office` finds Jeff's office. Names need Alexa Devices 2.2 or newer. See "Pick which Echo speaks" below for how to find the name and the number.
4. Optional: `alexa_message` for your own wording, with {what} where the alert goes. Start it with `[announce]` for a chime.
5. Press **Send Test Alert**. The Echo says it within a few seconds.

### Pick which Echo speaks

By default every Echo speaks. To use just one:

1. In eisy-ui, open the **Alexa Devices** plugin and click its **Announcements** node.
2. Press **Set Target**. The list shows every Echo and speaker group with its number, like **Kitchen (5)** or **Jeffs office (11)**. Do not choose one; just read it and close the list.
3. Open this plugin's **Configuration** page, add the setting **alexa_device**, and type the name (`Kitchen`) or the number (`5`). Press **Save**.
4. Press **Send Test Alert** on this plugin's controller node and listen. The Echo you picked should speak.

Good to know:
- A name or a number both work. Names are easier to read; numbers are shorter.
- If two Echos have similar names, type the whole name. A name that fits two Echos is refused, and the log says so.
- If the name matches no Echo, nothing is spoken and the log says "no Echo called ...". Check the spelling against the Set Target list.
- Speaker groups work too, so one group can reach many Echos.
- If you ever delete and reinstall Alexa Devices, names keep working, but numbers might change. Check the Set Target list again.
- To pick the Echo for one message only, start `alexa_message` with `[device Kitchen]` or `[device 5]`. Start it with `[announce]` for the announcement chime. You can use both: `[device Kitchen] [announce] Heads up. {what}`.

`alert_skip` applies to both. Alerts are checked once a minute, starting a few minutes after the plugin starts. They are extra notice only.

## Changelog

1.2.1 - December 30, 2026
- The Echo for Alexa alerts can be chosen by its name (for example Kitchen) or its number. The Alexa instructions are rewritten step by step. Names need Alexa Devices 2.2 or newer.

## Plugin notices

The messages this plugin shows on its own page about a problem (a failed sign-in, a lost connection and the like) can also alert you. Each is a separate setting, off until you add it: add a custom parameter named `Alert on plugin problem to UD Mobile` with the value `yes`, and/or one named `Alert on plugin problem to Alexa` with the value `yes`, then Save. Optional: `notice_group` sends the UD Mobile ones to another group than `alert_group`. Each problem is sent once, when it first appears. Alexa speaks on the Echo or speaker group set in `alexa_device` (empty is every Echo) and needs the Alexa Devices plugin.
