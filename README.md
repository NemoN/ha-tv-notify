# TV Notify

**English** · [Deutsch](README.de.md) · [Release 0.4.1](https://github.com/NemoN/ha-tv-notify/releases/tag/0.4.1)

Send a notification from Home Assistant to one TV or several at once. Preview your message, send it right away, or copy the YAML into an automation. TV Notify supports Samsung Tizen, LG webOS, Android TV, Google TV and displays with Matter Messages.

<!-- ha-marketplace:exclude-start -->

## Quick start

1. **Install TV Notify from HACS or the Marketplace.** Use the first button to add the repository, then install TV Notify. Restart Home Assistant if prompted.

   [![Open NemoN/ha-tv-notify in HACS or the Home Assistant Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=NemoN&repository=ha-tv-notify&category=integration)

2. **Add the integration to Home Assistant.** After installation, use the second button and confirm with **OK**. Choose your TV platform and give the screen a unique receiver ID, such as `living_room`.

   [![Add TV Notify to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=tv_notify)

Need a TV app? The [desktop installer](https://github.com/NemoN/ha-tv-notify/releases/download/0.4.1/TV-Notify-Installer-0.4.1.zip) includes the LG graphics app and the signed Android APK. For text on a paired LG TV, you can skip the app.

<!-- ha-marketplace:exclude-end -->

![TV Notify in Home Assistant showing a preview and four simulated destinations in the German interface](docs/Designer.png)

## Supported devices

| Platform | Text | Snapshot | Live video | What you need |
|---|:---:|:---:|:---:|---|
| Samsung Tizen | Yes | Yes | Yes | Tizen Notifier running on the TV |
| Android TV / Google TV | Yes | Yes | Yes | TV Notify for Android or a version of HA Video Toast TV that filters by target |
| LG webOS · Text | Yes | – | – | A TV paired with [LG webOS TV](https://www.home-assistant.io/integrations/webostv/#notifications) |
| LG webOS · Graphics (experimental) | With icon | Opt-in | – | LG webOS TV and the TV Notify graphics app 0.2.0 |
| Matter | Yes | – | – | Home Assistant 2027.1 or later and a display with the Messages cluster and an enabled notification entity |

TV Notify requires Home Assistant 2026.10 or later. Set up the TV apps and any required device integrations separately. The receiver app determines which features are available on Samsung and Android. LG's built-in notifications and Matter displays control their own appearance and duration.

<!-- ha-marketplace:exclude-start -->

## Installation options

My Home Assistant may ask for your Home Assistant URL the first time you use either button. The first button opens HACS on Home Assistant 2026.10 and the [built-in Marketplace](https://contributors.home-assistant.io/marketplace/guides/catalog/#custom-repositories) from 2026.11 onwards. To add a custom repository in the Marketplace, sign in as a Home Assistant administrator and connect GitHub.

- If the link doesn't open, go to **Settings → Marketplace → Add from link** and enter `https://github.com/NemoN/ha-tv-notify`. In HACS, add the same URL under **Custom repositories** and choose **Integration**.
- To run the [desktop installer](https://github.com/NemoN/ha-tv-notify/releases/download/0.4.1/TV-Notify-Installer-0.4.1.zip), extract the entire ZIP. With Python 3.11 or later, run `python3 -m installer.server` from the extracted folder or `py -3 -m installer.server` on Windows. On macOS you can open **TV Notify starten.command**. Open `dist/TV-Notify-Setup.html` for a preview. The installer and the notification designer use German labels.
- For a manual installation, extract the [Home Assistant ZIP](https://github.com/NemoN/ha-tv-notify/releases/download/0.4.1/TV-Notify-Home-Assistant-0.4.1.zip). Copy the `tv_notify` folder from `custom_components` to `/config/custom_components/` and restart Home Assistant.

<!-- ha-marketplace:exclude-end -->

## Upgrading to 0.4.1

Back up your configuration first. For manual updates, replace the **entire** `custom_components/tv_notify` directory so files from earlier versions don't linger. Leave other integrations in place.

**From 0.3.0** you can upgrade directly. Samsung and both Android receivers keep their entries and entity IDs. LG and Matter entries from the betas keep their IDs too. Existing LG text destinations stay in text mode.

**If you used Apple TV in Beta 2 or 3**, review your automations and links before updating. This release removes Apple TV, including the virtual doorbell and camera. Old entries remain inactive and may show a setup error. In **Settings → Devices & services → TV Notify**, remove only the obsolete entry. Your other TVs stay configured.

## Add a TV

Open **Settings → Devices & services → Add integration → TV Notify**. Set up one destination per screen. Check the name, receiver ID and device before saving. To add another TV, open TV Notify and add another entry.

### Samsung Tizen

Enter the TV's local IPv4 address and the Tizen Notifier token. If the TV is off, choose **Set up without contacting the TV** and check the connection when it's on. The notifier uses HTTP on port 9123. Use it only on a trusted network. An optional launch script should start the notifier only when the TV is already on.

### Android TV and Google TV

1. Install the [signed Android app 0.1.0](https://github.com/NemoN/ha-tv-notify/releases/download/0.4.1/TV-Notify-Android-0.1.0.apk) on Android 8 or later and allow display over other apps (**Einblendungen erlauben**). The package ID is `local.tvnotify.receiver`. [Android licenses](docs/Android-Lizenzen.txt)
2. Choose a dedicated Home Assistant account without administrator rights for the TV. Enter the Home Assistant URL, the same receiver ID and a long-lived access token for that account on the TV.
3. Select **Speichern und starten** (save and start). Check the connection in the designer. Use HTTPS where possible and enter the token directly on the TV. The optional phone setup uses HTTP and is intended for trusted local networks.

If you use the older HA Video Toast TV app, it must listen for `ha_tv_toast` events and filter them by target. It doesn't report its connection status.

### LG webOS

**Text** is the default. Pair your TV with LG webOS TV and select its media player in TV Notify. Messages use the notification action associated with that specific TV. An update leaves existing LG features unchanged.

**Graphics** requires the `de.tvnotify.overlay` app. Each new card replaces the previous one. Choose a corner, accent color and duration in the designer. The `lg_symbol` options are `brand`, `washer` and `door`. Live video and remote confirmation are unavailable on LG.

1. Get `TV-Notify-LG-webOS-0.2.0.ipk` from the [LG package](https://github.com/NemoN/ha-tv-notify/releases/download/0.4.1/TV-Notify-LG-webOS-0.2.0.zip) or the desktop installer. HACS and the Marketplace install only the Home Assistant integration.
2. Install the app using [LG Developer Mode](https://webostv.developer.lge.com/develop/getting-started/developer-mode-app). Check that a test card appears while a video is playing. We tested the app in the webOS TV 3.0 emulator. Check HDMI and streaming apps on your own TV.
3. Enable graphics when you add or reconfigure the LG entry. Camera snapshots require separate permission. TV Notify passes a JPEG preview to the app when it launches. Anyone watching the TV can see it.

If the TV explicitly rejects a launch or the LG command action is missing, TV Notify tries the native text notification once (`lg_fallback`). It skips this fallback for snapshots and ambiguous responses. `lg_ready` means the TV lists the app as installed. `lg_requested` means the TV accepted the launch request. Check the screen to confirm that the card appeared.

#### LG Developer Mode and remaining time

LG Developer Mode expires. Under **Settings → Devices & services → TV Notify → LG entry → Reconfigure**, graphics mode offers two independent options. Weekly requests continue after an update. Online checks are off by default.

| Online checks | Automatic extension | What happens |
|---|---|---|
| Off | Off | Request an extension manually. |
| Off | On | Request an extension at the next suitable opportunity, then weekly. Check the result on the TV. |
| On | Off | Get four entities and a warning below 72 hours. Request extensions manually. |
| On | On | Also request an extension below 168 hours and check whether the expiry time increased. |

**Check remaining time online with LG** requires this TV's Developer Mode session token. Enter it only in the protected field in Home Assistant. The integration sends the token to LG over HTTPS and stores it in the configuration entry. Backups can contain it. Your LG password and CLI passphrase won't work here. Weekly requests work without a token.

![Example dashboard card with four entities and simulated LG session data](docs/LG-Developer-Mode.png)

Compare **Remaining time** with **Remain Session** on the TV. The other entities are **Expiration**, **Last confirmed extension** and **Extension required**. The last confirmed extension stays unknown until TV Notify measures a time increase after its own request.

Home Assistant checks with LG every six hours and counts down locally. You can refresh the reading in the designer even when the TV is in standby. If a check fails, current readings become unavailable and automatic requests pause. The previous confirmation stays on record.

**Automatically extend LG Developer Mode** waits for the TV's home screen or Developer Mode app and checks the foreground app again after 15 seconds. It waits during playback, standby or when it can't identify the app. Developer Mode may open on the TV. With online checks enabled, TV Notify checks the result after one minute and, if needed, again five minutes later.

To add the [dashboard card](docs/LG-Developer-Mode.yaml), select **Edit dashboard → Add card → Manual**. Paste the YAML and replace the four example entity IDs with yours. You can translate the card's German display names.

**Both features are experimental.** The emulator has no active LG developer session. Compare **Remain Session** before and after the first request. If necessary, select **EXTEND** on the TV before the session expires.

### Matter

Select the display's `notify` entity. The device needs to support `PresentMessagesRequest` in the Messages cluster. The title, line break and message share a [256-byte UTF-8 limit](https://github.com/home-assistant/core/blob/2027.1.0b0/homeassistant/components/matter/notify.py). The designer counts the bytes and rejects oversized messages for Matter. Home Assistant 2027.1.0b0 sets the duration to 60 seconds.

## Send your first notification

Open **TV Notify** in the sidebar. Select a TV, click **Status prüfen** (check status) and send a short text with **Senden** (send). The designer flags devices that can't show the selected content. Camera previews use placeholders. **YAML** copies an action for compatible destinations only.

Replace these example entity IDs with the notification entities created by TV Notify.

```yaml
action: tv_notify.send
target:
  entity_id:
    - notify.living_room
    - notify.kitchen
data:
  title: "Laundry"
  message: "The washing machine has finished."
  skip_offline: true
```

Choose one delivery method per screen to avoid duplicates. You can also use `notify.send_message` for plain text.

- TV Notify detects **standby** through the linked media player. On LG, the selected TV provides its own status. With `skip_offline: true`, TV Notify skips targets that are off, unknown or unavailable. It never wakes a TV or queues messages. Other integrations may have their own queues.
- **Display options** include `level`, `position`, `slot`, `duration` and the `tv_notify.dismiss` action for Samsung, Android and LG graphics. Samsung and Android also support `confirm`.
- Use `tv_notify.check` to check **delivery status** without sending a message. For native LG text and Matter, `configured` means the destination is available in Home Assistant. `forwarded` means Home Assistant handed off the message. Check the screen to verify delivery.

## Maintenance

Update using the same installation method. Before uninstalling, adjust dependent automations and remove the entries under **Devices & services**. Then uninstall the integration in the Marketplace or HACS. The browser stores your designer presets locally. Keep tokens out of presets and error reports.

TV Notify is available under the [MIT License](LICENSE).
