# TV Notify

Lokale Benachrichtigungen von Home Assistant auf Samsung Tizen und Android TV. Gestalte Text, Kamerastandbilder und MJPEG-Livebilder im Designer. Sende die Einblendung an eine Auswahl von Fernsehern oder kopiere die YAML-Aktion in eine Automation. Verknüpfte Media Player helfen, ausgeschaltete Geräte zu überspringen.

![TV Notify in Home Assistant mit zwei simulierten Fernsehern](docs/Designer.png)

## Voraussetzungen

Home Assistant ab 2026.10 und ein passender Empfänger auf jedem TV. Die Integration unterstützt einen bereits eingerichteten Tizen Notifier, die TV-Notify-App für Android und die angepasste Android-App HA Video Toast TV mit Zielfilter. Die Auswahl der bisherigen App setzt voraus, dass sie das Ereignis `ha_tv_toast` abonniert. Die Installation der Integration allein installiert keine TV-Apps.

<!-- ha-marketplace:exclude-start -->

## Installation

[In HACS oder im Marketplace öffnen](https://my.home-assistant.io/redirect/hacs_repository/?owner=NemoN&repository=ha-tv-notify&category=integration)

1. Ab 2026.11 unter **Einstellungen → Marketplace → Über Link hinzufügen** das Repository `NemoN/ha-tv-notify` eintragen. Dazu muss GitHub mit dem Marketplace verbunden sein. Unter 2026.10 in HACS das Repository als benutzerdefinierte Integration hinzufügen.
2. **TV Notify** installieren und Home Assistant bei Aufforderung neu starten. Für eine manuelle Installation den Ordner `custom_components/tv_notify` nach `/config/custom_components/tv_notify` kopieren und neu starten. Bei Updates zuerst die bisherige Version sichern.

<!-- ha-marketplace:exclude-end -->

## Fernseher hinzufügen

1. [Einrichtungsassistent in Home Assistant](https://my.home-assistant.io/redirect/config_flow_start/?domain=tv_notify) oder **Einstellungen → Geräte & Dienste → Integration hinzufügen → TV Notify** öffnen. Jeden TV separat hinzufügen.
2. App auswählen, Anzeigenamen, Zielkennung und Media Player eintragen. In der Zusammenfassung prüfen und speichern. Der Designer erscheint in der Seitenleiste. **Status prüfen** und anschließend eine kurze Textmeldung testen.

Für Samsung die lokale IPv4-Adresse und das Token des Notifiers verwenden. Bei ausgeschaltetem Fernseher **Ohne Verbindung zum TV einrichten** wählen. Samsung nutzt HTTP auf Port 9123. Nur in einem vertrauenswürdigen Netz betreiben. Ein Startskript ist optional und darf nur die App auf dem eingeschalteten Fernseher starten.

Für die Android-App **TV Notify** ein eigenes HA-Konto ohne Administratorrechte wählen. In der App die gleiche Zielkennung, die HA-Adresse und ein Token dieses Kontos eingeben. Einblendungen erlauben. Die bisherige Philips-App meldet keinen Verbindungsstatus zurück.

## Automationen

```yaml
action: tv_notify.send
target:
  entity_id:
    - notify.wohnzimmer
    - notify.schlafzimmer
data:
  title: "Waschmaschine fertig"
  message: "Die Wäsche kann raus."
  slot: waesche
  skip_offline: true
```

Die Beispiel-IDs durch die eigenen Entitäten ersetzen. Mit `tv_notify.dismiss` und demselben `slot` lässt sich die Meldung schließen. `tv_notify.check` prüft die Verbindung ohne Einblendung. Empfang und tatsächliche Sichtbarkeit am Bildschirm sind getrennt zu prüfen. Ausgeschaltete TVs werden nur anhand des verknüpften Media Players erkannt. Es gibt keine nachträgliche Zustellung.

## Pflege

Updates über denselben Installationsweg einspielen. Zur Entfernung zuerst abhängige Automationen anpassen und die Einträge unter Geräte & Dienste entfernen. Dann die Integration im Marketplace oder in HACS deinstallieren. Gespeicherte Designvorlagen bleiben lokal im Browser. Keine Token in Vorlagen oder Fehlermeldungen veröffentlichen.
