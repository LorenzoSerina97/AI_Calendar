# Motion Similar

Sistema locale di produttività personale con gestione task, progetti e calendario settimanale con auto-scheduling intelligente.

![Screenshot](docs/screenshot.png)

## Funzionalità

- **Gestione Progetti** — Crea e organizza progetti con descrizione e stato
- **Gestione Task** — Priorità (1-5), durata stimata, scadenza, ricorrenza, label, filtri per stato/progetto
- **Calendario Settimanale** — Griglia oraria 08:00-20:00 con navigazione settimanale e indicatore tempo reale
- **Blocchi Manuali** — Clicca su uno slot del calendario per aggiungere impegni (riunioni, pause, etc.)
- **Auto-Scheduling** — Algoritmo deterministico che piazza i task nel calendario ottimizzando per priorità e urgenza
- **AI Decomposition** — Integrazione con [Ollama](https://ollama.ai) per scomporre automaticamente un progetto in task con stime di durata e priorità

## Stack Tecnologico

| Componente | Tecnologia |
|-----------|-----------|
| Backend | Python + FastAPI |
| Database | SQLite (via SQLAlchemy) |
| Frontend | HTML + CSS + JavaScript vanilla |
| AI | Ollama (API OpenAI-compatible) |

Nessuna dipendenza cloud. Tutto gira in locale.

## Quick Start

### Prerequisiti

- Python 3.10+
- (Opzionale) [Ollama](https://ollama.ai) per le funzionalità AI

### Installazione

```bash
git clone https://github.com/YOUR_USERNAME/motion-similar.git
cd motion-similar

python -m venv .venv

# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
```

### Avvio

```bash
python main.py
```

Apri [http://localhost:8000](http://localhost:8000) nel browser.

### Setup AI (opzionale)

```bash
# Installa Ollama da https://ollama.ai
ollama pull gemma3:4b
```

Una volta che Ollama è in esecuzione, il pulsante **🤖 Decomponi con AI** nei progetti sarà attivo.

## Utilizzo

### Creare un progetto
1. Clicca **+** accanto a "Progetti" nella sidebar
2. Inserisci nome e descrizione
3. Salva

### Creare un task
1. Clicca **+** accanto a "Task" nella sidebar
2. Compila: titolo, progetto, priorità (1-5), durata stimata, scadenza
3. Salva

### Auto-Schedule
1. Clicca **⚡ Auto-Schedule** nell'header
2. L'algoritmo piazza tutti i task `da fare` / `in corso` nel calendario della settimana corrente
3. I blocchi auto-generati vengono ricalcolati ad ogni esecuzione (quelli manuali restano intatti)

### Blocchi manuali
- Clicca su uno slot vuoto nel calendario per creare un blocco manuale (riunione, pausa, etc.)
- I blocchi manuali vengono rispettati dall'auto-scheduler

### Decomposizione AI
1. Apri un progetto (clicca sul nome nella sidebar)
2. Clicca **🤖 Decomponi con AI**
3. L'AI analizza la descrizione del progetto e genera task con stime di durata e priorità
4. I task vengono aggiunti automaticamente al progetto

## Come funziona l'Auto-Scheduler

L'algoritmo è **sempre deterministico** (nessuna AI):

1. Raccoglie tutti i task con stato `todo` o `in_progress` e durata stimata > 0
2. Calcola un **priority score** per ciascuno: `priorità × 10 + bonus_urgenza`
   - Il bonus urgenza cresce man mano che la scadenza si avvicina (da 0 a 50 per task scaduti)
3. Ordina i task per score decrescente
4. Per ogni giorno lavorativo (Lun-Ven, 09:00-18:00):
   - Identifica gli slot liberi (rispettando blocchi manuali)
   - Inserisce i task negli slot disponibili (greedy)
   - Se un task supera le 2h, lo suddivide in blocchi multipli

## API REST

Il backend espone una REST API completa:

| Metodo | Endpoint | Descrizione |
|--------|----------|-------------|
| `GET` | `/api/projects` | Lista progetti |
| `POST` | `/api/projects` | Crea progetto |
| `PUT` | `/api/projects/{id}` | Modifica progetto |
| `DELETE` | `/api/projects/{id}` | Elimina progetto |
| `GET` | `/api/tasks` | Lista task (filtri: `project_id`, `status`, `priority`) |
| `POST` | `/api/tasks` | Crea task |
| `PUT` | `/api/tasks/{id}` | Modifica task |
| `DELETE` | `/api/tasks/{id}` | Elimina task |
| `GET` | `/api/calendar?week=YYYY-MM-DD` | Blocchi calendario della settimana |
| `POST` | `/api/calendar/block` | Crea blocco manuale |
| `PUT` | `/api/calendar/block/{id}` | Modifica blocco |
| `DELETE` | `/api/calendar/block/{id}` | Elimina blocco |
| `POST` | `/api/schedule/generate?week=YYYY-MM-DD` | Lancia auto-scheduling |
| `POST` | `/api/ai/decompose-project/{id}` | AI decompone progetto in task |

Documentazione interattiva disponibile su [http://localhost:8000/docs](http://localhost:8000/docs) (Swagger UI).

## Struttura Progetto

```
motion_similar/
├── main.py              # Server FastAPI + endpoint API
├── database.py          # Modelli SQLAlchemy + setup DB
├── schemas.py           # Pydantic schemas (validazione)
├── scheduler.py         # Motore auto-scheduling deterministico
├── ai_assistant.py      # Integrazione Ollama
├── requirements.txt     # Dipendenze Python
└── static/
    ├── index.html       # UI pagina singola
    ├── style.css        # Stili CSS
    └── app.js           # Logica frontend
```

## Configurazione AI

Il modello Ollama predefinito è `gemma3:4b`. Per cambiarlo, modifica la variabile `OLLAMA_MODEL` in [`ai_assistant.py`](ai_assistant.py):

```python
OLLAMA_MODEL = "gemma3:4b"  # Cambia con il modello che preferisci
```

Modelli consigliati: `gemma3:4b`, `llama3.2`, `mistral`, `qwen2.5`.

## Licenza

MIT
