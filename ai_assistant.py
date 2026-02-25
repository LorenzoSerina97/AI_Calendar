"""
AI Assistant module for Motion Similar.
Uses Ollama (OpenAI-compatible API) to decompose projects into tasks.
"""

import json
import logging
from typing import List, Optional

from openai import OpenAI
from sqlalchemy.orm import Session

from database import Task, Project

logger = logging.getLogger(__name__)

# Ollama default endpoint (OpenAI-compatible)
OLLAMA_BASE_URL = "http://localhost:11434/v1"
OLLAMA_MODEL = "gemma3:4b"  # Default model, can be changed


def get_ollama_client() -> OpenAI:
    """Create an OpenAI client configured for Ollama."""
    return OpenAI(
        base_url=OLLAMA_BASE_URL,
        api_key="ollama",  # Ollama doesn't need a real API key
    )


DECOMPOSE_PROMPT = """Sei un assistente per la gestione progetti. L'utente ti descrive un progetto e tu devi suddividerlo in task concreti e fattibili.

Per ogni task genera:
- title: titolo breve e chiaro (max 100 caratteri)
- description: descrizione di cosa fare
- estimated_minutes: stima realistica in minuti (minimo 15, massimo 480)
- priority: da 1 (bassa) a 5 (critica)

Rispondi SOLO con un array JSON valido. Nessun altro testo.

Esempio di output:
[
  {{"title": "Configurare ambiente di sviluppo", "description": "Installare dipendenze e configurare il progetto", "estimated_minutes": 60, "priority": 3}},
  {{"title": "Creare modello dati", "description": "Definire schema database e modelli ORM", "estimated_minutes": 120, "priority": 4}}
]

Progetto: {project_name}
Descrizione: {project_description}
"""


def decompose_project(
    db: Session,
    project: Project,
    model: str = None,
) -> List[Task]:
    """
    Use Ollama to decompose a project into tasks.

    Args:
        db: Database session
        project: The project to decompose
        model: Ollama model to use (defaults to OLLAMA_MODEL)

    Returns:
        List of created Task objects
    """
    if model is None:
        model = OLLAMA_MODEL

    client = get_ollama_client()

    prompt = DECOMPOSE_PROMPT.format(
        project_name=project.name,
        project_description=project.description or "Nessuna descrizione fornita.",
    )

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,  # Low temperature for more consistent output
        )

        content = response.choices[0].message.content.strip()

        # Try to extract JSON array from the response
        # Sometimes LLMs wrap the JSON in markdown code blocks
        if "```" in content:
            # Extract content between code fences
            parts = content.split("```")
            for part in parts:
                part = part.strip()
                if part.startswith("json"):
                    part = part[4:].strip()
                if part.startswith("["):
                    content = part
                    break

        tasks_data = json.loads(content)

        if not isinstance(tasks_data, list):
            raise ValueError("La risposta dell'AI non è una lista di task.")

    except json.JSONDecodeError as e:
        logger.error(f"Errore parsing JSON dalla risposta AI: {e}")
        logger.error(f"Risposta raw: {content}")
        raise ValueError(
            f"L'AI non ha generato un JSON valido. Riprova."
        )
    except Exception as e:
        logger.error(f"Errore comunicazione con Ollama: {e}")
        raise ConnectionError(
            f"Impossibile comunicare con Ollama ({OLLAMA_BASE_URL}). "
            f"Assicurati che Ollama sia in esecuzione. Errore: {str(e)}"
        )

    # Create tasks in the database
    created_tasks = []
    for task_data in tasks_data:
        task = Task(
            title=task_data.get("title", "Task senza titolo"),
            description=task_data.get("description", ""),
            project_id=project.id,
            priority=max(1, min(5, task_data.get("priority", 3))),
            estimated_minutes=max(15, min(480, task_data.get("estimated_minutes", 60))),
            status="todo",
        )
        db.add(task)
        created_tasks.append(task)

    db.commit()

    # Refresh to get IDs
    for task in created_tasks:
        db.refresh(task)

    return created_tasks
