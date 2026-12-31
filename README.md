# TV Notify

Mit TV Notify schickst du eine Nachricht aus Home Assistant an einen oder mehrere Fernseher. Wähle im Designer die Geräte aus, prüfe die Vorschau und sende die Meldung direkt oder kopiere die YAML-Aktion in eine Automation. Der Designer zeigt pro Ziel, welche Inhalte es unterstützt.

**0.4.0b1 ist eine Vorabversion.** Die neuen Wege für Matter, LG webOS und Apple TV wurden in isolierten Home-Assistant-Instanzen mit simulierten Geräten geprüft. Tests an echten Bildschirmen stehen noch aus.

![TV Notify in Home Assistant mit fünf simulierten Zielen](docs/Designer.png)

## Plattformen

| Ziel | Text | Standbild | MJPEG live | Voraussetzung |
|---|:---:|:---:|:---:|---|
| Samsung Tizen | Ja | Ja | Ja | Bereits eingerichteter Tizen Notifier |
| Android TV / Google TV | Ja | Ja | Ja | TV Notify für Android oder die angepasste HA Video Toast TV mit Zielfilter |
| Matter | Ja | – | – | Home Assistant ab 2027.1, Display mit Messages-Cluster und aktivierter Benachrichtigungsentität |
| LG webOS | Ja | – | – | Gekoppelte Integration [LG webOS TV](https://www.home-assistant.io/integrations/webostv/#notifications) |
| Apple TV | Ja | Bei Einzelzuordnung | – | Home Assistant ab 2026.12, [HA2ATV Notifications](https://github.com/nomi-digital/ha2atv-notifications) und HomeKit Bridge |

TV Notify selbst benötigt Home Assistant ab 2026.10. Die Installation richtet keine TV-Apps oder Drittintegrationen ein. Auf Samsung und Android hängen einzelne Funktionen von der Version der TV-App ab. Die anderen Plattformen legen das Aussehen und die Anzeigedauer selbst fest.

<!-- ha-marketplace:exclude-start -->

## Installation

1. [Repository in HACS oder im Marketplace öffnen](https://my.home-assistant.io/redirect/hacs_repository/?owner=NemoN&repository=ha-tv-notify&category=integration). Alternativ ab Home Assistant 2026.11 unter **Einstellungen → Marketplace → Über Link hinzufügen** das Repository `NemoN/ha-tv-notify` eintragen. Dazu GitHub mit dem Marketplace verbinden. Unter 2026.10 in HACS als benutzerdefinierte Integration hinzufügen.
2. **TV Notify** installieren und Home Assistant bei Aufforderung neu starten. Für Updates zuerst die bisherige Version sichern.
3. Für die Beta unter **Einstellungen → Geräte & Dienste → Marketplace** das Gerät von TV Notify öffnen. Die standardmäßig deaktivierte Entität **Vorabversion** aktivieren und danach den Schalter einschalten. Das Update auf `0.4.0b1` auswählen. [Anleitung zum Marketplace](https://www.home-assistant.io/integrations/marketplace/)

Du kannst auch [die Beta manuell herunterladen](https://github.com/NemoN/ha-tv-notify/releases/tag/0.4.0b1). Aus dem Installationspaket nur `custom_components/tv_notify` nach `/config/custom_components/tv_notify` kopieren und neu starten.

<!-- ha-marketplace:exclude-end -->

## Fernseher hinzufügen

Öffne den [Einrichtungsassistenten](https://my.home-assistant.io/redirect/config_flow_start/?domain=tv_notify) oder **Einstellungen → Geräte & Dienste → Integration hinzufügen → TV Notify**. Gib jedem Ziel einen Namen und eine eindeutige Kennung wie `wohnzimmer`. Prüfe die Zuordnung vor dem Speichern. Bestehende Samsung- und Android-Einträge aus 0.3.0 kannst du weiterverwenden.

### Matter

Wähle die `notify`-Entität des Displays. Unterstützt das Gerät den Befehl `PresentMessagesRequest` im Cluster Messages nicht, gibt es kein passendes Ziel. Titel, Zeilenumbruch und Nachricht teilen sich [256 UTF-8-Bytes](https://github.com/home-assistant/core/blob/2027.1.0b0/homeassistant/components/matter/notify.py). Der Designer zählt mit. Ein zu langer Text wird für Matter abgewiesen. In Home Assistant 2027.1.0b0 ist die Dauer auf 60 Sekunden eingestellt.

### LG webOS

Richte den Fernseher zuerst in **LG webOS TV** ein und bestätige die Kopplung am Gerät. Wähle in TV Notify den zugehörigen Media Player. Die Integration ermittelt die daran gebundene Benachrichtigungsaktion automatisch. Kann sie die Zuordnung nicht bestätigen, bleibt der Versand gesperrt.

### Apple TV

Richte **HA2ATV Notifications** ein. Kopple die virtuelle Türklingel über die HomeKit Bridge mit Apple Home und aktiviere die Türklingelhinweise am Apple TV. Er muss als Steuerzentrale im selben Zuhause eingerichtet sein. Die Apple-TV-Integration allein bietet diese Einblendungen nicht. tvOS zeigt die Nachricht als Bild mit einem Türklingelhinweis an.

Wähle die `notify`-Entität der gewünschten Türklingel. Die gemeinsame Türklingel kann Text auf mehreren Apple TVs anzeigen. Ein optionaler Media Player prüft allein den Einschaltzustand. Für ein Standbild benötigst du eine eigene Türklingel für genau einen Apple TV und die gezielte Aktion `ha2atv_notifications.send` wie in HA2ATV 1.3.0. TV Notify übergibt die Kamera-Entität und die Geräte-ID. Es gibt keinen Rückfall auf die gemeinsame Türklingel.

Prüfe vor der ersten Kamerameldung mit einem unkritischen Testbild, welche Geräte Hinweise erhalten. Apple Home kann sie auch auf iPhone, iPad und Mac anzeigen. Prüfe zusätzlich, welche Home-Assistant-Meldungen HA2ATV selbstständig weiterleitet.

### Samsung und Android TV

Für **Samsung** die lokale IPv4-Adresse und das Token des Notifiers verwenden. Bei ausgeschaltetem Fernseher **Ohne Verbindung zum TV einrichten** wählen. Samsung nutzt HTTP auf Port 9123. Nur in einem vertrauenswürdigen Netz betreiben. Ein optionales Startskript darf nur die App auf dem eingeschalteten Fernseher starten.

Für die **Android-App TV Notify** ein eigenes HA-Konto ohne Administratorrechte wählen. In der App dieselbe Zielkennung, die HA-Adresse und ein Token dieses Kontos eintragen. Einblendungen erlauben. Die bisherige Android-App muss `ha_tv_toast` mit Zielfilter abonnieren. Sie meldet keinen Verbindungsstatus zurück.

## Designer und Automationen

In der Seitenleiste **TV Notify** öffnen, mit **Status prüfen** beginnen und eine kurze Textmeldung testen. Wählst du zum Beispiel ein Livebild für alle Geräte, benennt der Designer die ausgelassenen Ziele. In der Vorschau sind Kameras Platzhalter. **YAML** übernimmt nur Ziele, die den gewählten Inhalt unterstützen.

```yaml
action: tv_notify.send
target:
  entity_id:
    - notify.wohnzimmer
    - notify.kueche
data:
  title: "Waschmaschine fertig"
  message: "Die Wäsche kann raus."
  skip_offline: true
```

Ersetze die Beispiel-IDs durch die von **TV Notify** angelegten Entitäten. Wähle pro Bildschirm nur einen Versandweg, damit die Meldung einmal erscheint. Für einfachen Text funktioniert auch `notify.send_message`.

- **Standby** erkennt TV Notify über den verknüpften Media Player. Bei LG dient der ausgewählte Fernseher direkt als Statusquelle. Mit `skip_offline: true` überspringt TV Notify ausgeschaltete, unbekannte oder nicht verfügbare Ziele. TV Notify sendet keinen Einschaltbefehl und speichert keine ausstehenden Nachrichten. Nachgelagerte Integrationen können eigene Warteschlangen haben.
- **Darstellung** mit `level`, `position`, `duration`, `slot`, `confirm` und Schließen per `tv_notify.dismiss` ist den Samsung- und Android-Empfängern vorbehalten. Direkte Aufrufe mit inkompatiblen Kamerainhalten, Bestätigung oder Schließen melden einen Fehler. `skip_offline` unterdrückt diese Fehler nicht.
- **Rückmeldung** über `tv_notify.check` löst keine Nachricht aus. Für Matter, LG und Apple TV bedeutet `configured`, dass das Ziel in Home Assistant verfügbar ist. `forwarded` bestätigt die Übergabe, `missing_target` meldet eine fehlende Entität oder Aktion. Ob der Bildschirm die Meldung tatsächlich zeigt, lässt sich nur am Gerät prüfen.

## Pflege

Updates über denselben Installationsweg einspielen. Zur Entfernung zuerst abhängige Automationen anpassen und die Einträge unter Geräte & Dienste entfernen. Dann die Integration im Marketplace oder in HACS deinstallieren. Gespeicherte Designvorlagen bleiben lokal im Browser. Keine Token in Vorlagen oder Fehlermeldungen veröffentlichen.
