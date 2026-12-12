const state = {
  customers: [],
  complaints: [],
  recharges: [],
  history: [],
  articles: [],
  activeCustomerId: null,
};

const els = {
  statsGrid: document.getElementById('stats-grid'),
  customerList: document.getElementById('customer-list'),
  customerDetail: document.getElementById('customer-detail'),
  historyList: document.getElementById('history-list'),
  complaintList: document.getElementById('complaint-list'),
  kbResults: document.getElementById('kb-results'),
  refreshBtn: document.getElementById('refresh-btn'),
  customerSearch: document.getElementById('customer-search'),
  kbSearch: document.getElementById('kb-search'),
  kbSearchBtn: document.getElementById('kb-search-btn'),
  voiceStatus: document.getElementById('voice-status'),
  liveConnection: document.getElementById('live-connection'),
  liveCallLabel: document.getElementById('live-call-label'),
  liveEventLabel: document.getElementById('live-event-label'),
  conversationFeed: document.getElementById('conversation-feed'),
  conversationEmpty: document.getElementById('conversation-empty'),
};

const navButtons = [...document.querySelectorAll('.nav-item')];
const sections = [...document.querySelectorAll('.panel-section')];

function setActiveSection(sectionId) {
  sections.forEach(section => section.classList.toggle('active', section.id === sectionId));
  navButtons.forEach(btn => btn.classList.toggle('active', btn.dataset.section === sectionId));
}

navButtons.forEach(button => {
  button.addEventListener('click', () => setActiveSection(button.dataset.section));
});

function statCard(label, value, trend) {
  return `
    <div class="stat-card">
      <p class="stat-label">${label}</p>
      <p class="stat-value">${value}</p>
      <p class="stat-trend">${trend}</p>
    </div>
  `;
}

function filterCustomers(query) {
  const text = query.trim().toLowerCase();
  if (!text) return state.customers;
  return state.customers.filter(customer => {
    const haystack = `${customer.name} ${customer.mobile_number}`.toLowerCase();
    return haystack.includes(text);
  });
}

function renderStats() {
  const activeCustomers = state.customers.length;
  const openComplaints = state.complaints.filter(item => item.status !== 'RESOLVED').length;
  const rechargeCount = state.recharges.length;
  const kbCount = state.articles.length;

  els.statsGrid.innerHTML = [
    statCard('Active customers', activeCustomers, '+12% last month'),
    statCard('Open complaints', openComplaints, 'Needs attention'),
    statCard('Recharge records', rechargeCount, 'Healthy flow'),
    statCard('KB articles', kbCount, 'Updated today')
  ].join('');
}

function renderCustomerList() {
  const filtered = filterCustomers(els.customerSearch.value);

  if (!filtered.length) {
    els.customerList.innerHTML = '<div class="empty-state">No matching customers found.</div>';
    return;
  }

  const html = filtered.map(customer => {
    const badgeClass = customer.account_type === 'Prepaid' ? 'warning' : 'success';
    return `
      <button class="customer-card" type="button" data-id="${customer.customer_id}">
        <div>
          <p class="customer-name">${customer.name}</p>
          <p class="muted small">${customer.mobile_number}</p>
        </div>
        <span class="badge ${badgeClass}">${customer.account_type}</span>
      </button>
    `;
  }).join('');

  els.customerList.innerHTML = html;

  els.customerList.querySelectorAll('.customer-card').forEach(button => {
    button.addEventListener('click', () => {
      const customerId = button.dataset.id;
      state.activeCustomerId = customerId;
      renderCustomerDetail(customerId);
      setActiveSection('customers');
    });
  });
}

function renderCustomerDetail(customerId) {
  const customer = state.customers.find(item => item.customer_id === customerId);
  if (!customer) {
    els.customerDetail.innerHTML = '<div class="empty-state">Select a customer to view details.</div>';
    return;
  }

  const rechargeRows = state.recharges.filter(item => item.customer_id === customerId);
  const complaintRows = state.complaints.filter(item => item.customer_id === customerId);
  const historyRows = state.history.filter(item => item.customer_id === customerId);

  els.customerDetail.innerHTML = `
    <div class="info-block">
      <h4>${customer.name}</h4>
      <div class="meta-grid">
        <div class="meta-item">
          <label>Customer ID</label>
          <strong>${customer.customer_id}</strong>
        </div>
        <div class="meta-item">
          <label>Mobile</label>
          <strong>${customer.mobile_number}</strong>
        </div>
        <div class="meta-item">
          <label>Plan</label>
          <strong>${customer.plan}</strong>
        </div>
        <div class="meta-item">
          <label>SIM</label>
          <strong>${customer.sim_type}</strong>
        </div>
        <div class="meta-item">
          <label>Data left</label>
          <strong>${customer.data_remaining_gb} GB</strong>
        </div>
        <div class="meta-item">
          <label>Expiry</label>
          <strong>${customer.plan_expiry}</strong>
        </div>
      </div>
    </div>

    <div class="info-block">
      <h4>Recent activity</h4>
      <div class="stack-list">
        ${rechargeRows.length ? rechargeRows.slice(0, 2).map(item => `
          <div class="timeline-item">
            <div class="dot-line"></div>
            <div class="timeline-body">
              <div class="row-between">
                <strong>Recharge ${item.transaction_id}</strong>
                <span class="tiny-tag">${item.status}</span>
              </div>
              <p>₹${item.amount} on ${item.date}</p>
            </div>
          </div>
        `).join('') : '<div class="empty-state">No recharge activity.</div>'}

        ${complaintRows.length ? complaintRows.slice(0, 2).map(item => `
          <div class="timeline-item">
            <div class="dot-line"></div>
            <div class="timeline-body">
              <div class="row-between">
                <strong>${item.complaint_id}</strong>
                <span class="tiny-tag">${item.status}</span>
              </div>
              <p>${item.category}: ${item.description.slice(0, 90)}${item.description.length > 90 ? '...' : ''}</p>
            </div>
          </div>
        `).join('') : ''}

        ${historyRows.length ? historyRows.slice(0, 2).map(item => `
          <div class="timeline-item">
            <div class="dot-line"></div>
            <div class="timeline-body">
              <div class="row-between">
                <strong>${item.intent}</strong>
                <span class="tiny-tag">${item.outcome}</span>
              </div>
              <p>${item.summary}</p>
            </div>
          </div>
        `).join('') : '<div class="empty-state">No recent interaction notes.</div>'}
      </div>
    </div>
  `;
}

function renderHistory() {
  const items = state.history.slice(-6).reverse();
  if (!items.length) {
    els.historyList.innerHTML = '<div class="empty-state">No support history yet.</div>';
    return;
  }

  els.historyList.innerHTML = items.map(item => `
    <div class="timeline-item">
      <div class="dot-line"></div>
      <div class="timeline-body">
        <div class="row-between">
          <strong>${item.intent}</strong>
          <span class="tiny-tag">${item.outcome}</span>
        </div>
        <p>${item.summary}</p>
      </div>
    </div>
  `).join('');
}

function renderComplaints() {
  if (!state.complaints.length) {
    els.complaintList.innerHTML = '<div class="empty-state">No complaints recorded.</div>';
    return;
  }

  els.complaintList.innerHTML = state.complaints.map(item => `
    <div class="timeline-item">
      <div class="dot-line"></div>
      <div class="timeline-body">
        <div class="row-between">
          <strong>${item.complaint_id}</strong>
          <span class="tiny-tag">${item.status}</span>
        </div>
        <p>${item.category} • ${item.priority} priority</p>
        <p>${item.description}</p>
      </div>
    </div>
  `).join('');
}

function renderKnowledgeBase(results = state.articles) {
  if (!results.length) {
    els.kbResults.innerHTML = '<div class="empty-state">No knowledge-base results available.</div>';
    return;
  }

  els.kbResults.innerHTML = results.map(item => `
    <article class="article-card">
      <h4>${item.title}</h4>
      <p>${item.summary}</p>
      <div class="source">${item.source}</div>
    </article>
  `).join('');
}

function setLiveConnection(status, label) {
  const dot = els.liveConnection.querySelector('.dot');
  dot.className = `dot ${status === 'connected' ? 'live' : ''}`;
  els.liveConnection.querySelector('span:last-child').textContent = label;
}

function appendConversationMessage(speaker, text) {
  if (!text || !text.trim()) return;
  els.conversationEmpty.hidden = true;

  const message = document.createElement('article');
  message.className = `conversation-message ${speaker}`;
  message.innerHTML = `
    <div class="message-avatar">${speaker === 'customer' ? 'C' : 'N'}</div>
    <div class="message-content">
      <div class="message-heading">
        <strong>${speaker === 'customer' ? 'Customer' : 'NexaTel AI'}</strong>
        <time>${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</time>
      </div>
      <p></p>
    </div>
  `;
  message.querySelector('p').textContent = text.trim();
  els.conversationFeed.appendChild(message);
  els.conversationFeed.scrollTop = els.conversationFeed.scrollHeight;
  els.liveEventLabel.textContent = `${speaker === 'customer' ? 'Customer' : 'NexaTel AI'} is speaking`;
}

function connectLiveConversation() {
  if (!window.EventSource) {
    setLiveConnection('offline', 'Live updates unavailable');
    return;
  }

  const source = new EventSource('/api/live-events');

  source.onopen = () => {
    setLiveConnection('waiting', 'Listening for call');
  };

  source.onmessage = event => {
    const data = JSON.parse(event.data);

    if (data.type === 'connected') {
      setLiveConnection('waiting', data.voice_mode ? 'Listening for call' : 'Demo mode');
      return;
    }

    if (data.type === 'call_status') {
      const connected = data.status === 'connected';
      setLiveConnection(connected ? 'connected' : 'waiting', connected ? 'Call in progress' : 'Call ended');
      els.liveCallLabel.textContent = data.call_sid ? `Call ${data.call_sid}` : 'No active call';
      els.liveEventLabel.textContent = connected ? 'Live exchange active' : 'Listening for next call';
      if (!connected) els.conversationEmpty.hidden = false;
      return;
    }

    if (data.type === 'transcript') {
      appendConversationMessage(data.speaker, data.text);
    }
  };

  source.onerror = () => {
    setLiveConnection('offline', 'Reconnecting...');
  };
}

async function loadHealth() {
  try {
    const response = await fetch('/api/health');
    const data = await response.json();
    els.voiceStatus.textContent = data.voice_mode ? 'Voice agent online' : 'Voice agent offline';
  } catch (error) {
    els.voiceStatus.textContent = 'API unavailable';
  }
}

async function loadAllData() {
  try {
    const [customersRes, complaintsRes, rechargesRes, kbRes] = await Promise.all([
      fetch('/api/customers'),
      fetch('/api/complaints'),
      fetch('/api/recharges'),
      fetch('/api/knowledge-base')
    ]);

    const [customersPayload, complaintsPayload, rechargesPayload, kbPayload] = await Promise.all([
      customersRes.json(),
      complaintsRes.json(),
      rechargesRes.json(),
      kbRes.json()
    ]);

    state.customers = customersPayload.customers || [];
    state.complaints = complaintsPayload.complaints || [];
    state.recharges = rechargesPayload.recharges || [];
    state.articles = kbPayload.articles || [];

    const historyRes = await fetch('/api/customer/' + (state.customers[0]?.customer_id || '')); 
    if (historyRes.ok) {
      const historyPayload = await historyRes.json();
      state.history = historyPayload.history || [];
    }

    state.customers.forEach(async (customer) => {
      try {
        const res = await fetch(`/api/customer/${customer.customer_id}`);
        const payload = await res.json();
        if (payload.history) {
          state.history = [...state.history, ...payload.history];
        }
      } catch (error) {
        // ignore
      }
    });

    if (!state.activeCustomerId && state.customers.length) {
      state.activeCustomerId = state.customers[0].customer_id;
    }

    renderStats();
    renderCustomerList();
    renderCustomerDetail(state.activeCustomerId || state.customers[0]?.customer_id);
    renderHistory();
    renderComplaints();
    renderKnowledgeBase();
  } catch (error) {
    console.error(error);
  }
}

els.refreshBtn.addEventListener('click', async () => {
  await loadHealth();
  await loadAllData();
});

els.customerSearch.addEventListener('input', renderCustomerList);

els.kbSearchBtn.addEventListener('click', async () => {
  const query = els.kbSearch.value.trim();
  if (!query) {
    renderKnowledgeBase(state.articles);
    return;
  }

  try {
    const response = await fetch('/api/search-knowledge', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query })
    });

    const payload = await response.json();
    const results = payload.results || [];
    renderKnowledgeBase(results.map(item => ({
      title: item.source || 'Knowledge result',
      summary: item.text,
      source: item.source
    })));
  } catch (error) {
    console.error(error);
  }
});

(async function init() {
  await loadHealth();
  await loadAllData();
  connectLiveConversation();
})();
