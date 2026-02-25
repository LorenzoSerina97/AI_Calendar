/**
 * Motion Similar — Frontend Application
 * Vanilla JavaScript for task/project management and weekly calendar.
 */

// --- State ---
let state = {
    projects: [],
    tasks: [],
    calendarBlocks: [],
    currentWeekStart: getMonday(new Date()),
};

// --- Helpers ---

function getMonday(d) {
    const date = new Date(d);
    const day = date.getDay();
    const diff = date.getDate() - day + (day === 0 ? -6 : 1);
    date.setDate(diff);
    date.setHours(0, 0, 0, 0);
    return date;
}

function formatDate(d) {
    const year = d.getFullYear();
    const month = String(d.getMonth() + 1).padStart(2, '0');
    const day = String(d.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
}

function formatDateShort(d) {
    const days = ['Dom', 'Lun', 'Mar', 'Mer', 'Gio', 'Ven', 'Sab'];
    return `${days[d.getDay()]} ${d.getDate()}/${d.getMonth() + 1}`;
}

function formatMonthYear(d) {
    const months = ['Gennaio', 'Febbraio', 'Marzo', 'Aprile', 'Maggio', 'Giugno',
        'Luglio', 'Agosto', 'Settembre', 'Ottobre', 'Novembre', 'Dicembre'];
    return `${months[d.getMonth()]} ${d.getFullYear()}`;
}

function timeToMinutes(timeStr) {
    const [h, m] = timeStr.split(':').map(Number);
    return h * 60 + m;
}

function priorityColor(p) {
    return `p${p}`;
}

const HOUR_START = 8;
const HOUR_END = 20;
const HOUR_HEIGHT = 60; // px, matches CSS --hour-h

// --- API ---

async function api(path, options = {}) {
    const resp = await fetch(path, {
        headers: { 'Content-Type': 'application/json', ...options.headers },
        ...options,
    });
    if (!resp.ok) {
        const err = await resp.json().catch(() => ({ detail: resp.statusText }));
        throw new Error(err.detail || 'Errore API');
    }
    if (resp.status === 204 || options.method === 'DELETE') {
        return await resp.json().catch(() => ({}));
    }
    return resp.json();
}

// --- Data Loading ---

async function loadProjects() {
    state.projects = await api('/api/projects');
    renderProjectList();
    updateProjectSelectors();
}

async function loadTasks() {
    const params = new URLSearchParams();
    const filterProject = document.getElementById('filter-project').value;
    const filterStatus = document.getElementById('filter-status').value;
    if (filterProject) params.set('project_id', filterProject);
    if (filterStatus) params.set('status', filterStatus);
    state.tasks = await api(`/api/tasks?${params}`);
    renderTaskList();
}

async function loadCalendar() {
    const weekStr = formatDate(state.currentWeekStart);
    state.calendarBlocks = await api(`/api/calendar?week=${weekStr}`);
    renderCalendar();
}

async function loadAll() {
    await Promise.all([loadProjects(), loadTasks(), loadCalendar()]);
}

// --- Rendering: Projects ---

function renderProjectList() {
    const list = document.getElementById('project-list');
    if (state.projects.length === 0) {
        list.innerHTML = '<li style="color:var(--text-secondary);font-size:12px;padding:8px;">Nessun progetto</li>';
        return;
    }
    list.innerHTML = state.projects.map(p => `
        <li class="project-item" data-id="${p.id}" onclick="openProjectModal(${p.id})">
            <span>📁 ${escapeHtml(p.name)}</span>
            <span class="project-count">${p.task_count}</span>
        </li>
    `).join('');
}

function updateProjectSelectors() {
    const selectors = ['filter-project', 'task-project'];
    selectors.forEach(id => {
        const el = document.getElementById(id);
        const currentVal = el.value;
        const firstOption = id === 'filter-project'
            ? '<option value="">Tutti i progetti</option>'
            : '<option value="">Nessun progetto</option>';
        el.innerHTML = firstOption + state.projects.map(p =>
            `<option value="${p.id}">${escapeHtml(p.name)}</option>`
        ).join('');
        el.value = currentVal;
    });
    // Block task selector
    const blockTask = document.getElementById('block-task');
    const currentBlockVal = blockTask.value;
    blockTask.innerHTML = '<option value="">Nessun task</option>' + state.tasks.map(t =>
        `<option value="${t.id}">${escapeHtml(t.title)}</option>`
    ).join('');
    blockTask.value = currentBlockVal;
}

// --- Rendering: Tasks ---

function renderTaskList() {
    const list = document.getElementById('task-list');
    if (state.tasks.length === 0) {
        list.innerHTML = '<li style="color:var(--text-secondary);font-size:12px;padding:8px;">Nessun task</li>';
        return;
    }
    list.innerHTML = state.tasks.map(t => `
        <li class="task-item" data-id="${t.id}" onclick="openTaskModal(${t.id})">
            <span class="task-priority" style="background:var(--p${t.priority})"></span>
            <span class="task-name">${escapeHtml(t.title)}</span>
            <span class="task-status-badge status-${t.status}">${statusLabel(t.status)}</span>
        </li>
    `).join('');
    updateProjectSelectors();
}

function statusLabel(s) {
    const labels = { todo: 'Da fare', in_progress: 'In corso', done: 'Fatto' };
    return labels[s] || s;
}

// --- Rendering: Calendar ---

function renderCalendar() {
    const grid = document.getElementById('calendar-grid');
    const hours = HOUR_END - HOUR_START;

    // Update week label
    const weekEnd = new Date(state.currentWeekStart);
    weekEnd.setDate(weekEnd.getDate() + 6);
    document.getElementById('week-label').textContent =
        `${formatDateShort(state.currentWeekStart)} — ${formatDateShort(weekEnd)} · ${formatMonthYear(state.currentWeekStart)}`;

    // Build headers
    let html = '<div class="cal-header cal-header-time"></div>';
    const today = new Date();
    today.setHours(0, 0, 0, 0);

    for (let i = 0; i < 7; i++) {
        const d = new Date(state.currentWeekStart);
        d.setDate(d.getDate() + i);
        const isToday = d.getTime() === today.getTime();
        html += `<div class="cal-header ${isToday ? 'today' : ''}">${formatDateShort(d)}</div>`;
    }

    // Time column
    html += '<div class="cal-time-col">';
    for (let h = HOUR_START; h < HOUR_END; h++) {
        html += `<div class="cal-time-label">${String(h).padStart(2, '0')}:00</div>`;
    }
    html += '</div>';

    // Day columns
    for (let i = 0; i < 7; i++) {
        const d = new Date(state.currentWeekStart);
        d.setDate(d.getDate() + i);
        const dateStr = formatDate(d);
        const isToday = d.getTime() === today.getTime();

        html += `<div class="cal-day-col" data-date="${dateStr}" onclick="onCalendarClick(event, '${dateStr}')">`;

        // Hour lines
        for (let h = HOUR_START; h < HOUR_END; h++) {
            html += `<div class="cal-hour-line" style="top:${(h - HOUR_START) * HOUR_HEIGHT}px"></div>`;
        }

        // Now line
        if (isToday) {
            const now = new Date();
            const nowMinutes = now.getHours() * 60 + now.getMinutes();
            if (nowMinutes >= HOUR_START * 60 && nowMinutes <= HOUR_END * 60) {
                const top = ((nowMinutes - HOUR_START * 60) / 60) * HOUR_HEIGHT;
                html += `<div class="cal-now-line" style="top:${top}px"></div>`;
            }
        }

        // Blocks for this day
        const dayBlocks = state.calendarBlocks.filter(b => b.date === dateStr);
        for (const block of dayBlocks) {
            const startMin = timeToMinutes(block.start_time);
            const endMin = timeToMinutes(block.end_time);
            const top = ((startMin - HOUR_START * 60) / 60) * HOUR_HEIGHT;
            const height = ((endMin - startMin) / 60) * HOUR_HEIGHT;

            // Find task priority for coloring
            let pClass = 'manual';
            if (block.task_id && !block.is_manual) {
                const task = state.tasks.find(t => t.id === block.task_id);
                pClass = `auto ${priorityColor(task ? task.priority : 3)}`;
            } else if (block.task_id) {
                const task = state.tasks.find(t => t.id === block.task_id);
                pClass = priorityColor(task ? task.priority : 3);
            }

            const title = block.title || block.task_title || 'Blocco';
            const timeLabel = `${block.start_time.substring(0, 5)} - ${block.end_time.substring(0, 5)}`;

            html += `<div class="cal-block ${pClass}" style="top:${top}px;height:${Math.max(height, 18)}px;"
                onclick="event.stopPropagation(); openBlockModal(${block.id})" title="${escapeHtml(title)}">
                <div class="block-title">${escapeHtml(title)}</div>
                ${height > 25 ? `<div class="block-time">${timeLabel}</div>` : ''}
            </div>`;
        }

        html += '</div>';
    }

    grid.innerHTML = html;
}

// --- Calendar Click: create manual block ---

function onCalendarClick(event, dateStr) {
    const col = event.currentTarget;
    const rect = col.getBoundingClientRect();
    const y = event.clientY - rect.top + col.scrollTop;
    const minutes = Math.round((y / HOUR_HEIGHT) * 60) + HOUR_START * 60;
    const hour = Math.floor(minutes / 60);
    const min = Math.round((minutes % 60) / 15) * 15;

    // Pre-fill block modal
    document.getElementById('block-id').value = '';
    document.getElementById('block-title-input').value = '';
    document.getElementById('block-task').value = '';
    document.getElementById('block-date').value = dateStr;
    document.getElementById('block-start').value = `${String(hour).padStart(2, '0')}:${String(min).padStart(2, '0')}`;
    const endMin = min + 60;
    const endHour = hour + Math.floor(endMin / 60);
    document.getElementById('block-end').value = `${String(Math.min(endHour, HOUR_END)).padStart(2, '0')}:${String(endMin % 60).padStart(2, '0')}`;
    document.getElementById('btn-delete-block').style.display = 'none';
    document.getElementById('modal-block-title').textContent = 'Nuovo Blocco';

    showModal('modal-block');
}

// --- Modals ---

function showModal(id) { document.getElementById(id).classList.remove('hidden'); }
function hideModal(id) { document.getElementById(id).classList.add('hidden'); }

// Close modals
document.querySelectorAll('.modal-close').forEach(btn => {
    btn.addEventListener('click', () => hideModal(btn.dataset.modal));
});
document.querySelectorAll('.modal').forEach(modal => {
    modal.addEventListener('click', e => {
        if (e.target === modal) hideModal(modal.id);
    });
});

// --- Project Modal ---

document.getElementById('btn-add-project').addEventListener('click', () => {
    document.getElementById('project-id').value = '';
    document.getElementById('project-name').value = '';
    document.getElementById('project-description').value = '';
    document.getElementById('btn-delete-project').style.display = 'none';
    document.getElementById('btn-ai-decompose').style.display = 'none';
    document.getElementById('modal-project-title').textContent = 'Nuovo Progetto';
    showModal('modal-project');
});

function openProjectModal(id) {
    const p = state.projects.find(x => x.id === id);
    if (!p) return;
    document.getElementById('project-id').value = p.id;
    document.getElementById('project-name').value = p.name;
    document.getElementById('project-description').value = p.description;
    document.getElementById('btn-delete-project').style.display = '';
    document.getElementById('btn-ai-decompose').style.display = '';
    document.getElementById('modal-project-title').textContent = 'Modifica Progetto';
    showModal('modal-project');
}

document.getElementById('form-project').addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = document.getElementById('project-id').value;
    const data = {
        name: document.getElementById('project-name').value,
        description: document.getElementById('project-description').value,
    };
    try {
        if (id) {
            await api(`/api/projects/${id}`, { method: 'PUT', body: JSON.stringify(data) });
        } else {
            await api('/api/projects', { method: 'POST', body: JSON.stringify(data) });
        }
        hideModal('modal-project');
        await loadAll();
    } catch (err) {
        alert('Errore: ' + err.message);
    }
});

document.getElementById('btn-delete-project').addEventListener('click', async () => {
    const id = document.getElementById('project-id').value;
    if (!id || !confirm('Eliminare il progetto e tutti i suoi task?')) return;
    try {
        await api(`/api/projects/${id}`, { method: 'DELETE' });
        hideModal('modal-project');
        await loadAll();
    } catch (err) {
        alert('Errore: ' + err.message);
    }
});

// --- AI Decompose ---

document.getElementById('btn-ai-decompose').addEventListener('click', async () => {
    const id = document.getElementById('project-id').value;
    if (!id) return;
    hideModal('modal-project');
    showModal('ai-loading');
    try {
        const result = await api(`/api/ai/decompose-project/${id}`, { method: 'POST' });
        hideModal('ai-loading');
        alert(`${result.message}`);
        await loadAll();
    } catch (err) {
        hideModal('ai-loading');
        alert('Errore AI: ' + err.message);
    }
});

// --- Task Modal ---

document.getElementById('btn-add-task').addEventListener('click', () => {
    document.getElementById('task-id').value = '';
    document.getElementById('task-title').value = '';
    document.getElementById('task-description').value = '';
    document.getElementById('task-project').value = '';
    document.getElementById('task-priority').value = '3';
    document.getElementById('task-estimated').value = '60';
    document.getElementById('task-due-date').value = '';
    document.getElementById('task-status').value = 'todo';
    document.getElementById('task-recurrence').value = 'none';
    document.getElementById('task-labels').value = '';
    document.getElementById('btn-delete-task').style.display = 'none';
    document.getElementById('modal-task-title').textContent = 'Nuovo Task';
    showModal('modal-task');
});

function openTaskModal(id) {
    const t = state.tasks.find(x => x.id === id);
    if (!t) return;
    document.getElementById('task-id').value = t.id;
    document.getElementById('task-title').value = t.title;
    document.getElementById('task-description').value = t.description;
    document.getElementById('task-project').value = t.project_id || '';
    document.getElementById('task-priority').value = t.priority;
    document.getElementById('task-estimated').value = t.estimated_minutes;
    document.getElementById('task-due-date').value = t.due_date || '';
    document.getElementById('task-status').value = t.status;
    document.getElementById('task-recurrence').value = t.recurrence;
    document.getElementById('task-labels').value = t.labels;
    document.getElementById('btn-delete-task').style.display = '';
    document.getElementById('modal-task-title').textContent = 'Modifica Task';
    showModal('modal-task');
}

document.getElementById('form-task').addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = document.getElementById('task-id').value;
    const data = {
        title: document.getElementById('task-title').value,
        description: document.getElementById('task-description').value,
        project_id: document.getElementById('task-project').value || null,
        priority: parseInt(document.getElementById('task-priority').value),
        estimated_minutes: parseInt(document.getElementById('task-estimated').value),
        due_date: document.getElementById('task-due-date').value || null,
        status: document.getElementById('task-status').value,
        recurrence: document.getElementById('task-recurrence').value,
        labels: document.getElementById('task-labels').value,
    };
    try {
        if (id) {
            await api(`/api/tasks/${id}`, { method: 'PUT', body: JSON.stringify(data) });
        } else {
            await api('/api/tasks', { method: 'POST', body: JSON.stringify(data) });
        }
        hideModal('modal-task');
        await loadAll();
    } catch (err) {
        alert('Errore: ' + err.message);
    }
});

document.getElementById('btn-delete-task').addEventListener('click', async () => {
    const id = document.getElementById('task-id').value;
    if (!id || !confirm('Eliminare questo task?')) return;
    try {
        await api(`/api/tasks/${id}`, { method: 'DELETE' });
        hideModal('modal-task');
        await loadAll();
    } catch (err) {
        alert('Errore: ' + err.message);
    }
});

// --- Block Modal ---

function openBlockModal(id) {
    const b = state.calendarBlocks.find(x => x.id === id);
    if (!b) return;
    document.getElementById('block-id').value = b.id;
    document.getElementById('block-title-input').value = b.title || '';
    document.getElementById('block-task').value = b.task_id || '';
    document.getElementById('block-date').value = b.date;
    document.getElementById('block-start').value = b.start_time.substring(0, 5);
    document.getElementById('block-end').value = b.end_time.substring(0, 5);
    document.getElementById('btn-delete-block').style.display = '';
    document.getElementById('modal-block-title').textContent = 'Modifica Blocco';
    showModal('modal-block');
}

document.getElementById('form-block').addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = document.getElementById('block-id').value;
    const data = {
        title: document.getElementById('block-title-input').value,
        task_id: document.getElementById('block-task').value || null,
        date: document.getElementById('block-date').value,
        start_time: document.getElementById('block-start').value + ':00',
        end_time: document.getElementById('block-end').value + ':00',
        is_manual: true,
    };
    try {
        if (id) {
            await api(`/api/calendar/block/${id}`, { method: 'PUT', body: JSON.stringify(data) });
        } else {
            await api('/api/calendar/block', { method: 'POST', body: JSON.stringify(data) });
        }
        hideModal('modal-block');
        await loadCalendar();
    } catch (err) {
        alert('Errore: ' + err.message);
    }
});

document.getElementById('btn-delete-block').addEventListener('click', async () => {
    const id = document.getElementById('block-id').value;
    if (!id || !confirm('Eliminare questo blocco?')) return;
    try {
        await api(`/api/calendar/block/${id}`, { method: 'DELETE' });
        hideModal('modal-block');
        await loadCalendar();
    } catch (err) {
        alert('Errore: ' + err.message);
    }
});

// --- Calendar Navigation ---

document.getElementById('btn-prev-week').addEventListener('click', () => {
    state.currentWeekStart.setDate(state.currentWeekStart.getDate() - 7);
    loadCalendar();
});

document.getElementById('btn-next-week').addEventListener('click', () => {
    state.currentWeekStart.setDate(state.currentWeekStart.getDate() + 7);
    loadCalendar();
});

document.getElementById('btn-today').addEventListener('click', () => {
    state.currentWeekStart = getMonday(new Date());
    loadCalendar();
});

// --- Auto-Schedule ---

document.getElementById('btn-auto-schedule').addEventListener('click', async () => {
    const weekStr = formatDate(state.currentWeekStart);
    if (!confirm(`Auto-schedulare i task per la settimana del ${weekStr}?\nI blocchi auto-generati precedenti verranno rimossi.`)) return;
    try {
        const result = await api(`/api/schedule/generate?week=${weekStr}`, { method: 'POST' });
        alert(result.message);
        await loadCalendar();
    } catch (err) {
        alert('Errore scheduling: ' + err.message);
    }
});

// --- Task Filters ---

document.getElementById('filter-project').addEventListener('change', loadTasks);
document.getElementById('filter-status').addEventListener('change', loadTasks);

// --- Utilities ---

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// --- Init ---

document.addEventListener('DOMContentLoaded', () => {
    loadAll();

    // Refresh now-line every minute
    setInterval(() => {
        renderCalendar();
    }, 60000);
});
