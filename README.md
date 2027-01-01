# TV Notify

Mit TV Notify schickst du eine Nachricht aus Home Assistant an einen oder mehrere Fernseher. Wähle im Designer die Geräte aus, prüfe die Vorschau und sende die Meldung direkt oder kopiere die YAML-Aktion in eine Automation. Der Designer zeigt pro Ziel, welche Inhalte es unterstützt.

**Neu in der Vorabversion 0.4.0b3** · Die HomeKit Bridge kann jetzt Livevideo einer Home-Assistant-Kamera für Apple TV bereitstellen. Die Freigabe ist standardmäßig aus. [So richtest du Apple TV ein](#apple-tv).

![TV Notify in Home Assistant mit fünf simulierten Zielen](docs/Designer.png)

## Plattformen

| Ziel | Text | Standbild | Livebild | Voraussetzung |
|---|:---:|:---:|:---:|---|
| Samsung Tizen | Ja | Ja | Ja | Bereits eingerichteter Tizen Notifier |
| Android TV / Google TV | Ja | Ja | Ja | TV Notify für Android oder die angepasste HA Video Toast TV mit Zielfilter |
| Matter | Ja | – | – | Home Assistant ab 2027.1, Display mit Messages-Cluster und aktivierter Benachrichtigungsentität |
| LG webOS | Ja | – | – | Gekoppelte Integration [LG webOS TV](https://www.home-assistant.io/integrations/webostv/#notifications) |
| Apple TV | Ja | Nach Freigabe | Nach eigener Freigabe | Eigene virtuelle Türklingel mit der [HomeKit Bridge](https://www.home-assistant.io/integrations/homekit/) |

TV Notify selbst benötigt Home Assistant ab 2026.10. Die Installation richtet keine TV-Apps oder Drittintegrationen ein. Auf Samsung und Android hängen einzelne Funktionen von der Version der TV-App ab. Die anderen Plattformen legen das Aussehen und die Anzeigedauer selbst fest. Die neuen Ziele wurden mit simulierten Geräten geprüft.

<!-- ha-marketplace:exclude-start -->

## Installation

1. [Repository in HACS oder im Marketplace öffnen](https://my.home-assistant.io/redirect/hacs_repository/?owner=NemoN&repository=ha-tv-notify&category=integration). Alternativ ab Home Assistant 2026.11 unter **Einstellungen → Marketplace → Über Link hinzufügen** das Repository `NemoN/ha-tv-notify` eintragen. Dazu GitHub mit dem Marketplace verbinden. Unter 2026.10 in HACS als benutzerdefinierte Integration hinzufügen.
2. **TV Notify** installieren und Home Assistant bei Aufforderung neu starten. Für Updates zuerst die bisherige Version sichern.
3. Für die Beta unter **Einstellungen → Geräte & Dienste → Marketplace** das Gerät von TV Notify öffnen. Die standardmäßig deaktivierte Entität **Vorabversion** aktivieren und danach den Schalter einschalten. Das Update auf `0.4.0b3` auswählen. [Anleitung zum Marketplace](https://www.home-assistant.io/integrations/marketplace/)

Du kannst auch [die Beta manuell herunterladen](https://github.com/NemoN/ha-tv-notify/releases/tag/0.4.0b3). Aus dem Installationspaket nur `custom_components/tv_notify` nach `/config/custom_components/tv_notify` kopieren und neu starten.

<!-- ha-marketplace:exclude-end -->

## Fernseher hinzufügen

Öffne den [Einrichtungsassistenten](https://my.home-assistant.io/redirect/config_flow_start/?domain=tv_notify) oder **Einstellungen → Geräte & Dienste → Integration hinzufügen → TV Notify**. Gib jedem Ziel einen Namen und eine eindeutige Kennung wie `wohnzimmer`. Prüfe die Zuordnung vor dem Speichern. Bestehende Samsung- und Android-Einträge aus 0.3.0 kannst du weiterverwenden.

### Matter

Wähle die `notify`-Entität des Displays. Unterstützt das Gerät den Befehl `PresentMessagesRequest` im Cluster Messages nicht, gibt es kein passendes Ziel. Titel, Zeilenumbruch und Nachricht teilen sich [256 UTF-8-Bytes](https://github.com/home-assistant/core/blob/2027.1.0b0/homeassistant/components/matter/notify.py). Der Designer zählt mit. Ein zu langer Text wird für Matter abgewiesen. In Home Assistant 2027.1.0b0 ist die Dauer auf 60 Sekunden eingestellt.

### LG webOS

Richte den Fernseher zuerst in **LG webOS TV** ein und bestätige die Kopplung am Gerät. Wähle in TV Notify den zugehörigen Media Player. Die Integration ermittelt die daran gebundene Benachrichtigungsaktion automatisch. Kann sie die Zuordnung nicht bestätigen, bleibt der Versand gesperrt.

**Teststand** · Der webOS-TV-3.0-Emulator meldete beim Abfragen seiner externen Eingänge den Fehler 500. Mit einer lokalen Korrektur für diesen fehlenden Dienst gelangen die vollständige Kopplung, die Anzeige und die erneute Anzeige nach dem Neuladen. Die Korrektur für den Emulator ist separat vom HACS-Paket.

### Apple TV

TV Notify legt pro Ziel eine virtuelle Kamera und ein Türklingelereignis an. Über die [HomeKit Bridge](https://www.home-assistant.io/integrations/homekit/#doorbell-button-notifications) lässt sich die aktuelle Meldung als Bild und als Video abrufen. Dafür brauchst du keine zusätzliche HACS-Integration oder TV-App.

1. Wähle **Apple TV · HomeKit** und vergib einen Namen, etwa „Heimkino“. Lass zunächst beide Kamerafreigaben ausgeschaltet. Ein verknüpfter Media Player dient der Standby-Erkennung.
2. Füge in **Einstellungen → Geräte & Dienste** eine **HomeKit Bridge** hinzu. Wähle den Modus **Zubehör** (Accessory) für eine einzelne Kamera und nur **TV Notify Heimkino**. Die Bridge ordnet die Türklingel selbst zu.
3. Kopple das Zubehör mit dem HomeKit-Code aus Home Assistant in Apple Home. Richte den Apple TV im selben Zuhause als [Steuerzentrale](https://support.apple.com/de-de/102557) ein. Aktiviere die Türklingel unter **Einstellungen → AirPlay und Apple Home → [Mitteilungen](https://support.apple.com/de-de/guide/tv/atvb0342111f/tvos)**.
4. Sende einen kurzen Text und prüfe, welche Geräte ihn anzeigen. Für unterschiedliche Empfängerkreise kannst du eigene Ziele mit jeweils einer Türklingel anlegen.

**Livebild aktivieren** · Öffne nach dem Update unter **Einstellungen → Geräte & Dienste → TV Notify** das Menü **⋮** deines Apple-TV-Eintrags. Wähle **Neu konfigurieren**, aktiviere **Kamera-Livebilder … erlauben** und prüfe die Zusammenfassung vor dem Speichern. Die Freigabe für Standbilder ist unabhängig davon. Eine frühere Standbildfreigabe erlaubt kein Livevideo.

**Wer sieht die Bilder?** Alle Empfänger dieser Türklingel können mitsehen, auch auf iPhone, iPad oder Mac. Wer in Home Assistant die virtuelle Kamera sehen darf, kann während der Übertragung ebenfalls das aktuelle Bild abrufen. Das gilt auch bei alleiniger Livebildfreigabe. Apple Home kann eigene Kopien und Vorschaubilder speichern.

Wähle im Designer **Livebild**, eine Kamera und das Ziel. Oder verwende eine Aktion mit deinen eigenen Entitäts-IDs.

```yaml
action: tv_notify.send
target:
  entity_id: notify.heimkino
data:
  kind: live
  camera: camera.haustuer
  title: "An der Haustür"
  duration: 12
  skip_offline: true
```

- **Dauer und Ton** · Der Stream zeigt das Kamerabild mit Titel, ohne Ton. Die Übertragung dauert standardmäßig 8 Sekunden und endet spätestens nach 35 Sekunden. Die sichtbare Dauer der Mitteilung bestimmt Apple Home. Text und freigegebene Standbilder bleiben 35 Sekunden abrufbar.
- **Ablauf** · TV Notify klingelt erst, wenn das erste Bild bereitsteht. Eine neue Meldung ersetzt die vorherige. Bei Standby des verknüpften Players oder nach Ablauf endet das Livebild. Die virtuelle Kamera zeigt dann wieder das neutrale Bild. TV Notify hält die Bilder nur im Arbeitsspeicher.
- **Videoquelle** · Verwende eine Home-Assistant-Kamera mit MJPEG oder einem von FFmpeg lesbaren RTSP- oder HTTP-Videostream. Eine reine Standbildkamera reicht für Livevideo nicht aus. Die HomeKit Bridge benötigt FFmpeg mit H.264 und SRTP. Lass die Videoquelle der Bridge auf Automatik und verwende den Standardencoder `libx264`. Eine fest eingetragene `stream_source` umgeht TV Notify. `video_codec: copy` passt nicht zur MJPEG-Quelle.

**Teststand** · Die HomeKit Bridge übertrug Text und bewegte Bilder einer simulierten Kamera als H.264-Video. Eine Test-App unter tvOS 27.3 spielte den Stream über eine lokale Testverbindung ab. Die native Anzeige über anderen Apps auf einem mit Apple Home gekoppelten Apple TV ist noch offen.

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
- **Darstellung** mit `level`, `position`, `slot`, `confirm` und Schließen per `tv_notify.dismiss` ist den Samsung- und Android-Empfängern vorbehalten. Dort regelt `duration` die Anzeigedauer. Bei Apple TV begrenzt das Feld die Liveübertragung. Direkte Aufrufe mit inkompatiblen Kamerainhalten, Bestätigung oder Schließen melden einen Fehler. `skip_offline` unterdrückt diese Fehler nicht.
- **Rückmeldung** über `tv_notify.check` löst keine Nachricht aus. Für Matter, LG und Apple TV bedeutet `configured`, dass das Ziel in Home Assistant verfügbar ist. `forwarded` steht für die Übergabe an LG oder Matter, `signalled` für das Klingelereignis. `bridge_required` meldet eine fehlende Zuordnung zur HomeKit Bridge, `missing_target` eine fehlende Entität oder Aktion. Ob der Bildschirm die Meldung tatsächlich zeigt, lässt sich nur am Gerät prüfen.

## Pflege

Updates über denselben Installationsweg einspielen. Zur Entfernung zuerst abhängige Automationen anpassen und die Einträge unter Geräte & Dienste entfernen. Dann die Integration im Marketplace oder in HACS deinstallieren. Gespeicherte Designvorlagen bleiben lokal im Browser. Keine Token in Vorlagen oder Fehlermeldungen veröffentlichen.

Die Integration steht unter der [MIT-Lizenz](LICENSE). Die mitgelieferten Roboto-Schriften für das Benachrichtigungsbild verwenden die [SIL Open Font License](custom_components/tv_notify/fonts/OFL-Roboto.txt).
