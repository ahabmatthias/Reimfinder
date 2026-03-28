## Beads (Issue-Tracking)

Dieses Repo nutzt Beads (`bd`) fuer Issue-Tracking. Regeln:

- **Session-Start:** `bd ready` checken, verfuegbare Arbeit pruefen
- **Geplante Arbeit** (Features, Epics, groessere Refactorings): Immer Bead erstellen bevor Code geschrieben wird
- **Ad-hoc Bugfixes** die in der laufenden Session gefunden UND erledigt werden: Kein Bead noetig, Commit reicht
- **Nicht sofort fixbare Bugs oder Ideen:** Bead erstellen, damit nichts verloren geht
- **Session-Ende:** Offene Arbeit als Bead erfassen, `bd dolt push`
- Bei Arbeit die ueber einen schnellen Fix hinausgeht: Aktiv vorschlagen, Beads zu verwenden

## Session-Ende

Am Ende jeder Session den `/project-status` Skill ausführen.
