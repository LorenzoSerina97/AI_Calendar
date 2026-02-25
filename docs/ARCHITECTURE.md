# Architettura Tecnica

## Overview

Motion Similar è un'applicazione web locale a singola pagina (SPA) con architettura client-server:

```
┌──────────────┐     HTTP/JSON     ┌──────────────────┐     SQL      ┌─────────┐
│   Browser    │ ◄──────────────► │   FastAPI Server  │ ◄──────────► │ SQLite  │
│  (HTML/JS)   │                  │   (Python)        │              │  (.db)  │
└──────────────┘                  └────────┬─────────┘              └─────────┘
                                           │
                                    OpenAI API (local)
                                           │
                                  ┌────────▼─────────┐
                                  │     Ollama        │
                                  │   (LLM locale)    │
                                  └──────────────────┘
```

## Moduli Backend

### `database.py`
Definisce tre modelli SQLAlchemy:
- **Project**: id, name, description, status, created_at
- **Task**: id, title, description, project_id (FK), priority, status, estimated_minutes, due_date, recurrence, labels, created_at
- **CalendarBlock**: id, task_id (FK), title, date, start_time, end_time, is_manual

Le relazioni sono:
- `Project` 1:N `Task` (cascade delete)
- `Task` 1:N `CalendarBlock` (cascade delete)

### `scheduler.py`
Implementa l'algoritmo di auto-scheduling:

**Priority Score = priority × 10 + urgency_bonus**

| Giorni alla scadenza | Urgency Bonus |
|---------------------|---------------|
| Scaduto (≤ 0) | 50 |
| 1 giorno | 40 |
| 2-3 giorni | 30 |
| 4-7 giorni | 20 |
| > 7 giorni | max(0, 15 - giorni) |
| Nessuna scadenza | 0 |

L'algoritmo:
1. Elimina blocchi auto-generati della settimana
2. Calcola lo score per ogni task schedulabile
3. Ordina per score decrescente
4. Riempie gli slot liberi con un approccio greedy
5. Chunka task > 2h in blocchi multipli
6. Ignora slot < 15 minuti

### `ai_assistant.py`
Usa il client OpenAI per comunicare con Ollama (`localhost:11434/v1`).

Il prompt chiede al modello di generare un **array JSON** di task, ciascuno con:
- `title`: titolo breve
- `description`: cosa fare
- `estimated_minutes`: stima realistica (15-480 min)
- `priority`: 1-5

Il modulo gestisce:
- Estrazione JSON da risposte con code fences markdown
- Validazione e clamping dei valori
- Gestione errori di connessione e parsing

### `main.py`
Server FastAPI con:
- 14 endpoint REST (CRUD per projects, tasks, calendar blocks + scheduling + AI)
- Serving di file statici dalla cartella `static/`
- Lifespan handler per inizializzazione DB

### `schemas.py`
Pydantic models per validazione input/output di tutti gli endpoint.

## Frontend

### Struttura UI
- **Header**: logo + pulsante Auto-Schedule
- **Sidebar**: lista progetti (con conteggio task) + lista task (con filtri per progetto e stato)
- **Area centrale**: calendario settimanale con griglia oraria

### Interazione
- Click su progetto/task nella sidebar → modale di modifica
- Click su slot vuoto nel calendario → creazione blocco manuale
- Click su blocco nel calendario → modale di modifica blocco
- Navigazione settimana con frecce ◀ ▶ e pulsante "Oggi"

### Codifica colori blocchi
I blocchi nel calendario sono colorati in base alla priorità del task associato:
- P1 (grigio): bassa priorità
- P2 (blu): normale
- P3 (giallo): media
- P4 (arancione): alta
- P5 (rosso): critica
- Manuali (indaco): blocchi senza task associato

## Flusso Dati

### Creazione task manuale
```
UI Form → POST /api/tasks → DB insert → Reload lista task
```

### Auto-scheduling
```
Pulsante ⚡ → POST /api/schedule/generate?week=...
  → Elimina blocchi auto della settimana
  → Calcola priority scores
  → Greedy slot filling
  → DB insert blocchi
  → Reload calendario
```

### Decomposizione AI
```
Pulsante 🤖 → POST /api/ai/decompose-project/{id}
  → Carica progetto dal DB
  → Prompt → Ollama → JSON
  → Crea task nel DB
  → Reload lista task
  → (L'utente può poi lanciare Auto-Schedule)
```
