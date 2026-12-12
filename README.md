# Nova Lang – Build für macOS und Linux

Dieses Repository baut den Nova-Editor für:

- **macOS**: `Nova-Lang-arm64.dmg` (Apple Silicon) und `Nova-Lang-x86_64.dmg` (Intel)
- **Linux**: `Nova-Lang-x86_64.AppImage`

Gebaut wird in GitHub Actions. Du brauchst keinen Mac und keinen lokalen Linux-Rechner.

## Einrichtung (einmalig)

1. Auf github.com ein neues Repository anlegen, z. B. `nova-lang`.
2. Den Inhalt dieses Ordners hochladen (Upload-Button oder `git push`).
3. Unter **Actions** prüfen, dass Workflows erlaubt sind.

## Build starten

- **Manuell:** Actions → „Build Nova Lang“ → „Run workflow“. Die Dateien liegen danach unter dem Lauf im Abschnitt „Artifacts“.
- **Als Release (für die Website):** Tag setzen, dann hängt GitHub die Dateien automatisch an ein Release:
  ```bash
  git tag v1.0.0
  git push origin v1.0.0
  ```
  Die Download-Links sehen dann so aus, z. B.
  `https://github.com/DEIN-NAME/nova-lang/releases/latest/download/Nova-Lang-arm64.dmg`
  Diese Links kannst du direkt auf https://nova-lang.base44.app eintragen.

## Hinweise

- **macOS ohne Apple-Zertifikat:** Die App ist nur ad-hoc signiert. Beim ersten Start meldet macOS „nicht verifizierter Entwickler“. Nutzer öffnen sie per Rechtsklick → „Öffnen“. Mit einem Apple Developer Account (99 USD/Jahr) lässt sich das mit Signierung und Notarisierung beheben.
- **Linux:** Datei herunterladen, dann `chmod +x Nova-Lang-x86_64.AppImage` und starten.
- Scripts ausführen: `Nova-Lang-x86_64.AppImage datei.nova` (Linux) bzw. über den Editor mit F5.
- Die Build-Kopie des Editors (`src/nova_editor.py`) unterscheidet sich von deiner Originaldatei an zwei Stellen. Beide betreffen nur die gepackte Version:
  1. Beim Ausführen eines Scripts startet die gepackte App sich selbst mit `--nova-run`, statt nach `nova_lang.exe` zu suchen (das gibt es nur unter Windows).
  2. Die App behandelt `--serve`, damit der Hintergrundprozess nicht versehentlich das Editor-Fenster öffnet.
  Die Windows-Version bleibt davon unberührt. Die Änderungen kannst du in deine Originaldatei übernehmen.

## Lokal testen (mit Python)

```bash
python src/nova_lang.py examples/hello.nova
python src/nova_editor.py
```

## Linux: Installation (AppImage)

Das AppImage enthält Editor und Script-Runner.

1. `Nova-Lang-x86_64.AppImage` herunterladen.
2. Im Terminal einmal installieren:
   ```bash
   chmod +x ~/Downloads/Nova-Lang-x86_64.AppImage
   ~/Downloads/Nova-Lang-x86_64.AppImage --install
   ```
   Danach gibt es einen Menüeintrag, `.nova`-Dateien öffnen sich per Doppelklick im Editor, und im Terminal funktioniert `nova-lang datei.nova`.
3. Deinstallieren mit `Nova-Lang-x86_64.AppImage --uninstall`.

Weitere Befehle:
- `Nova-Lang-x86_64.AppImage --run datei.nova` führt ein Script im Terminal aus.
- `Nova-Lang-x86_64.AppImage datei.nova` öffnet eine Datei im Editor.
