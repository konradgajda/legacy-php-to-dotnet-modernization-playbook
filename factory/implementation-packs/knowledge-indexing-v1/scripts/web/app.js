const form = document.querySelector('#search-form');
const statusBox = document.querySelector('#status');
const results = document.querySelector('#results');
const template = document.querySelector('#result-template');
const answerTemplate = document.querySelector('#answer-template');
const monitorView = document.querySelector('#monitor-view');
const libraryView = document.querySelector('#library-view');
let monitorTimer;

const text = (node, value, fallback = '—') => { node.textContent = value ?? fallback; };

async function health() {
  try {
    const response = await fetch('/api/health', { cache: 'no-store' });
    const data = await response.json();
    if (!response.ok) throw new Error('unavailable');
    statusBox.textContent = `Database ready · ${data.activeChunkSets} active sets`;
    statusBox.className = 'status ready';
  } catch {
    statusBox.textContent = 'Database temporarily unavailable';
    statusBox.className = 'status error';
  }
}

function render(rows) {
  results.replaceChildren();
  rows.forEach((row, index) => {
    const card = template.content.cloneNode(true);
    text(card.querySelector('.rank'), String(index + 1).padStart(2, '0'));
    text(card.querySelector('.title'), row.title);
    text(card.querySelector('.path'), (row.section_path || []).join('  ›  '), row.chapter || 'No section path');
    const passage = card.querySelector('.chunk-text');
    if (row.chunk_text) text(passage, row.chunk_text); else passage.remove();
    text(card.querySelector('.pdf-page'), row.pdf_page_start);
    text(card.querySelector('.printed-page'), row.printed_page_start);
    text(card.querySelector('.lexical'), row.lexical_rank);
    text(card.querySelector('.vector'), row.vector_rank);
    text(card.querySelector('.rrf'), Number(row.rrf_score).toFixed(5));
    text(card.querySelector('.identity'), `${row.chunk_id}\nSHA-256 ${row.text_sha256}`);
    results.append(card);
  });
}

const makeList = (container, values) => values.forEach(value => {
  const item = document.createElement('li'); item.textContent = value; container.append(item);
});

function renderAnswer(answer) {
  results.replaceChildren();
  const card = answerTemplate.content.cloneNode(true);
  text(card.querySelector('.answer-summary'), answer.summary);
  const renderGoverned = (selector, values, formatter) => values.forEach(value => {
    const block = document.createElement('div'); block.className = 'governed-item';
    const body = document.createElement('p'); body.textContent = formatter(value); block.append(body);
    if (value.citations?.length) { const cite = document.createElement('code'); cite.textContent = value.citations.map(id => `[${id}]`).join(' '); block.append(cite); }
    card.querySelector(selector).append(block);
  });
  renderGoverned('.directions', answer.directions || [], value => `${value.text} · ${value.knowledgeClass} · ${value.status}`);
  renderGoverned('.hypotheses', answer.hypotheses || [], value => `${value.text} Verification: ${value.verificationNeed}`);
  renderGoverned('.verification', answer.currentVerification || [], value => `${value.claim} · ${value.status} · Sources: ${(value.requiredPrimarySources || []).join(', ')}`);
  const perspective = answer.currentPerspective || { status: 'not-requested' };
  const perspectiveBox = card.querySelector('.current-perspective');
  const perspectiveText = document.createElement('p');
  perspectiveText.textContent = perspective.answer || `Status: ${perspective.status}`;
  perspectiveBox.append(perspectiveText);
  (perspective.providers || []).forEach(provider => {
    const status = document.createElement('p');
    status.textContent = `${provider.provider}: ${provider.status}`; perspectiveBox.append(status);
  });
  (perspective.sources || []).forEach(source => {
    const link = document.createElement('a');
    link.href = source.url; link.textContent = source.title; link.target = '_blank'; link.rel = 'noopener noreferrer';
    perspectiveBox.append(link);
  });
  makeList(card.querySelector('.project-checks'), answer.projectChecks || []);
  makeList(card.querySelector('.limitations'), answer.limitations || []);
  (answer.citations || []).forEach(citation => {
    const block = document.createElement('div'); block.className = 'citation-item';
    const path = (citation.locator.sectionPath || []).join(' › ');
    block.textContent = `[${citation.id}] ${citation.title} · ${path} · PDF ${citation.locator.pdfPage} · page ${citation.locator.printedPage}`;
    card.querySelector('.citations').append(block);
  });
  text(card.querySelector('.cloud-boundary'), answer.cloudBoundary);
  results.append(card);
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const button = form.querySelector('button');
  button.disabled = true;
  results.replaceChildren();
  statusBox.textContent = 'Searching the local library…';
  statusBox.className = 'status working';
  try {
    const mode = document.querySelector('#mode').value;
    const response = await fetch(mode === 'answer' ? '/api/answer' : '/api/search', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        query: document.querySelector('#query').value,
        limit: Number(document.querySelector('#limit').value),
        metadataOnly: document.querySelector('#metadata-only').checked,
        verifyCurrent: document.querySelector('#verify-current').checked,
        cloudProviders: document.querySelector('#cloud-providers').value,
      }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'search-failed');
    if (mode === 'answer') {
      renderAnswer(data);
      statusBox.textContent = 'Local answer ready';
    } else {
      render(data.results);
      statusBox.textContent = data.count ? `Found ${data.count} passages` : 'No results';
    }
    statusBox.className = 'status ready';
  } catch {
    statusBox.textContent = 'The request failed. Check the container status.';
    statusBox.className = 'status error';
  } finally {
    button.disabled = false;
  }
});

health();

function renderMonitor(data) {
  const status = document.querySelector('#monitor-status');
  const card = document.querySelector('#run-monitor');
  if (!data.run) {
    card.hidden = true; status.textContent = 'No Factory runs have been recorded yet.'; status.className = 'status ready'; return;
  }
  const run = data.run; const task = run.currentTask || {};
  card.hidden = false;
  text(card.querySelector('.monitor-run-id'), run.requestId || run.runId);
  text(card.querySelector('.run-state'), run.stale ? `${run.status} · STALE` : run.status);
  card.querySelector('.progress-bar').style.width = `${run.progress.percent}%`;
  text(card.querySelector('.progress-label'), `${run.progress.completed} of ${run.progress.total} tasks complete · ${run.progress.percent}%`);
  text(card.querySelector('.monitor-task'), task.id, 'No active or completed task');
  text(card.querySelector('.monitor-route'), task.route);
  text(card.querySelector('.monitor-attempts'), task.attempts);
  text(card.querySelector('.monitor-updated'), run.updatedAt ? new Date(run.updatedAt).toLocaleString() : null);
  text(card.querySelector('.monitor-local'), run.usage.localInvocations);
  text(card.querySelector('.monitor-cloud'), run.usage.cloudInvocations);
  text(card.querySelector('.monitor-tokens'), (run.usage.cloudInputTokens || 0) + (run.usage.cloudOutputTokens || 0));
  text(card.querySelector('.monitor-cost'), String(run.usage.cloudAmount || 0));
  const taskList = card.querySelector('.task-list'); taskList.replaceChildren();
  (run.tasks || []).forEach(item => {
    const row = document.createElement('div'); row.className = 'task-row';
    const name = document.createElement('span'); name.textContent = item.id;
    const meta = document.createElement('span'); meta.textContent = `${item.status} · ${item.route} · ${item.risk}`;
    row.append(name, meta); taskList.append(row);
  });
  status.textContent = run.stale ? 'The active run has not updated for more than two minutes.' : 'Factory state is current.';
  status.className = run.stale ? 'status error' : 'status ready';
}

async function refreshMonitor() {
  try {
    const response = await fetch('/api/factory/latest', { cache: 'no-store' });
    if (!response.ok) throw new Error('monitor-unavailable');
    renderMonitor(await response.json());
  } catch {
    const status = document.querySelector('#monitor-status');
    status.textContent = 'Factory monitoring is temporarily unavailable.'; status.className = 'status error';
  }
}

document.querySelectorAll('.tab').forEach(tab => tab.addEventListener('click', () => {
  const monitor = tab.dataset.tab === 'monitor';
  document.querySelectorAll('.tab').forEach(item => item.classList.toggle('active', item === tab));
  libraryView.hidden = monitor; monitorView.hidden = !monitor;
  clearInterval(monitorTimer);
  if (monitor) { refreshMonitor(); monitorTimer = setInterval(refreshMonitor, 5000); }
}));
