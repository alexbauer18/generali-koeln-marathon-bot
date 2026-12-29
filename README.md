# Startplatz-Monitor für den Generali Köln Marathon

Die beiden Skripte prüfen dieselbe offizielle Startplatzbörse. Jedes Skript meldet nur seine eigene Disziplin und verwendet eine eigene Statusdatei:

- `check_halbmarathon.py` → `state_halfmarathon.json`
- `check_marathon.py` → `state_marathon.json`

Der GitHub-Workflow startet beide Prüfungen in getrennten Jobs parallel.

## Dateien in dein GitHub-Repository kopieren

Lege die Dateien so ab:

```text
dein-repository/
├── check_halbmarathon.py
├── check_marathon.py
├── requirements.txt
└── .github/
    └── workflows/
        └── monitor.yml
```

Die Statusdateien werden beim ersten Lauf automatisch angelegt und danach von GitHub Actions in dein Repository zurückgeschrieben.

## WhatsApp-Secrets einrichten

In GitHub unter **Settings → Secrets and variables → Actions** zwei Repository-Secrets anlegen:

- `CALLMEBOT_PHONE`: WhatsApp-Telefonnummer im internationalen Format, zum Beispiel mit Ländervorwahl.
- `CALLMEBOT_API_KEY`: der persönliche CallMeBot-API-Schlüssel.

Die beiden Werte nicht in die Python-Dateien schreiben.

## Verhalten

- Der erste Lauf meldet die aktuell vorhandenen Plätze dieser Disziplin einmalig (in der Nachricht höchstens fünf Platzdetails).
- Danach werden nur neu auftauchende Startnummern gemeldet.
- Wird ein Angebot entfernt, wird es aus dem gespeicherten Stand entfernt. Taucht dieselbe Startnummer später wieder auf, wird sie erneut gemeldet.
- Halbmarathon-Angebote werden nur gemeldet, wenn die Tabellenzeile in der Spalte **Wettbewerb** „Halbmarathon“ enthält.

## GitHub Actions

Die Workflow-Datei muss auf dem Standard-Branch liegen. GitHub startet geplante Workflows mindestens alle fünf Minuten, kann sie bei hoher Auslastung aber verzögern. Über **Actions → Koeln Startplatzboerse Monitor → Run workflow** lässt sich ein Lauf zusätzlich manuell starten.

Wenn ein Lauf fehlschlägt, zuerst im jeweiligen Job die Zeile **Halbmarathon prüfen und WhatsApp senden** oder **Marathon prüfen und WhatsApp senden** öffnen. Dort zeigen die Ausgaben, ob die Tabelle gefunden wurde, wie viele passende Angebote erkannt wurden und ob CallMeBot mit HTTP-Fehler geantwortet hat.
