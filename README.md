# TV Notify

Mit TV Notify schickst du eine Nachricht aus Home Assistant an einen oder mehrere Fernseher. Wähle im Designer die Geräte aus, prüfe die Vorschau und sende die Meldung direkt oder kopiere die YAML-Aktion in eine Automation. Der Designer zeigt pro Ziel, welche Inhalte es unterstützt.

**Version 0.4.1** unterstützt Samsung Tizen, LG webOS, Android TV einschließlich Google TV und Displays mit Matter Messages.

![TV Notify in Home Assistant mit vier simulierten Zielen](docs/Designer.png)

## Plattformen

| Ziel | Text | Standbild | Livebild | Voraussetzung |
|---|:---:|:---:|:---:|---|
| Samsung Tizen | Ja | Ja | Ja | Bereits eingerichteter Tizen Notifier |
| Android TV / Google TV | Ja | Ja | Ja | TV Notify für Android oder die angepasste HA Video Toast TV mit Zielfilter |
| LG webOS · Text | Ja | – | – | Gekoppelte Integration [LG webOS TV](https://www.home-assistant.io/integrations/webostv/#notifications) |
| LG webOS · Grafik (experimentell) | Ja, mit Symbol | Nach Freigabe | – | LG webOS TV und die lokale Grafik-App 0.2.0 |
| Matter | Ja | – | – | Home Assistant ab 2027.1, Display mit Messages-Cluster und aktivierter Benachrichtigungsentität |

TV Notify benötigt Home Assistant ab 2026.10. Für die Textanzeige über Matter ist Home Assistant ab 2027.1 erforderlich. Die Installation richtet keine TV-Apps oder weiteren Integrationen ein. Auf Samsung und Android hängen einzelne Funktionen von der TV-App ab. Bei nativem LG-Text und Matter bestimmen die Plattformen Aussehen und Dauer der Meldung.

<!-- ha-marketplace:exclude-start -->

## Installation

Der [Installationsassistent für 0.4.1](https://github.com/NemoN/ha-tv-notify/releases/download/0.4.1/TV-Notify-Installer-0.4.1.zip) enthält die Home-Assistant-ZIP, die LG-App und die signierte Android-APK. Entpacke die ZIP auf dem Computer. Auf dem Mac öffnest du **TV Notify starten.command**. Alternativ startest du im entpackten Hauptordner `python3 -m installer.server` oder unter Windows `py -3 -m installer.server`. Erforderlich ist Python ab 3.11. Für eine Vorschau ohne Installation öffne `dist/TV-Notify-Setup.html`.

### Nur die Integration installieren

1. [Repository in HACS oder im Marketplace öffnen](https://my.home-assistant.io/redirect/hacs_repository/?owner=NemoN&repository=ha-tv-notify&category=integration). Alternativ ab Home Assistant 2026.11 unter **Einstellungen → Marketplace → Über Link hinzufügen** das Repository `NemoN/ha-tv-notify` eintragen. Dazu GitHub mit dem Marketplace verbinden. Unter 2026.10 in HACS als benutzerdefinierte Integration hinzufügen.
2. **TV Notify** installieren und Home Assistant bei Aufforderung neu starten. Für Updates zuerst die bisherige Version sichern.

Für die manuelle Installation die [Home-Assistant-ZIP aus Release 0.4.1](https://github.com/NemoN/ha-tv-notify/releases/download/0.4.1/TV-Notify-Home-Assistant-0.4.1.zip) entpacken. Den enthaltenen Ordner `custom_components/tv_notify` nach `/config/custom_components/tv_notify` kopieren und Home Assistant neu starten.

<!-- ha-marketplace:exclude-end -->

## Umstieg auf 0.4.1

Sichere vor dem Update die bisherige Installation. Ersetze bei der manuellen Installation den **gesamten Ordner** `custom_components/tv_notify` durch den gleichnamigen Ordner aus dem neuen Paket. Beim Kopieren über den vorhandenen Ordner können nicht mehr benötigte Module zurückbleiben. Andere Integrationen bleiben unverändert.

**Von 0.3.0** kannst du direkt auf 0.4.1 aktualisieren. Die Einträge und Entitäts-IDs für Samsung und beide Android-Varianten bleiben bestehen. Auch LG und Matter aus den Vorabversionen behalten ihre IDs. LG-Textziele bleiben im Textmodus.

**Von Beta 2 oder 3 mit Apple TV** solltest du vor dem Update die betroffenen Automationen und Verknüpfungen prüfen. Die Unterstützung für Apple TV einschließlich der virtuellen Türklingel und Kamera entfällt. Alte Einträge bleiben inaktiv und können einen Einrichtungsfehler anzeigen. Entferne unter **Einstellungen → Geräte & Dienste → TV Notify** nur das nicht mehr benötigte Ziel. Die anderen Fernseher bleiben eingerichtet.

## Fernseher hinzufügen

Öffne den [Einrichtungsassistenten](https://my.home-assistant.io/redirect/config_flow_start/?domain=tv_notify) oder **Einstellungen → Geräte & Dienste → Integration hinzufügen → TV Notify**. Gib jedem Ziel einen Namen und eine eindeutige Kennung wie `wohnzimmer`. Prüfe die Zuordnung vor dem Speichern. Bestehende Samsung- und Android-Einträge aus 0.3.0 kannst du weiterverwenden.

### Samsung und Android TV

Für **Samsung** die lokale IPv4-Adresse und das Token des Notifiers verwenden. Bei ausgeschaltetem Fernseher **Ohne Verbindung zum TV einrichten** wählen. Samsung nutzt HTTP auf Port 9123. Nur in einem vertrauenswürdigen Netz betreiben. Ein optionales Startskript darf nur die App auf dem eingeschalteten Fernseher starten.

Die [signierte Android-App 0.1.0](https://github.com/NemoN/ha-tv-notify/releases/download/0.4.1/TV-Notify-Android-0.1.0.apk) benötigt Android 8 oder neuer mit Unterstützung für Einblendungen. Installiere die APK auf dem Fernseher und wähle **Einblendungen erlauben**. Die App hat die Paketkennung `local.tvnotify.receiver`. [Lizenzhinweise zur APK](docs/Android-Lizenzen.txt)

Wähle für den TV ein eigenes Home-Assistant-Konto ohne Administratorrechte. Trage am TV dieselbe Zielkennung, die Home-Assistant-Adresse und ein Token dieses Kontos ein. Verwende möglichst HTTPS und gib das Token direkt am TV ein. Die optionale Smartphone-Einrichtung arbeitet über HTTP und ist für ein vertrauenswürdiges lokales Netz gedacht. Die bisherige Android-App muss `ha_tv_toast` mit Zielfilter abonnieren. Sie meldet keinen Verbindungsstatus zurück.

### LG webOS

**Text** ist die Voreinstellung. Kopple den Fernseher mit „LG webOS TV“ und wähle in TV Notify den zugehörigen Media Player. TV Notify verwendet die an genau diesen Eintrag gebundene Benachrichtigungsaktion. Das Update schaltet auf vorhandenen LG-Zielen keine neuen Funktionen ein.

**Grafik** benötigt die separate App `de.tvnotify.overlay`. Die App zeigt ein Symbol oder ein freigegebenes Standbild. Stelle Ecke, Akzent und Anzeigedauer im Designer ein. Auf dem LG ersetzt eine neue Karte immer die bisherige. Für `lg_symbol` stehen `brand`, `washer` und `door` zur Verfügung. Livevideo und die Bestätigung per Fernbedienung sind auf LG deaktiviert.

HACS und Marketplace installieren nur die Home-Assistant-Integration. Die Datei `TV-Notify-LG-webOS-0.2.0.ipk` liegt im [LG-Paket mit Anleitung](https://github.com/NemoN/ha-tv-notify/releases/download/0.4.1/TV-Notify-LG-webOS-0.2.0.zip) und im Installationsassistenten. Installiere sie über den LG-Entwicklermodus auf dem Fernseher und prüfe eine Testkarte bei laufendem Video. Aktiviere den Grafikmodus anschließend beim Hinzufügen oder Neukonfigurieren des LG-Ziels. Kamera-Standbilder benötigen eine zweite Freigabe. Alle Zuschauer können das Bild sehen. TV Notify übergibt eine JPEG-Vorschau als Startparameter an den Fernseher.

Der [LG Developer Mode](https://webostv.developer.lge.com/develop/getting-started/developer-mode-app) ist zeitlich begrenzt. Der Grafikmodus wurde mit dem webOS-TV-3.0-Emulator erprobt. Die Darstellung auf einem bestimmten Fernseher, über HDMI oder über einer Streaming-App muss separat geprüft werden.

#### Restlaufzeit und Verlängerung in 0.4.1

![Beispielkarte eines simulierten LG-Ziels mit vier Entitäten](docs/LG-Developer-Mode.png)

Die Beispielkarte zeigt simulierte Zeitwerte. Die letzte erfolgreiche Verlängerung bleibt unbekannt, bis TV Notify nach einer eigenen Anfrage eine gestiegene Laufzeit gemessen hat.

Unter **Einstellungen → Geräte & Dienste → TV Notify → LG-Ziel → Neu konfigurieren** kannst du im Grafikmodus zwei unabhängige Optionen einschalten. Eine bestehende wöchentliche Verlängerung läuft nach dem Update weiter. Die Online-Abfrage bleibt zunächst aus.

| Online-Abfrage | Automatische Verlängerung | Verhalten |
|---|---|---|
| Aus | Aus | Nur auf ausdrückliche Anforderung verlängern. |
| Aus | Ein | Beim nächsten geeigneten Zeitpunkt und danach wöchentlich anfragen. Erfolg am TV prüfen. |
| Ein | Aus | Vier Entitäten, Warnung unter 72 Stunden und manuelle Verlängerung. |
| Ein | Ein | Zusätzlich unter 168 Stunden automatisch anfragen und das neue Ablaufdatum prüfen. |

Für **Restlaufzeit online bei LG abfragen** brauchst du das eigene Developer-Mode-Sitzungstoken dieses Fernsehers. Gib es ausschließlich im geschützten Feld von Home Assistant ein. Die Abfrage sendet es per HTTPS an LG. Es wird im Eintrag gespeichert und kann in Backups enthalten sein. Ein LG-Passwort oder die CLI-Passphrase eignet sich dafür nicht. Ohne dieses Token kannst du den Wochenmodus verwenden.

Vergleiche beim Einrichten die angezeigte Zeit mit **Remain Session** am TV. Unter dem LG-Ziel findest du **Restlaufzeit**, **Ablaufdatum**, **Letzte erfolgreiche Verlängerung** und **Verlängerung erforderlich**. Die Abfrage läuft alle sechs Stunden, die Anzeige zählt lokal weiter. Im Designer kannst du den Wert auch im Standby neu abrufen. Eine fehlgeschlagene Abfrage setzt die aktuellen Werte auf „Nicht verfügbar“ und pausiert automatische Anfragen. Die letzte Bestätigung bleibt erhalten.

**LG Developer Mode automatisch verlängern** wartet auf die erkannte Startseite oder die Developer-Mode-App und prüft nach 15 Sekunden erneut den Vordergrund. Bei Standby, Wiedergabe oder unbekannter App wartet TV Notify. Die App kann sich öffnen. Bei freigegebener Online-Abfrage prüft TV Notify nach einer Minute und bei Bedarf fünf Minuten später, ob die Laufzeit gestiegen ist. Ein angenommener App-Start allein reicht für den Erfolgssensor nicht aus.

Die [Dashboard-Vorlage](docs/LG-Developer-Mode.yaml) zeigt alle vier Werte in einer Standardkarte. Wähle **Dashboard bearbeiten → Karte hinzufügen → Manuell**, füge den YAML-Inhalt ein und passe die vier Entitäts-IDs für dein Ziel an.

**Beide Funktionen sind experimentell.** Das SDK hat keine aktive LG-Entwicklersitzung. Vergleiche die Laufzeit vor und nach der ersten Anfrage am TV. Falls nötig, wähle vor Ablauf **EXTEND**.

Bei einem ausdrücklich abgelehnten App-Start oder fehlender LG-Befehlsaktion versucht TV Notify, eine Textmeldung einmal über den nativen Weg zu senden (`lg_fallback`). Bei Standbildern oder unklarer Antwort entfällt dieser zweite Versuch. `lg_ready` bestätigt die Installation laut App-Liste, `lg_requested` die Annahme der Startanfrage. Nur am Bildschirm lässt sich die tatsächliche Anzeige prüfen.

### Matter

Wähle die `notify`-Entität des Displays. Unterstützt das Gerät den Befehl `PresentMessagesRequest` im Cluster Messages nicht, gibt es kein passendes Ziel. Titel, Zeilenumbruch und Nachricht teilen sich [256 UTF-8-Bytes](https://github.com/home-assistant/core/blob/2027.1.0b0/homeassistant/components/matter/notify.py). Der Designer zählt mit. Ein zu langer Text wird für Matter abgewiesen. In Home Assistant 2027.1.0b0 ist die Dauer auf 60 Sekunden eingestellt.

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
- **Darstellung** mit `level`, `position`, `slot`, `duration` und `tv_notify.dismiss` gilt für Samsung, Android und den LG-Grafikmodus. Die Bestätigung mit `confirm` unterstützen Samsung und Android.
- **Rückmeldung** über `tv_notify.check` löst keine Nachricht aus. Für nativen LG-Text und Matter bedeutet `configured`, dass das Ziel in Home Assistant verfügbar ist. `forwarded` bestätigt die Übergabe an die jeweilige Integration. Ob die Meldung sichtbar war, lässt sich nur am Gerät prüfen.

## Pflege

Updates über denselben Installationsweg einspielen. Zur Entfernung zuerst abhängige Automationen anpassen und die Einträge unter Geräte & Dienste entfernen. Dann die Integration im Marketplace oder in HACS deinstallieren. Gespeicherte Designvorlagen bleiben lokal im Browser. Keine Token in Vorlagen oder Fehlermeldungen veröffentlichen.

Die Integration steht unter der [MIT-Lizenz](LICENSE).
