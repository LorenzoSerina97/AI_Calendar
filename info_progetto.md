# Specifiche progetto
Voglio sviluppare un'applicazione di produttività AI-driven che integra gestione task, calendario e project management per ottimizzare automaticamente la pianificazione giornaliera in base a priorità, scadenze e disponibilità. Il suo core è un motore AI che auto-schedula task sul calendario, riorganizzandoti dinamicamente per massimizzare l'esecuzione. 

## Core Scheduling AI
L'AI analizza task, progetti, priorità, dipendenze e calendario per schedulare automaticamente il giorno ottimale, bloccando slot temporali specifici e riorganizzando in tempo reale per interruzioni o cambiamenti.
Protegge finestre di focus profundo evitando overload di meeting e prevede ritardi flaggando task a rischio giorni o settimane prima, permettendo riallocazioni immediate.
Per un MVP locale, implementa prima questo: usa un LLM locale (es. Llama) per prioritizzazione e un calendario SQLite per time-blocking dinamico.

## Gestione Task Avanzata
Task supportano durata stimata, chunking (suddivisione in sott-slot), ricorrenze (daily/weekly), label custom, filtri e sorting per priority/dipendenze/blocker.
L'AI genera template progetti da prompt naturali, con stage/milestone che triggerano alert su deadline; task parzialmente completabili aggiornano lo schedule.
Priorità per sviluppo: backend con task model relazionale (PostgreSQL/SQLite) e UI per CRUD, integrato con scheduler AI.

## Project Management
Progetti illimitati con viste list/kanban/board, stage sequenziali, assegnazioni team, dipendenze e workload balancing basato su disponibilità calendario.
Traccia progresso real-time, identifica bottleneck e genera report custom via filtri/grouping (no Gantt nativi ma customizzabili).

## AI Assistenti e Automazioni
Sarà disponibile un'interfaccia con cui generare task e progetti da prompt naturali. Inoltre sarà disponibile un'interfaccia per interagire direttamente con LLM locale, così da rielaborare le informazioni e inserirle nei progetti esistenti.
Opzionale post-MVP: integra LLM locale per prompt-to-task/project generation, evitando cloud dependency.
