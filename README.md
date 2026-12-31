# TV Notify

Mit TV Notify schickst du eine Nachricht aus Home Assistant an einen oder mehrere Fernseher. Wähle im Designer die Geräte aus, prüfe die Vorschau und sende die Meldung direkt oder kopiere die YAML-Aktion in eine Automation. Der Designer zeigt pro Ziel, welche Inhalte es unterstützt.

**0.4.0b2 ist eine Vorabversion.** Die neuen Ziele nutzen die eingebauten Integrationen von Home Assistant. LG wurde im webOS-Emulator geprüft, Apple TV mit der HomeKit Bridge und einer Bildvorschau im tvOS-Simulator. Tests an echten Bildschirmen stehen noch aus.

![TV Notify in Home Assistant mit fünf simulierten Zielen](docs/Designer.png)

## Plattformen

| Ziel | Text | Standbild | MJPEG live | Voraussetzung |
|---|:---:|:---:|:---:|---|
| Samsung Tizen | Ja | Ja | Ja | Bereits eingerichteter Tizen Notifier |
| Android TV / Google TV | Ja | Ja | Ja | TV Notify für Android oder die angepasste HA Video Toast TV mit Zielfilter |
| Matter | Ja | – | – | Home Assistant ab 2027.1, Display mit Messages-Cluster und aktivierter Benachrichtigungsentität |
| LG webOS | Ja | – | – | Gekoppelte Integration [LG webOS TV](https://www.home-assistant.io/integrations/webostv/#notifications) |
| Apple TV | Ja | Nach Freigabe | – | Eigene virtuelle Türklingel mit der [HomeKit Bridge](https://www.home-assistant.io/integrations/homekit/) |

TV Notify selbst benötigt Home Assistant ab 2026.10. Die Installation richtet keine TV-Apps oder Drittintegrationen ein. Auf Samsung und Android hängen einzelne Funktionen von der Version der TV-App ab. Die anderen Plattformen legen das Aussehen und die Anzeigedauer selbst fest.

<!-- ha-marketplace:exclude-start -->

## Installation

1. [Repository in HACS oder im Marketplace öffnen](https://my.home-assistant.io/redirect/hacs_repository/?owner=NemoN&repository=ha-tv-notify&category=integration). Alternativ ab Home Assistant 2026.11 unter **Einstellungen → Marketplace → Über Link hinzufügen** das Repository `NemoN/ha-tv-notify` eintragen. Dazu GitHub mit dem Marketplace verbinden. Unter 2026.10 in HACS als benutzerdefinierte Integration hinzufügen.
2. **TV Notify** installieren und Home Assistant bei Aufforderung neu starten. Für Updates zuerst die bisherige Version sichern.
3. Für die Beta unter **Einstellungen → Geräte & Dienste → Marketplace** das Gerät von TV Notify öffnen. Die standardmäßig deaktivierte Entität **Vorabversion** aktivieren und danach den Schalter einschalten. Das Update auf `0.4.0b2` auswählen. [Anleitung zum Marketplace](https://www.home-assistant.io/integrations/marketplace/)

Du kannst auch [die Beta manuell herunterladen](https://github.com/NemoN/ha-tv-notify/releases/tag/0.4.0b2). Aus dem Installationspaket nur `custom_components/tv_notify` nach `/config/custom_components/tv_notify` kopieren und neu starten.

<!-- ha-marketplace:exclude-end -->

## Fernseher hinzufügen

Öffne den [Einrichtungsassistenten](https://my.home-assistant.io/redirect/config_flow_start/?domain=tv_notify) oder **Einstellungen → Geräte & Dienste → Integration hinzufügen → TV Notify**. Gib jedem Ziel einen Namen und eine eindeutige Kennung wie `wohnzimmer`. Prüfe die Zuordnung vor dem Speichern. Bestehende Samsung- und Android-Einträge aus 0.3.0 kannst du weiterverwenden.

### Matter

Wähle die `notify`-Entität des Displays. Unterstützt das Gerät den Befehl `PresentMessagesRequest` im Cluster Messages nicht, gibt es kein passendes Ziel. Titel, Zeilenumbruch und Nachricht teilen sich [256 UTF-8-Bytes](https://github.com/home-assistant/core/blob/2027.1.0b0/homeassistant/components/matter/notify.py). Der Designer zählt mit. Ein zu langer Text wird für Matter abgewiesen. In Home Assistant 2027.1.0b0 ist die Dauer auf 60 Sekunden eingestellt.

### LG webOS

Richte den Fernseher zuerst in **LG webOS TV** ein und bestätige die Kopplung am Gerät. Wähle in TV Notify den zugehörigen Media Player. Die Integration ermittelt die daran gebundene Benachrichtigungsaktion automatisch. Kann sie die Zuordnung nicht bestätigen, bleibt der Versand gesperrt.

Der webOS-TV-3.0-Emulator hat die Meldung über die Benachrichtigungsaktion der LG-Integration sichtbar eingeblendet. Die vollständige Geräteabfrage dieses älteren Emulators scheiterte bei einer Zusatzfunktion mit Fehler 500. Im Test wurde deshalb nur der gekoppelte Benachrichtigungskanal verwendet.

### Apple TV

TV Notify erzeugt für jedes Apple-TV-Ziel eine virtuelle Kamera und ein Türklingelereignis. Die [HomeKit Bridge von Home Assistant](https://www.home-assistant.io/integrations/homekit/) erkennt die Verbindung über das gemeinsame Gerät. Du brauchst keine weitere HACS-Integration und keine App auf dem Apple TV.

1. In TV Notify **Apple TV · HomeKit** wählen. Einen eindeutigen Namen vergeben, zum Beispiel „Heimkino“. Kamerastandbilder sind anfangs ausgeschaltet. Aktiviere sie nur, wenn alle Empfänger der Türklingel diese Bilder sehen dürfen.
2. Unter **Einstellungen → Geräte & Dienste** eine **HomeKit Bridge** hinzufügen. Den Modus **Zubehör** (Accessory) für eine einzelne Kamera wählen. Die Kamera **TV Notify Heimkino** auswählen. Das Türklingelereignis wird automatisch zugeordnet.
3. Den HomeKit-Code aus Home Assistant mit Apple Home koppeln. Den Apple TV im selben Zuhause als [Steuerzentrale einrichten](https://support.apple.com/de-de/102557). Unter **AirPlay und Apple Home → Kameras und Türklingeln** die Hinweise für diese Türklingel auf den gewünschten Apple TVs aktivieren.
4. Eine kurze Textmeldung senden und prüfen, welche Geräte sie anzeigen. Für unterschiedliche Empfängerkreise jeweils ein eigenes Ziel mit eigener Türklingel einrichten. Ein zugeordneter Media Player dient allein zur Standby-Erkennung.

**Sichtbarkeit** hängt von Apple Home ab. Die Meldung wird als Bild der Türklingel übertragen und kann auch auf iPhone, iPad oder Mac erscheinen. Alle Personen mit Zugriff auf diese virtuelle Kamera in Home Assistant können das Bild ebenfalls abrufen. Eine neue Meldung ersetzt das vorherige Bild. Nach 35 Sekunden zeigt die virtuelle Kamera wieder das neutrale Bild. TV Notify speichert die Nachricht dafür nur im Arbeitsspeicher. Apple Home kann eigene Kopien oder Vorschauen behalten.

**Teststand** · Die HomeKit Bridge hat das Klingelsignal veröffentlicht und das Bild geliefert. Eine Test-App hat das Bild im Apple-TV-4K-Simulator unter tvOS 27.3 über eine lokale Testverbindung angezeigt. Die automatische Systemeinblendung über dem laufenden Programm und die Kopplung mit einem echten Apple-Zuhause stehen noch aus.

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
- **Rückmeldung** über `tv_notify.check` löst keine Nachricht aus. Für Matter, LG und Apple TV bedeutet `configured`, dass das Ziel in Home Assistant verfügbar ist. `forwarded` steht für die Übergabe an LG oder Matter, `signalled` für das Klingelereignis. `bridge_required` meldet eine fehlende Zuordnung zur HomeKit Bridge, `missing_target` eine fehlende Entität oder Aktion. Ob der Bildschirm die Meldung tatsächlich zeigt, lässt sich nur am Gerät prüfen.

## Pflege

Updates über denselben Installationsweg einspielen. Zur Entfernung zuerst abhängige Automationen anpassen und die Einträge unter Geräte & Dienste entfernen. Dann die Integration im Marketplace oder in HACS deinstallieren. Gespeicherte Designvorlagen bleiben lokal im Browser. Keine Token in Vorlagen oder Fehlermeldungen veröffentlichen.

Die Integration steht unter der [MIT-Lizenz](LICENSE). Die mitgelieferten Roboto-Schriften für das Benachrichtigungsbild verwenden die [SIL Open Font License](custom_components/tv_notify/fonts/OFL-Roboto.txt).
