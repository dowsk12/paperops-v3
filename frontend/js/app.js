/**
 * PaperOps — app.js
 * Toda a lógica do frontend: navegação, fetch API, gráficos, modais
 */

const API = window.PAPEROPS_API_BASE || '/api';
let authToken = localStorage.getItem('authToken'); // Carregar token ao iniciar
let currentUser = null;

// A autorização real é feita pelo backend. Estas funções apenas sincronizam a interface.
function isAdmin() {
  return currentUser?.role === 'admin';
}

function requireAdmin() {
  if (!isAdmin()) {
    showToast('Apenas administradores podem executar esta operação.', 'warning');
    return false;
  }
  return true;
}

// ══════════════════════════════════════════════════════
// AUTENTICAÇÃO
// ══════════════════════════════════════════════════════
async function login() {
  const username = getVal('login-username');
  const password = getVal('login-password');

  try {
    const data = await api('POST', '/auth/login', { username, password }, false); // Não requer token para login
    authToken = data.access_token;
    localStorage.setItem('authToken', authToken);
    showToast('Login bem-sucedido!', 'success');
    closeModal('modal-login');
    document.body.classList.remove('logged-out');
    document.body.classList.add('logged-in');
    navigateTo('dashboard');
  } catch (err) {
    // api() já apresenta a mensagem de erro ao utilizador.
  }
}

function showLoginModal() {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.body.classList.remove('logged-in');
  document.body.classList.add('logged-out');
  const modal = document.getElementById('modal-login');
  if (modal) modal.classList.add('open');
}

function logout() {
  authToken = null;
  currentUser = null;
  localStorage.removeItem('authToken');
  delete document.body.dataset.role;
  document.querySelectorAll('[data-admin-only]').forEach(el => { el.style.display = 'none'; });
  document.querySelectorAll('.modal.open').forEach(m => m.classList.remove('open'));
  showToast('Sessão terminada.', 'info');
  showLoginModal();
}

async function checkAuth() {
  if (!authToken) {
    showLoginModal();
    return false;
  }
  try {
    const data = await api('GET', '/auth/me');
    currentUser = data.user;
    document.getElementById('current-user-name').textContent = data.user.username;
    document.getElementById('current-user-role').textContent = data.role === 'admin' ? 'Administrador' : 'Utilizador';
    document.querySelectorAll('.nav-admin').forEach(el => {
      el.style.display = data.role === 'admin' ? 'flex' : 'none';
    });
    document.querySelectorAll('[data-admin-only]').forEach(el => {
      el.style.display = data.role === 'admin' ? '' : 'none';
    });
    document.body.dataset.role = data.role;
    document.body.classList.add('logged-in');
    return true;
  } catch (err) {
    showToast('Sessão expirada ou inválida. Faça login novamente.', 'warning');
    logout();
    return false;
  }
}

let chartVendas = null;
// Impede que os links da sidebar com href="#" alterem a URL/estado da página.
document.addEventListener('click', (event) => {
  const nav = event.target.closest('.nav-item');
  if (!nav) return;
  event.preventDefault();
});


// ══════════════════════════════════════════════════════
// NAVEGAÇÃO SPA
// ══════════════════════════════════════════════════════
async function navigateTo(page) {
  if (page === 'login') {
    showLoginModal();
    return;
  }

  if (!authToken) {
    const valid = await checkAuth();
    if (!valid) return false;
  } else {
    const valid = await checkAuth();
    if (!valid) return false;
  }

  if (page === 'admin' && !isAdmin()) {
    showToast('Apenas administradores podem aceder à Administração.', 'warning');
    return navigateTo('dashboard');
  }

  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));

  const pageEl = document.getElementById(`page-${page}`);
  const navEl = document.querySelector(`[data-page="${page}"]`);

  if (!pageEl) {
    showToast(`Página "${page}" não encontrada.`, 'error');
    return;
  }

  pageEl.classList.add('active');
  if (navEl) navEl.classList.add('active');

  const titleEl = document.querySelector('.topbar-title strong');
  if (titleEl) {
    titleEl.textContent = navEl?.querySelector('span')?.textContent || 'Dashboard';
  }

  const loaders = {
    dashboard: loadDashboard,
    stock: loadStock,
    vendas: loadVendas,
    tickets: loadTickets,
    relatorios: loadRelatorios,
    admin: loadUtilizadores,
  };

  if (loaders[page]) {
    try {
      await loaders[page]();
    } catch (_) {
      // api() já apresenta o erro ao utilizador.
    }
  }
}

// ══════════════════════════════════════════════════════
// FETCH HELPER
// ══════════════════════════════════════════════════════
async function api(method, endpoint, body = null, requireAuth = true) {
  const opts = {
    method,
    headers: {
      'Content-Type': 'application/json',
      ...(authToken && { 'Authorization': `Bearer ${authToken}` })
    },
  };
  if (body) opts.body = JSON.stringify(body);

  try {
    const res = await fetch(`${API}${endpoint}`, opts);
    const data = await res.json();
    if (!res.ok) throw new Error(data.erro || `HTTP ${res.status}`);
    return data;
  } catch (err) {
    showToast(err.message, 'error');
    throw err;
  }
}

// ══════════════════════════════════════════════════════
// TOAST
// ══════════════════════════════════════════════════════
function showToast(msg, type = 'info') {
  const icons = { success: '✅', error: '❌', warning: '⚠️', info: 'ℹ️' };
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.innerHTML = `<span>${icons[type]}</span> ${msg}`;
  const container = document.getElementById('toast-container');
  if (container) {
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 4000);
  }
}

// ══════════════════════════════════════════════════════
// MODAL HELPERS
// ══════════════════════════════════════════════════════
function openModal(id) {
  document.getElementById(id).classList.add('open');
}
function closeModal(id) {
  document.getElementById(id).classList.remove('open');
}

// ══════════════════════════════════════════════════════
// ─── DASHBOARD ────────────────────────────────────────
// ══════════════════════════════════════════════════════
async function loadDashboard() {
  try {
    const [stats, vendasHoje, semana] = await Promise.all([
      api('GET', '/produtos/resumo/stats'),
      api('GET', '/vendas/dia'),
      api('GET', '/vendas/semana'),
    ]);

    // KPIs
    setText('kpi-vendas-valor',  `€ ${vendasHoje.total?.toFixed(2) ?? '0.00'}`);
    setText('kpi-vendas-qtd',    vendasHoje.quantidade ?? 0);
    setText('kpi-stock-total',   stats.total_produtos ?? 0);
    setText('kpi-stock-alertas', stats.alertas_stock ?? 0);
    setText('kpi-stock-valor',   `€ ${stats.valor_total_stock?.toFixed(2) ?? '0.00'}`);

    // Badge de alertas no topo
    const badge = document.getElementById('topbar-alert-badge');
    if (badge && stats.alertas_stock > 0) {
      badge.textContent = `${stats.alertas_stock} alertas`;
      badge.classList.add('visible');
    }

    // Gráfico de vendas (últimos 7 dias)
    renderChartVendas(semana);

    // Últimas vendas
    renderUltimasVendas(vendasHoje.vendas ?? []);

    // Alertas de stock
    await loadAlertasStock();
  } catch (_) { /* erros já mostrados no toast */ }
}

function renderChartVendas(semana) {
  const canvas = document.getElementById('chart-vendas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  if (chartVendas) chartVendas.destroy();

  chartVendas = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: semana.map(d => {
        const dt = new Date(d.data + 'T00:00:00');
        return dt.toLocaleDateString('pt-PT', { weekday: 'short', day: 'numeric' });
      }),
      datasets: [{
        label: 'Vendas (€)',
        data: semana.map(d => d.total),
        backgroundColor: 'rgba(79,142,247,0.3)',
        borderColor: '#4F8EF7',
        borderWidth: 2,
        borderRadius: 4,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: {
          grid: { color: '#2A3348' },
          ticks: { color: '#6B7A99', font: { family: 'Space Mono', size: 10 } }
        },
        y: {
          grid: { color: '#2A3348' },
          ticks: { color: '#6B7A99', font: { family: 'Space Mono', size: 10 },
                   callback: v => `€${v}` }
        }
      }
    }
  });
}

function renderUltimasVendas(vendas) {
  const tbody = document.getElementById('dash-ultimas-vendas');
  if (!tbody) return;
  if (!vendas.length) {
    tbody.innerHTML = '<tr><td colspan="3" class="empty-state">Sem vendas hoje.</td></tr>';
    return;
  }
  tbody.innerHTML = vendas.slice(0, 5).map(v => `
    <tr>
      <td class="text-mono text-muted">#${v.id}</td>
      <td>${escHtml(v.cliente)}</td>
      <td class="text-mono text-accent">€ ${v.total.toFixed(2)}</td>
    </tr>
  `).join('');
}

async function loadAlertasStock() {
  const produtos = await api('GET', '/produtos/?alerta=true');
  const el = document.getElementById('dash-alertas-stock');
  if (!el) return;
  const lista = Array.isArray(produtos) ? produtos : (produtos.produtos || []);
  if (!lista.length) {
    el.innerHTML = '<div class="empty-state">Nenhum alerta de stock.</div>';
    return;
  }
  el.innerHTML = lista.map(p => `
    <div style="display:flex;align-items:center;justify-content:space-between;padding:10px 0;border-bottom:1px solid var(--border);">
      <div>
        <div style="font-size:.85rem;font-weight:500;">${escHtml(p.nome)}</div>
        <div class="text-muted" style="font-size:.7rem;font-family:var(--mono);">${p.categoria}</div>
      </div>
      <span class="badge badge-danger">${p.quantidade} un.</span>
    </div>
  `).join('');
}

// ══════════════════════════════════════════════════════
// ─── STOCK ────────────────────────────────────────────
// ══════════════════════════════════════════════════════
let produtoParaEditar = null;
let currentStockPage = 1;
let currentStockPerPage = 10;

async function loadStock(page = 1) {
  currentStockPage = page;
  const search = document.getElementById('stock-search')?.value || '';
  const url = `/produtos/?page=${page}&per_page=${currentStockPerPage}&q=${encodeURIComponent(search)}`;
  const data = await api('GET', url);
  const tbody = document.getElementById('stock-tbody');
  if (!tbody) return;

  if (!data.produtos || !data.produtos.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="empty-state">Nenhum produto encontrado.</td></tr>';
    renderPagination('stock-pagination', data.pagina_atual, data.total_paginas, loadStock);
    return;
  }

  tbody.innerHTML = data.produtos.map(p => `
    <tr>
      <td class="text-mono text-muted">${p.id}</td>
      <td><strong>${escHtml(p.nome)}</strong></td>
      <td class="text-muted">${p.categoria}</td>
      <td class="text-mono">€ ${p.preco.toFixed(2)}</td>
      <td class="text-mono">${p.quantidade}</td>
      <td>${p.alerta_stock
        ? '<span class="badge badge-danger">⚠ Baixo</span>'
        : '<span class="badge badge-ok">✓ OK</span>'
      }</td>
      <td>
        ${isAdmin()
          ? `<button class="btn btn-ghost btn-sm" onclick="editarProduto(${p.id})">✏️</button>
             <button class="btn btn-danger btn-sm" onclick="eliminarProduto(${p.id})">🗑</button>`
          : '<span class="text-muted">Consulta</span>'}
      </td>
    </tr>
  `).join('');

  renderPagination('stock-pagination', data.pagina_atual, data.total_paginas, loadStock);
}

async function editarProduto(id) {
  if (!requireAdmin()) return;
  const p = await api('GET', `/produtos/${id}`);
  produtoParaEditar = id;

  setVal('prod-nome',         p.nome);
  setVal('prod-descricao',    p.descricao);
  setVal('prod-preco',        p.preco);
  setVal('prod-quantidade',   p.quantidade);
  setVal('prod-categoria',    p.categoria);
  setVal('prod-stock-minimo', p.stock_minimo);

  document.getElementById('modal-produto-titulo').textContent = 'Editar Produto';
  openModal('modal-produto');
}

function novoProduto() {
  if (!requireAdmin()) return;
  produtoParaEditar = null;
  document.getElementById('form-produto').reset();
  document.getElementById('modal-produto-titulo').textContent = 'Novo Produto';
  openModal('modal-produto');
}

async function salvarProduto() {
  if (!requireAdmin()) return;
  const body = {
    nome:         getVal('prod-nome'),
    descricao:    getVal('prod-descricao'),
    preco:        parseFloat(getVal('prod-preco')),
    quantidade:   parseInt(getVal('prod-quantidade')),
    categoria:    getVal('prod-categoria'),
    stock_minimo: parseInt(getVal('prod-stock-minimo')),
  };

  if (!body.nome || isNaN(body.preco)) {
    return showToast('Preenche o nome e o preço.', 'warning');
  }

  if (produtoParaEditar) {
    await api('PUT', `/produtos/${produtoParaEditar}`, body);
    showToast('Produto actualizado!', 'success');
  } else {
    await api('POST', '/produtos/', body);
    showToast('Produto criado!', 'success');
  }

  closeModal('modal-produto');
  loadStock(currentStockPage);
}

async function eliminarProduto(id) {
  if (!requireAdmin()) return;
  const produto = await api('GET', `/produtos/${id}`);
  if (!confirm(`Eliminar "${produto.nome}"?`)) return;
  await api('DELETE', `/produtos/${id}`);
  showToast(`"${produto.nome}" eliminado.`, 'success');
  loadStock(currentStockPage);
}

// ══════════════════════════════════════════════════════
// ─── VENDAS ───────────────────────────────────────────
// ══════════════════════════════════════════════════════
let itensNovaVenda = [];
let currentVendasPage = 1;
let currentVendasPerPage = 10;

async function loadVendas(page = 1) {
  currentVendasPage = page;
  const url = `/vendas/?page=${page}&per_page=${currentVendasPerPage}`;
  const data = await api('GET', url);
  const tbody = document.getElementById('vendas-tbody');
  if (!tbody) return;

  if (!data.vendas || !data.vendas.length) {
    tbody.innerHTML = '<tr><td colspan="5" class="empty-state">Nenhuma venda registada.</td></tr>';
    renderPagination('vendas-pagination', data.pagina_atual, data.total_paginas, loadVendas);
    return;
  }

  tbody.innerHTML = data.vendas.map(v => `
    <tr>
      <td class="text-mono text-muted">#${v.id}</td>
      <td>${escHtml(v.cliente)}</td>
      <td class="text-muted">${v.itens.length} item(s)</td>
      <td class="text-mono text-accent">€ ${v.total.toFixed(2)}</td>
      <td class="text-muted" style="font-size:.75rem;">${formatDate(v.criado_em)}</td>
    </tr>
  `).join('');

  renderPagination('vendas-pagination', data.pagina_atual, data.total_paginas, loadVendas);
}

async function abrirModalVenda() {
  itensNovaVenda = [];
  const clienteInput = document.getElementById('venda-cliente');
  if (clienteInput) clienteInput.value = '';
  renderItensVenda();

  // Carregar produtos para o select
  const data = await api('GET', '/produtos/?per_page=100');
  const produtos = data.produtos || [];
  const sel = document.getElementById('venda-produto-sel');
  if (sel) {
    sel.innerHTML = '<option value="">-- Selecionar produto --</option>' +
      produtos.map(p => `<option value="${p.id}" data-preco="${p.preco}">${p.nome} (€${p.preco.toFixed(2)}) — Stock: ${p.quantidade}</option>`).join('');
  }

  openModal('modal-venda');
}

function adicionarItemVenda() {
  const sel = document.getElementById('venda-produto-sel');
  const qty = parseInt(document.getElementById('venda-qty').value) || 1;
  if (!sel || !sel.value) return showToast('Seleciona um produto.', 'warning');

  const opt = sel.options[sel.selectedIndex];
  const existente = itensNovaVenda.find(i => i.produto_id == sel.value);
  if (existente) {
    existente.quantidade += qty;
  } else {
    itensNovaVenda.push({
      produto_id: parseInt(sel.value),
      nome: opt.text.split(' (€')[0],
      quantidade: qty,
      preco: parseFloat(opt.dataset.preco),
    });
  }
  renderItensVenda();
}

function renderItensVenda() {
  const el = document.getElementById('itens-venda-lista');
  if (!el) return;
  if (!itensNovaVenda.length) {
    el.innerHTML = '<div class="empty-state" style="padding:16px;">Nenhum item adicionado.</div>';
    setText('venda-total-preview', '0.00');
    return;
  }

  el.innerHTML = itensNovaVenda.map((item, i) => `
    <div style="display:flex;align-items:center;justify-content:space-between;padding:8px 0;border-bottom:1px solid var(--border);">
      <div>
        <div style="font-size:.85rem;">${item.nome}</div>
        <div class="text-muted" style="font-size:.7rem;font-family:var(--mono);">${item.quantidade} × €${item.preco.toFixed(2)}</div>
      </div>
      <div style="display:flex;gap:8px;align-items:center;">
        <span class="text-mono" style="font-size:.85rem;">€ ${(item.quantidade * item.preco).toFixed(2)}</span>
        <button class="btn btn-danger btn-sm" onclick="removerItemVenda(${i})">×</button>
      </div>
    </div>
  `).join('');

  const total = itensNovaVenda.reduce((s, i) => s + i.quantidade * i.preco, 0);
  setText('venda-total-preview', total.toFixed(2));
}

function removerItemVenda(idx) {
  itensNovaVenda.splice(idx, 1);
  renderItensVenda();
}

async function confirmarVenda() {
  if (!itensNovaVenda.length) return showToast('Adiciona pelo menos um item.', 'warning');
  const clienteVal = document.getElementById('venda-cliente')?.value;
  const body = {
    cliente: clienteVal || 'Cliente Avulso',
    itens: itensNovaVenda.map(i => ({ produto_id: i.produto_id, quantidade: i.quantidade })),
  };
  await api('POST', '/vendas/', body);
  showToast('Venda registada com sucesso!', 'success');
  closeModal('modal-venda');
  loadVendas();
}

// ══════════════════════════════════════════════════════
// ─── TICKETS ──────────────────────────────────────────
// ══════════════════════════════════════════════════════
function abrirModalTicket() {
  const titulo = document.getElementById('ticket-titulo');
  const descricao = document.getElementById('ticket-descricao');
  const prioridade = document.getElementById('ticket-prioridade');

  if (titulo) titulo.value = '';
  if (descricao) descricao.value = '';
  if (prioridade) prioridade.value = 'media';

  openModal('modal-ticket');
  setTimeout(() => titulo?.focus(), 50);
}

async function loadTickets(page = 1) {
  const data = await api('GET', `/tickets/?page=${page}&per_page=10`);
  const tbody = document.getElementById('tickets-tbody');
  if (!tbody) return;

  if (!data.tickets?.length) {
    tbody.innerHTML = '<tr><td colspan="6" class="empty-state">Nenhum ticket encontrado.</td></tr>';
    renderPagination('tickets-pagination', data.pagina_atual || 1, data.total_paginas || 1, loadTickets);
    return;
  }

  const badgeEstado = {
    aberto: '<span class="badge badge-danger">Aberto</span>',
    em_progresso: '<span class="badge badge-warning">Em Progresso</span>',
    resolvido: '<span class="badge badge-ok">Resolvido</span>',
    fechado: '<span class="badge badge-muted">Fechado</span>',
  };
  const dotPrioridade = {
    baixa: 'dot-baixa', media: 'dot-media', alta: 'dot-alta', critica: 'dot-critica'
  };

  tbody.innerHTML = data.tickets.map(t => `
    <tr>
      <td class="text-mono text-muted">#${t.id}</td>
      <td><strong>${escHtml(t.titulo)}</strong></td>
      <td>${badgeEstado[t.estado] || escHtml(t.estado)}</td>
      <td><span class="flex-center"><span class="dot ${dotPrioridade[t.prioridade] || ''}"></span>${escHtml(t.prioridade)}</span></td>
      <td class="text-muted">${escHtml(t.criado_por)}</td>
      <td>
        ${isAdmin()
          ? `<select class="form-select" style="width:130px;padding:4px 8px;font-size:.75rem;"
              onchange="atualizarEstadoTicket(${t.id}, this.value)">
              ${['aberto','em_progresso','resolvido','fechado'].map(e =>
                `<option value="${e}" ${e === t.estado ? 'selected' : ''}>${e.replace('_',' ')}</option>`
              ).join('')}
             </select>`
          : '<span class="text-muted">Consulta</span>'}
      </td>
    </tr>
  `).join('');

  renderPagination('tickets-pagination', data.pagina_atual, data.total_paginas, loadTickets);
}

async function atualizarEstadoTicket(id, estado) {
  if (!requireAdmin()) return;
  await api('PATCH', `/tickets/${id}`, { estado });
  showToast('Estado do ticket atualizado.', 'success');
}

async function criarTicket() {
  const body = {
    titulo: getVal('ticket-titulo').trim(),
    descricao: getVal('ticket-descricao').trim(),
    prioridade: getVal('ticket-prioridade') || 'media',
  };

  if (!body.titulo) {
    showToast('O título é obrigatório.', 'warning');
    document.getElementById('ticket-titulo')?.focus();
    return;
  }

  try {
    await api('POST', '/tickets/', body);
    showToast('Ticket criado com sucesso.', 'success');
    closeModal('modal-ticket');
    await loadTickets(1);
  } catch (_) {
    // api() já mostra o erro.
  }
}


// ══════════════════════════════════════════════════════
// RELATÓRIOS
// ══════════════════════════════════════════════════════
async function loadRelatorios() {
  const input = document.getElementById('relatorio-data');
  if (input && !input.value) input.value = new Date().toISOString().slice(0,10);
  const data = await api('GET', `/relatorios/resumo?data=${input?.value || ''}`);
  const cards = [
    ['Vendas do dia', `€ ${Number(data.vendas.total).toFixed(2)}`],
    ['Transações', data.vendas.quantidade],
    ['Produtos', data.stock.produtos],
    ['Alertas de stock', data.stock.alertas],
    ['Tickets abertos', data.tickets.aberto],
    ['Tickets totais', data.tickets.total],
  ];
  const el = document.getElementById('relatorio-cards');
  if (el) el.innerHTML = cards.map(([label,val]) =>
    `<div style="background:white;padding:20px;border-radius:8px;box-shadow:0 2px 4px rgba(0,0,0,.05);"><div style="color:#666;font-size:12px;font-weight:600;">${label.toUpperCase()}</div><div style="font-size:26px;font-weight:700;margin-top:8px;">${escHtml(val)}</div></div>`
  ).join('');
  const vendas = await api('GET', '/relatorios/vendas');
  const lista = document.getElementById('relatorio-vendas-lista');
  if (!lista) return;
  if (!vendas.vendas.length) {
    lista.innerHTML = '<div class="empty-state">Nenhuma venda nos últimos 30 dias.</div>';
    return;
  }
  lista.innerHTML = `<table style="width:100%;border-collapse:collapse;"><thead><tr><th>ID</th><th>Cliente</th><th>Total</th><th>Data</th></tr></thead><tbody>${
    vendas.vendas.slice(0,20).map(v => `<tr><td>#${v.id}</td><td>${escHtml(v.cliente)}</td><td>€ ${Number(v.total).toFixed(2)}</td><td>${formatDate(v.criado_em)}</td></tr>`).join('')
  }</tbody></table>`;
}

async function exportarRelatorio() {
  if (!authToken) return showToast('Sessão expirada.', 'warning');
  try {
    const res = await fetch(`${API}/relatorios/exportar`, { headers: { Authorization: `Bearer ${authToken}` } });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw new Error(data.erro || `HTTP ${res.status}`);
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `paperops_relatorio_${new Date().toISOString().slice(0,10)}.xlsx`;
    document.body.appendChild(a); a.click(); a.remove(); URL.revokeObjectURL(url);
    showToast('Relatório Excel exportado.', 'success');
  } catch (e) {
    showToast(e.message, 'error');
  }
}

// ══════════════════════════════════════════════════════
// ADMINISTRAÇÃO
// ══════════════════════════════════════════════════════
async function loadUtilizadores() {
  if (!requireAdmin()) return;
  const me = currentUser ? { user: currentUser, role: currentUser.role } : await api('GET', '/auth/me');
  if (me.role !== 'admin') {
    showToast('Apenas administradores podem aceder a esta área.', 'warning');
    return navigateTo('dashboard');
  }
  const data = await api('GET', '/users/');
  const tbody = document.getElementById('users-tbody');
  if (!tbody) return;
  tbody.innerHTML = data.utilizadores.map(u => `
    <tr>
      <td>${u.id}</td><td><strong>${escHtml(u.username)}</strong></td>
      <td><select onchange="alterarPerfil(${u.id}, this.value)" style="padding:6px;">
        <option value="user" ${u.role==='user'?'selected':''}>Utilizador</option>
        <option value="admin" ${u.role==='admin'?'selected':''}>Administrador</option>
      </select></td>
      <td>${formatDate(u.criado_em)}</td>
      <td style="text-align:center;">
        <button class="btn btn-ghost btn-sm" onclick="alterarSenhaUtilizador(${u.id})">Senha</button>
        ${u.id !== me.user.id ? `<button class="btn btn-danger btn-sm" onclick="eliminarUtilizador(${u.id})">Eliminar</button>` : ''}
      </td>
    </tr>`).join('');
}

function abrirModalUtilizador() {
  if (!requireAdmin()) return;
  setVal('user-username',''); setVal('user-password',''); setVal('user-role','user');
  openModal('modal-utilizador');
}
async function criarUtilizador() {
  if (!requireAdmin()) return;
  const body={username:getVal('user-username').trim(),password:getVal('user-password'),role:getVal('user-role')};
  await api('POST','/users/',body);
  closeModal('modal-utilizador'); showToast('Utilizador criado.','success'); loadUtilizadores();
}
async function alterarPerfil(id, role) {
  if (!requireAdmin()) return;
  if (currentUser && id === currentUser.id) {
    showToast('Não podes alterar o teu próprio perfil.', 'warning');
    await loadUtilizadores();
    return;
  }
  await api('PATCH', `/users/${id}`, {role});
  showToast('Perfil atualizado.','success');
}
async function alterarSenhaUtilizador(id) {
  if (!requireAdmin()) return;
  const password=prompt('Nova senha (mínimo 6 caracteres):');
  if (password === null) return;
  await api('PATCH', `/users/${id}`, {password});
  showToast('Senha alterada.','success');
}
async function eliminarUtilizador(id) {
  if (!requireAdmin()) return;
  if (!confirm('Eliminar este utilizador?')) return;
  await api('DELETE', `/users/${id}`);
  showToast('Utilizador eliminado.','success'); loadUtilizadores();
}

// ══════════════════════════════════════════════════════
// UTILITÁRIOS
// ══════════════════════════════════════════════════════
const setText = (id, val) => {
  const el = document.getElementById(id);
  if (el) el.textContent = val;
};
const getVal = id => document.getElementById(id)?.value ?? '';
const setVal = (id, val) => { const el = document.getElementById(id); if (el) el.value = val; };
const escHtml = s => String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;');
const formatDate = iso => {
  const d = new Date(iso);
  return d.toLocaleString('pt-PT', { day:'2-digit', month:'2-digit', hour:'2-digit', minute:'2-digit' });
};

// ══════════════════════════════════════════════════════
// PAGINAÇÃO
// ══════════════════════════════════════════════════════
function renderPagination(containerId, currentPage, totalPages, onPageChange) {
  const container = document.getElementById(containerId);
  if (!container) return;

  let html = '';
  const funcName = onPageChange.name;

  if (currentPage > 1) {
    html += `<button class="btn btn-ghost btn-sm" onclick="${funcName}(1)">Primeira</button>`;
    html += `<button class="btn btn-ghost btn-sm" onclick="${funcName}(${currentPage - 1})">Anterior</button>`;
  }

  html += `<span class="page-info" style="margin: 0 10px; font-size: 0.85rem; color: var(--text-muted);">Página ${currentPage} de ${totalPages}</span>`;

  if (currentPage < totalPages) {
    html += `<button class="btn btn-ghost btn-sm" onclick="${funcName}(${currentPage + 1})">Próxima</button>`;
    html += `<button class="btn btn-ghost btn-sm" onclick="${funcName}(${totalPages})">Última</button>`;
  }

  container.innerHTML = html;
}

// ══════════════════════════════════════════════════════
// INIT
// ══════════════════════════════════════════════════════
document.addEventListener('DOMContentLoaded', async () => {
  document.querySelectorAll('.nav-item').forEach(el => {
    el.addEventListener('click', event => {
      event.preventDefault();
      navigateTo(el.dataset.page);
    });
  });

  document.querySelectorAll('.modal-overlay, .modal').forEach(overlay => {
    overlay.addEventListener('click', e => {
      if (e.target === overlay && overlay.id !== 'modal-login') {
        overlay.classList.remove('open');
      }
    });
  });

  if (await checkAuth()) {
    await navigateTo('dashboard');
  } else {
    navigateTo('login');
  }
});