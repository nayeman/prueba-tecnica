/**
 * app.js — Lógica del chat web para el Consultor de Costos Operativos.
 * Gestiona la sesión de conversación, el envío de preguntas al endpoint /chat
 * y el renderizado seguro de respuestas en Markdown.
 */

// Referencias a los elementos principales de la interfaz
const chat = document.getElementById('chat');
const empty = document.getElementById('empty');
const form = document.getElementById('composer');
const input = document.getElementById('input');
const send = document.getElementById('send');
const statusChip = document.getElementById('status');
const newChat = document.getElementById('new-chat');

// Genera o recupera el identificador de hilo para mantener memoria por pestaña
const newId = () => (crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`);
let threadId = sessionStorage.getItem('threadId');
if (!threadId) {
  threadId = newId();
  sessionStorage.setItem('threadId', threadId);
}
let busy = false;

// Consulta el proveedor y modelo activos para mostrarlos en el encabezado
fetch('/config')
  .then((res) => res.json())
  .then((cfg) => {
    const label = cfg.provider === 'azure_openai' ? 'Azure OpenAI' : cfg.provider;
    statusChip.textContent = `${label} · ${cfg.deployment}${cfg.managed_identity ? ' · Identidad administrada' : ''}`;
  })
  .catch(() => { statusChip.textContent = 'Agente listo'; });

/**
 * Convierte Markdown a HTML sanitizado y aplica etiquetas de color (:green[], :red[]).
 */
function renderMarkdown(text) {
  if (!window.marked || !window.DOMPurify) return null;
  const withColors = text
    .replace(/:green\[([^\]]+)\]/g, '<span class="up">$1</span>')
    .replace(/:red\[([^\]]+)\]/g, '<span class="down">$1</span>');
  return window.DOMPurify.sanitize(window.marked.parse(withColors));
}

/**
 * Agrega una burbuja de mensaje al historial del chat y desplaza el scroll al final.
 */
function addMessage(role, text) {
  empty.style.display = 'none';
  const article = document.createElement('article');
  article.className = `msg ${role}`;
  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  if (role === 'assistant') {
    const html = renderMarkdown(text);
    if (html) bubble.innerHTML = html;
    else bubble.textContent = text;
  } else {
    bubble.textContent = text;
  }
  article.appendChild(bubble);
  chat.appendChild(article);
  chat.scrollTop = chat.scrollHeight;
  return bubble;
}

/**
 * Envía la pregunta del usuario a /chat y actualiza la burbuja con la respuesta o error.
 */
async function sendMessage(text) {
  const clean = text.trim();
  if (busy || !clean) return;

  busy = true;
  send.disabled = true;
  input.value = '';
  input.style.height = 'auto';

  addMessage('user', clean);
  const bubble = addMessage('assistant', 'Analizando…');
  bubble.classList.add('loading');

  try {
    const res = await fetch('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: clean, thread_id: threadId }),
    });
    const data = await res.json();
    bubble.classList.remove('loading');
    if (!res.ok) throw new Error(data.error || `Error ${res.status}`);

    const html = renderMarkdown(data.response);
    if (html) bubble.innerHTML = html;
    else bubble.textContent = data.response;
  } catch (err) {
    bubble.classList.remove('loading');
    bubble.classList.add('error');
    bubble.textContent = `⚠️ ${err.message}`;
  } finally {
    busy = false;
    send.disabled = false;
    input.focus();
    chat.scrollTop = chat.scrollHeight;
  }
}

// Envío del formulario y atajo Enter (Shift+Enter inserta salto de línea)
form.addEventListener('submit', (event) => {
  event.preventDefault();
  sendMessage(input.value);
});

input.addEventListener('keydown', (event) => {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault();
    sendMessage(input.value);
  }
});

// Ajuste automático de altura del textarea según el contenido
input.addEventListener('input', () => {
  input.style.height = 'auto';
  input.style.height = `${Math.min(input.scrollHeight, 160)}px`;
});

// Botones de preguntas rápidas en la vista vacía
document.querySelectorAll('[data-prompt]').forEach((button) => {
  button.addEventListener('click', () => sendMessage(button.dataset.prompt));
});

// Reinicio de conversación con un nuevo thread_id
newChat.addEventListener('click', () => {
  if (busy) return;
  threadId = newId();
  sessionStorage.setItem('threadId', threadId);
  chat.querySelectorAll('.msg').forEach((element) => element.remove());
  empty.style.display = '';
  input.focus();
});
