// ===== TEAM COLORS =====
const TEAM_COLORS = {
  'MIA': '#98002E', 'CHO': '#00788C', 'OKC': '#EF3B24', 'ORL': '#0077C0',
  'DET': '#C8102E', 'WAS': '#002B5C', 'IND': '#FDBB30', 'NYK': '#F58426',
  'CLE': '#860038', 'MIL': '#00471B', 'PHO': '#1D1160', 'MIN': '#0C2340',
  'PHI': '#006BB6', 'DEN': '#0E2240', 'SAS': '#C4CED4', 'SAC': '#5A2D82',
  'CHI': '#CE1141', 'BOS': '#007A33', 'GSW': '#1D428A', 'LAL': '#552583',
  'DAL': '#00538C', 'HOU': '#CE1141', 'MEM': '#5D76A9', 'NOP': '#C8102E',
  'UTA': '#002B5C', 'POR': '#E60A41', 'LAC': '#1D428A', 'ATL': '#E31837',
  'BRK': '#000000', 'TOR': '#CE1141',
};

const TEAM_NAMES_CN = {
  'MIA': '热火', 'CHO': '黄蜂', 'OKC': '雷霆', 'ORL': '魔术',
  'DET': '活塞', 'WAS': '奇才', 'IND': '步行者', 'NYK': '尼克斯',
  'CLE': '骑士', 'MIL': '雄鹿', 'PHO': '太阳', 'MIN': '森林狼',
  'PHI': '76人', 'DEN': '掘金', 'SAS': '马刺', 'SAC': '国王',
  'CHI': '公牛', 'BOS': '凯尔特人', 'GSW': '勇士', 'LAL': '湖人',
  'DAL': '独行侠', 'HOU': '火箭', 'MEM': '灰熊', 'NOP': '鹈鹕',
  'UTA': '爵士', 'POR': '开拓者', 'LAC': '快船', 'ATL': '老鹰',
  'BRK': '篮网', 'TOR': '猛龙',
};

// ===== DATE HELPERS =====
function formatDateCN(dateStr) {
  if (!dateStr || dateStr.length !== 8) return dateStr;
  return `${dateStr.slice(0,4)}年${dateStr.slice(4,6)}月${dateStr.slice(6)}日`;
}

function formatDateForInput(date) {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, '0');
  const d = String(date.getDate()).padStart(2, '0');
  return `${y}${m}${d}`;
}

function getTodayStr() { return formatDateForInput(new Date()); }
function getYesterdayStr() {
  const d = new Date(); d.setDate(d.getDate() - 1);
  return formatDateForInput(d);
}

// ===== QUICK DATE BUTTONS =====
function buildQuickDates() {
  const container = document.getElementById('quickDates');
  const today = new Date();
  const dates = [];

  for (let i = 0; i < 7; i++) {
    const d = new Date(today);
    d.setDate(d.getDate() - i);
    dates.push({
      label: i === 0 ? '今天' : i === 1 ? '昨天' : `${d.getMonth()+1}/${d.getDate()}`,
      value: formatDateForInput(d),
    });
  }

  container.innerHTML = dates.map(d =>
    `<button class="quick-btn" onclick="setDate('${d.value}')">${d.label}</button>`
  ).join('');
}

function setDate(val) {
  document.getElementById('dateInput').value = val;
  searchDate();
}

// ===== CORE API CALL =====
async function fetchGames(dateStr) {
  setLoading(true, '正在连接服务器...');
  try {
    const res = await fetch(`/api/games/${dateStr}`);
    const json = await res.json();
    if (!res.ok) throw new Error(json.error || '请求失败');
    return json;
  } finally {
    setLoading(false);
  }
}

// ===== MAIN RENDER =====
async function searchDate() {
  const input = document.getElementById('dateInput').value.trim();
  if (!input || input.length !== 8) {
    alert('请输入8位日期，格式：YYYYMMDD');
    return;
  }

  const statusBar = document.getElementById('statusBar');
  const errorBox = document.getElementById('errorBox');
  const content = document.getElementById('content');
  const searchBtn = document.getElementById('searchBtn');

  statusBar.style.display = 'flex';
  errorBox.innerHTML = '';
  content.innerHTML = '';
  searchBtn.disabled = true;

  setStatus('loading', `正在加载 ${formatDateCN(input)} 的数据...`, '');
  setLoading(true, '正在获取比赛数据...');

  try {
    const result = await fetchGames(input);
    const games = result.data;

    if (!games || games.length === 0) {
      content.innerHTML = `
        <div class="empty-state">
          <div class="empty-icon">🏀</div>
          <div class="empty-title">暂无比赛</div>
          <p>${formatDateCN(input)} 没有NBA比赛</p>
        </div>`;
      setStatus('error', `0 场比赛`, '');
      return;
    }

    const dateLabel = formatDateCN(input);
    const cacheNote = result.cached ? '' : ' (新爬取)';

    content.innerHTML = `<div class="games-grid" id="gamesGrid"></div>`;
    const grid = document.getElementById('gamesGrid');

    let gameCount = 0;
    for (const game of games) {
      if (!game.players || game.players.length === 0) continue;
      gameCount++;
      const card = buildGameCard(game, gameCount);
      grid.insertAdjacentHTML('beforeend', card);
    }

    setStatus('active', dateLabel, `${gameCount} 场比赛${cacheNote}`);
    document.getElementById('gameCount').textContent = cacheNote ? '🆕 新数据' : '📦 缓存数据';

  } catch (err) {
    errorBox.innerHTML = `<div class="error-box"><strong>加载失败</strong>${err.message}</div>`;
    setStatus('error', '加载失败', err.message);
  } finally {
    searchBtn.disabled = false;
    setLoading(false);
  }
}

// ===== GAME CARD =====
function buildGameCard(game, idx) {
  const title = game.title || '';
  // Parse "Phoenix Suns at Milwaukee Bucks Box Score, March 10, 2026"
  let awayTeam = '', homeTeam = '', awayAbbr = '', homeAbbr = '';
  const parts = title.split(' at ');
  if (parts.length === 2) {
    awayTeam = parts[0].trim();
    const homePart = parts[1].split(' Box Score')[0].trim();
    homeTeam = homePart;
  } else {
    awayTeam = '客队'; homeTeam = '主队';
  }

  // Group players by team
  const teams = {};
  for (const p of game.players) {
    const abbr = p.team_abbr;
    if (!teams[abbr]) teams[abbr] = [];
    teams[abbr].push(p);
  }

  const abbrs = Object.keys(teams);
  if (abbrs.length < 2) {
    awayAbbr = abbrs[0] || 'UNK'; homeAbbr = abbrs[0] || 'UNK';
    awayTeam = TEAM_NAMES_CN[awayAbbr] || awayTeam;
    homeTeam = TEAM_NAMES_CN[homeAbbr] || homeTeam;
  } else {
    awayAbbr = abbrs[0]; homeAbbr = abbrs[1];
    awayTeam = TEAM_NAMES_CN[awayAbbr] || awayTeam;
    homeTeam = TEAM_NAMES_CN[homeAbbr] || homeTeam;
  }

  // Get scores from player totals (used when API scores not available)
  const getTeamPts = (abbr) => {
    const pts = teams[abbr]
      ?.filter(p => p.played)
      .reduce((s, p) => s + (parseInt(p.pts) || 0), 0);
    return pts || 0;
  };

  // Get scores - use API scores if available (ESPN data), otherwise sum player points (BBR data)
  // Use unary plus for more robust number conversion
  const awayPts = game.away_score ? +game.away_score : getTeamPts(awayAbbr);
  const homePts = game.home_score ? +game.home_score : getTeamPts(homeAbbr);
  const awayWin = awayPts > homePts;

  // Use team names from API if available
  if (game.teams && game.teams.length >= 2) {
    awayTeam = game.teams[0].name || awayTeam;
    homeTeam = game.teams[1].name || homeTeam;
    awayAbbr = game.teams[0].abbr || awayAbbr;
    homeAbbr = game.teams[1].abbr || homeAbbr;
  }

  // Initial vs expanded state
  const delay = idx * 0.08;

  return `
  <div class="game-card" id="card-${idx}" style="animation-delay: ${delay}s" onclick="toggleCard(${idx})">
    <div class="game-header">
      <div class="team-block away">
        <div class="team-icon" style="border-color: ${TEAM_COLORS[awayAbbr] || 'var(--border)'}">
          ${awayAbbr}
        </div>
        <div>
          <div class="team-name">${awayTeam}</div>
          <div class="team-name-en">${awayAbbr}</div>
        </div>
      </div>

      <div class="score-block">
        <span class="score ${awayWin ? 'winner' : 'loser'}">${awayPts}</span>
        <span class="score-divider">—</span>
        <span class="score ${!awayWin ? 'winner' : 'loser'}">${homePts}</span>
      </div>

      <div class="team-block home">
        <div class="team-icon" style="border-color: ${TEAM_COLORS[homeAbbr] || 'var(--border)'}">
          ${homeAbbr}
        </div>
        <div>
          <div class="team-name">${homeTeam}</div>
          <div class="team-name-en">${homeAbbr}</div>
        </div>
      </div>

      <div class="expand-icon" id="expandIcon-${idx}">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <polyline points="6 9 12 15 18 9"/>
        </svg>
      </div>
    </div>

    <div class="players-section" id="players-${idx}">
      ${buildTeamSection(awayAbbr, teams[awayAbbr] || [])}
      ${buildTeamSection(homeAbbr, teams[homeAbbr] || [])}
    </div>
  </div>`;
}

function buildTeamSection(abbr, players) {
  const cnName = TEAM_NAMES_CN[abbr] || abbr;
  // Sort: played first, then DNP
  const sorted = [...players].sort((a, b) => {
    if (a.played && !b.played) return -1;
    if (!a.played && b.played) return 1;
    return 0;
  });

  const rows = sorted.map(p => buildPlayerRow(p)).join('');

  return `
  <div class="team-section">
    <div class="team-section-header">
      <div class="team-section-name">${cnName} (${abbr})</div>
      <div class="team-section-line"></div>
    </div>
    <table class="stats-table">
      <thead>
        <tr>
          <th>#</th>
          <th>球员</th>
          <th>时间</th>
          <th>得分</th>
          <th>篮板</th>
          <th>助攻</th>
          <th>投篮</th>
          <th>三分</th>
          <th>罚球</th>
          <th>正负</th>
          <th>状态</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>
  </div>`;
}

function buildPlayerRow(p) {
  // If played is explicitly false, or mp contains 'did not'/'dnp', mark as DNP
  // If played is undefined but mp exists and is valid time format, they played
  const hasValidTime = p.mp && !/did not|dnp/i.test(p.mp) && p.mp.includes(':');
  const isDNP = p.played === false || (p.mp && /did not|dnp/i.test(p.mp)) || (!p.played && !hasValidTime);
  const rowClass = isDNP ? 'dnp-row' : '';
  const cnName = p.name_cn || p.name_en;

  const mp = isDNP ? (p.mp || '-') : (p.mp || '-');
  const pts = isDNP ? '-' : (p.pts || '-');
  const reb = isDNP ? '-' : (p.reb || '-');
  const ast = isDNP ? '-' : (p.ast || '-');
  const fg  = isDNP ? '-' : (p.fg || '-');
  const t3  = isDNP ? '-' : (p['3pt'] || '-');
  const ft  = isDNP ? '-' : (p.ft || '-');
  const pm  = isDNP ? '-' : formatPM(p.plus_minus);

  const pmClass = isDNP ? '' : getPMClass(p.plus_minus);
  const statusLabel = isDNP ? '未出场' : '出场';
  const statusStyle = isDNP ? '' : 'color: var(--plus)';

  return `
  <tr class="${rowClass}">
    <td></td>
    <td>
      <span class="player-name clickable" onclick="goToPlayer('${p.name_en.replace(/'/g, "\\'")}')">${cnName}</span>
      <span class="player-name-cn clickable" onclick="goToPlayer('${p.name_en.replace(/'/g, "\\'")}')">${p.name_en}</span>
    </td>
    <td class="mp-cell">${mp}</td>
    <td class="stat-cell">${pts}</td>
    <td class="stat-cell">${reb}</td>
    <td class="stat-cell">${ast}</td>
    <td class="stat-cell">${fg}</td>
    <td class="stat-cell">${t3}</td>
    <td class="stat-cell">${ft}</td>
    <td class="${pmClass}">${pm}</td>
    <td style="font-size:11px;${statusStyle}">${statusLabel}</td>
  </tr>`;
}

function formatPM(v) {
  if (!v || v === '-') return '-';
  const n = parseFloat(v);
  if (isNaN(n)) return '-';
  return (n > 0 ? '+' : '') + n;
}

function getPMClass(v) {
  if (!v) return 'pm-zero';
  const n = parseFloat(v);
  if (isNaN(n)) return 'pm-zero';
  return n > 0 ? 'pm-plus' : n < 0 ? 'pm-minus' : 'pm-zero';
}

// ===== TOGGLE CARD =====
function toggleCard(idx) {
  const card = document.getElementById(`card-${idx}`);
  card.classList.toggle('expanded');
}

// ===== UI HELPERS =====
function setStatus(type, text, sub) {
  const dot = document.getElementById('statusDot');
  dot.className = `status-dot ${type}`;
  document.getElementById('statusText').textContent = text;
}

function setLoading(visible, status) {
  const overlay = document.getElementById('loadingOverlay');
  overlay.classList.toggle('visible', visible);
  if (status) document.getElementById('loaderStatus').textContent = status;
}

// ===== PLAYER COMPARISON =====
let compareMode = false;
let playerAData = null;
let playerBData = null;

function enterCompareMode() {
  const btn = document.getElementById('compareBtn');
  if (!compareMode) {
    // Enter compare mode
    compareMode = true;
    btn.classList.add('active');
    btn.textContent = '取消对比';

    // playerBData = null; // Keep playerBData if exists

    // Show comparison selector - handles both cases
    showCompareSelector();
  } else {
    exitCompareMode();
  }
}

function exitCompareMode() {
  compareMode = false;
  // Don't clear playerAData - return to single player view
  playerBData = null;
  pendingCompareA = null;
  pendingCompareB = null;

  const btn = document.getElementById('compareBtn');
  btn.classList.remove('active');
  btn.textContent = '对比';

  // Hide compare view, show normal player view
  document.querySelector('.compare-view')?.classList.remove('active');
  document.querySelector('.player-profile')?.classList.add('active');
}

// Show comparison selector - unified view for selecting both players
function showCompareSelector() {
  const content = document.getElementById('playerContent');

  // Determine which slot to fill next
  const nextSlot = !pendingCompareA ? 'A' : (!pendingCompareB ? 'B' : null);
  const bothSelected = pendingCompareA && pendingCompareB;

  const slotAContent = pendingCompareA ? `
    <div class="player-avatar-lg">${getInitials(pendingCompareA)}</div>
    <div class="player-name-lg">${pendingCompareA}</div>
    <div class="player-name-cn-lg">${getCnName(pendingCompareA) || ''}</div>
    <div class="player-slot-change" onclick="changeCompareSlot('A')">更换</div>
  ` : `
    <div class="player-slot-plus">+</div>
    <div class="player-slot-hint">选择球员A</div>
  `;

  const slotBContent = pendingCompareB ? `
    <div class="player-avatar-lg">${getInitials(pendingCompareB)}</div>
    <div class="player-name-lg">${pendingCompareB}</div>
    <div class="player-name-cn-lg">${getCnName(pendingCompareB) || ''}</div>
    <div class="player-slot-change" onclick="changeCompareSlot('B')">更换</div>
  ` : `
    <div class="player-slot-plus">+</div>
    <div class="player-slot-hint">选择球员B</div>
  `;

  const html = `
    <div class="compare-view active">
      <div class="compare-header">
        <div class="compare-title">球员数据对比</div>
        <button class="compare-close" onclick="exitCompareMode()">关闭</button>
      </div>

      <div class="compare-selected-players">
        <div class="compare-player-slot ${pendingCompareA ? 'selected' : 'empty'}" id="slotA">
          ${slotAContent}
        </div>
        <div class="compare-vs">VS</div>
        <div class="compare-player-slot ${pendingCompareB ? 'selected' : 'empty'}" id="slotB">
          ${slotBContent}
        </div>
      </div>

      ${!bothSelected ? `
      <div class="compare-selector" style="margin-top:24px;">
        <div class="compare-selector-label" id="selectorLabel">${nextSlot === 'A' ? '选择球员A' : '选择球员B'}</div>
        <div style="position:relative;">
          <input type="text" class="player-search-input" id="compareInput"
                 placeholder="输入球员名字，例如 LeBron James 或 詹姆斯"
                 autocomplete="off" spellcheck="false"/>
          <div class="autocomplete-dropdown" id="autocompleteDropdownCompare"></div>
        </div>
        <button class="search-btn" onclick="addComparePlayer()" style="margin-top:12px;">添加</button>
      </div>
      ` : `
      <div class="compare-selector" style="margin-top:24px;">
        <div style="text-align:center;color:var(--text-dim);margin-bottom:12px;">
          已选择 ${pendingCompareA} VS ${pendingCompareB}
        </div>
        <button class="search-btn" onclick="fetchCompareData()" style="margin-top:12px;width:100%;">开始对比</button>
      </div>
      `}
    </div>
  `;

  content.innerHTML = html;

  if (!bothSelected) {
    activeCompareSlot = nextSlot;
    updateSelectorLabel();

    // Add input listeners
    const compareInput = document.getElementById('compareInput');
    const dropdown = document.getElementById('autocompleteDropdownCompare');

    compareInput.addEventListener('input', (e) => {
      const query = e.target.value.trim();
      if (query.length < 2) {
        dropdown.classList.remove('show');
        return;
      }
      clearTimeout(compareSearchTimeout);
      compareSearchTimeout = setTimeout(async () => {
        try {
          const res = await fetch(`/api/player/search?q=${encodeURIComponent(query)}`);
          const json = await res.json();
          showCompareAutocompleteFromSelector(json.results || []);
        } catch (err) {
          dropdown.classList.remove('show');
        }
      }, 200);
    });

    compareInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        dropdown.classList.remove('show');
        addComparePlayer();
      }
    });

    compareInput.addEventListener('blur', () => {
      setTimeout(() => dropdown.classList.remove('show'), 200);
    });

    compareInput.focus();
  }
}

function changeCompareSlot(slot) {
  activeCompareSlot = slot;
  updateSelectorLabel();
  const input = document.getElementById('compareInput');
  if (input) {
    input.value = '';
    input.focus();
  }
}

function addComparePlayer() {
  const input = document.getElementById('compareInput');
  const query = input?.value.trim();
  if (!query) return;

  if (activeCompareSlot === 'A') {
    pendingCompareA = query;
  } else {
    pendingCompareB = query;
  }

  // Switch to other slot
  activeCompareSlot = activeCompareSlot === 'A' ? 'B' : 'A';
  showCompareSelector();
}

let activeCompareSlot = 'A';
let compareSearchTimeout = null;

function focusCompareInput(slot) {
  activeCompareSlot = slot;
  updateSelectorLabel();
  document.getElementById('compareInput')?.focus();
}

function updateSelectorLabel() {
  const label = document.getElementById('selectorLabel');
  if (label) {
    label.textContent = activeCompareSlot === 'A' ? '选择球员A' : '选择球员B';
  }
}

function showCompareAutocompleteFromSelector(results) {
  const dropdown = document.getElementById('autocompleteDropdownCompare');
  if (!dropdown) return;

  if (results.length === 0) {
    dropdown.classList.remove('show');
    return;
  }

  dropdown.innerHTML = results.slice(0, 8).map(r => {
    const cnName = getCnName(r.en) || '';
    return `<div class="autocomplete-item" onclick="selectCompareFromSelector('${r.en.replace(/'/g, "\\'")}')">
      <span class="autocomplete-en">${r.en}</span>
      ${cnName ? `<span class="autocomplete-cn">${cnName}</span>` : ''}
    </div>`;
  }).join('');

  dropdown.classList.add('show');
}

// Store pending player names before fetching data
let pendingCompareA = null;
let pendingCompareB = null;

function selectCompareFromSelector(playerName) {
  const input = document.getElementById('compareInput');
  const dropdown = document.getElementById('autocompleteDropdownCompare');

  if (input) input.value = playerName;
  if (dropdown) dropdown.classList.remove('show');

  addComparePlayer();
}

async function fetchCompareData() {
  // Both players must be selected
  if (!pendingCompareA || !pendingCompareB) {
    return;
  }

  const content = document.getElementById('playerContent');

  // Show loading state
  content.innerHTML = `<div class="player-loading">
    <div style="margin-bottom:8px;font-size:16px;">正在加载 ${pendingCompareA} 和 ${pendingCompareB} 的数据...</div>
    <div style="font-size:12px;color:var(--text-dim);" id="compareLoadStatus">准备中...</div>
  </div>`;

  // Start status bar polling
  startStatusPolling();

  // Fetch both players in parallel
  const [resA, resB] = await Promise.all([
    fetch(`/api/player/async/${encodeURIComponent(pendingCompareA)}`),
    fetch(`/api/player/async/${encodeURIComponent(pendingCompareB)}`)
  ]);

  const [jsonA, jsonB] = await Promise.all([resA.json(), resB.json()]);

  const isUrlPattern = (name) => !name || name.includes('www.') || name.includes('.com') || name.includes('basketball-reference');

  let jobACompleted = false;
  let jobBCompleted = false;

  // Poll for player A
  if (jsonA.status === 'cached' && jsonA.data) {
    // Validate cached data
    const metaA = jsonA.data.meta || {};
    if (isUrlPattern(metaA.name_en)) {
      stopStatusPolling();
      content.innerHTML = `<div class="error-box"><strong>数据加载失败</strong>球员信息格式错误，请尝试刷新页面后重试。</div>
        <div style="margin-top:12px;text-align:center;">
          <button class="search-btn" onclick="exitCompareMode(); switchTab('compare');">重新选择球员</button>
        </div>`;
      return;
    }
    playerAData = jsonA.data;
    jobACompleted = true;
  } else if (jsonA.job_id) {
    updateCompareLoadStatus(`正在加载 ${pendingCompareA}...`);
    playerAData = await pollForJobResultWithProgress(jsonA.job_id, pendingCompareA, () => jobACompleted);
    jobACompleted = true;
  }

  // Poll for player B
  if (jsonB.status === 'cached' && jsonB.data) {
    // Validate cached data
    const metaB = jsonB.data.meta || {};
    if (isUrlPattern(metaB.name_en)) {
      stopStatusPolling();
      content.innerHTML = `<div class="error-box"><strong>数据加载失败</strong>球员信息格式错误，请尝试刷新页面后重试。</div>
        <div style="margin-top:12px;text-align:center;">
          <button class="search-btn" onclick="exitCompareMode(); switchTab('compare');">重新选择球员</button>
        </div>`;
      return;
    }
    playerBData = jsonB.data;
    jobBCompleted = true;
  } else if (jsonB.job_id) {
    updateCompareLoadStatus(`正在加载 ${pendingCompareB}...`);
    playerBData = await pollForJobResultWithProgress(jsonB.job_id, pendingCompareB, () => jobBCompleted);
    jobBCompleted = true;
  }

  stopStatusPolling();

  // Show compare view
  if (playerAData && playerBData) {
    pendingCompareA = null;
    pendingCompareB = null;
    showCompareView();
  } else {
    content.innerHTML = `<div class="error-box"><strong>加载失败</strong>请重试</div>`;
  }
}

async function pollForJobResult(jobId) {
  while (true) {
    try {
      const res = await fetch(`/api/player/job/${jobId}`);
      const job = await res.json();

      if (job.status === 'completed' && job.data) {
        return job.data;
      } else if (job.status === 'failed') {
        return null;
      }

      await new Promise(r => setTimeout(r, 1000));
    } catch (err) {
      return null;
    }
  }
}

function updateCompareLoadStatus(message) {
  const el = document.getElementById('compareLoadStatus');
  if (el) el.textContent = message;
}

async function pollForJobResultWithProgress(jobId, playerName, isCompleted) {
  while (true) {
    try {
      const res = await fetch(`/api/player/job/${jobId}`);
      const job = await res.json();

      if (job.status === 'completed' && job.data) {
        // Validate data before returning
        const meta = job.data.meta || {};
        const isUrlPattern = (name) => !name || name.includes('www.') || name.includes('.com') || name.includes('basketball-reference');
        if (isUrlPattern(meta.name_en)) {
          return null; // Data corrupted
        }
        return job.data;
      } else if (job.status === 'failed') {
        return null;
      } else if (job.status === 'completed' && !job.data) {
        // Job completed but no data - scrape likely failed silently
        return null;
      }

      // Update status with progress info
      if (job.status === 'scraping') {
        const stageMsg = job.stage_message || '抓取中';
        const est = job.estimated_remaining ? ` | 约${job.estimated_remaining}秒` : '';
        updateCompareLoadStatus(`${playerName}: ${stageMsg}${est}`);
      }

      await new Promise(r => setTimeout(r, 1500));
    } catch (err) {
      return null;
    }
  }
}

// When user clicks confirm button after both players are selected
function confirmCompareSelection() {
  // First set the current input value
  const input = document.getElementById('compareInput');
  const query = input?.value.trim();
  if (query) {
    if (activeCompareSlot === 'A') {
      pendingCompareA = query;
    } else {
      pendingCompareB = query;
    }
  }

  // Then fetch data for both
  fetchCompareData();
}

let compareSearchTimeoutA = null;
let compareSearchTimeoutB = null;

function showCompareAutocomplete(slot, results) {
  const dropdownId = slot === 'A' ? 'autocompleteDropdownA' : 'autocompleteDropdownB';
  const inputId = slot === 'A' ? 'compareInputA' : 'compareInputB';
  const dropdown = document.getElementById(dropdownId);
  const input = document.getElementById(inputId);

  if (!dropdown || !input) return;

  if (results.length === 0) {
    dropdown.classList.remove('show');
    return;
  }

  dropdown.innerHTML = results.slice(0, 8).map(r => {
    const cnName = getCnName(r.en) || '';
    return `<div class="autocomplete-item" onclick="selectComparePlayer('${slot}', '${r.en.replace(/'/g, "\\'")}')">
      <span class="autocomplete-en">${r.en}</span>
      ${cnName ? `<span class="autocomplete-cn">${cnName}</span>` : ''}
    </div>`;
  }).join('');

  dropdown.classList.add('show');
}

function selectComparePlayer(slot, playerName) {
  const inputId = slot === 'A' ? 'compareInputA' : 'compareInputB';
  const input = document.getElementById(inputId);
  const dropdownId = slot === 'A' ? 'autocompleteDropdownA' : 'autocompleteDropdownB';
  const dropdown = document.getElementById(dropdownId);

  if (input) input.value = playerName;
  if (dropdown) dropdown.classList.remove('show');

  startCompareSearch(slot);
}

async function startCompareSearch(slot) {
  const inputId = slot === 'A' ? 'compareInputA' : 'compareInputB';
  const input = document.getElementById(inputId);
  if (!input) return;

  const query = input.value.trim();
  if (!query) return;

  const content = document.getElementById('playerContent');

  // Show loading state with player name
  content.innerHTML = `<div class="player-loading">
    <div style="margin-bottom:8px;font-size:16px;">正在加载 ${query}...</div>
    <div style="font-size:12px;color:var(--text-dim);">数据加载中，请稍候</div>
  </div>`;

  try {
    // Use async API for comparison searches too
    const asyncUrl = `/api/player/async/${encodeURIComponent(query)}`;
    const asyncRes = await fetch(asyncUrl);
    const asyncJson = await asyncRes.json();

    if (!asyncRes.ok) {
      content.innerHTML = `<div class="error-box"><strong>未找到球员</strong>${asyncJson.error || ''}</div>`;
      return;
    }

    // If cached, data is returned directly
    if (asyncJson.status === 'cached' && asyncJson.data) {
      if (slot === 'A') {
        playerAData = asyncJson.data;
        showPlayerAPreview();
      } else {
        playerBData = asyncJson.data;
        showCompareView();
      }
      return;
    }

    // Otherwise, poll for job completion
    if (asyncJson.job_id) {
      await pollCompareJobStatus(asyncJson.job_id, query, slot);
    }
  } catch (err) {
    content.innerHTML = `<div class="error-box"><strong>加载失败</strong>${err.message}</div>`;
  }
}

function showPlayerAPreview() {
  const content = document.getElementById('playerContent');
  const meta = playerAData.meta || {};

  // Validate - if name looks like a URL, data is corrupted
  const isUrlPattern = (name) => !name || name.includes('www.') || name.includes('.com') || name.includes('basketball-reference');
  if (isUrlPattern(meta.name_en)) {
    content.innerHTML = `<div class="error-box"><strong>数据加载失败</strong>球员信息格式错误，请尝试刷新页面后重试。</div>
      <div style="margin-top:12px;text-align:center;">
        <button class="search-btn" onclick="exitCompareMode(); switchTab('compare');">重新选择球员</button>
      </div>`;
    return;
  }

  const ct = playerAData.career_totals || {};

  content.innerHTML = `
    <div class="compare-view active">
      <div class="compare-header">
        <div class="compare-title">球员数据对比</div>
        <button class="compare-close" onclick="exitCompareMode()">关闭</button>
      </div>

      <div class="compare-selected-players">
        <div class="compare-player-slot selected">
          <div class="player-avatar-lg">${getInitials(meta.name_en || '')}</div>
          <div class="player-name-lg">${meta.name_en || 'N/A'}</div>
          <div class="player-name-cn-lg">${getCnName(meta.name_en || '')}</div>
          <div class="player-quick-stats">
            ${ct.games ? `<span>${ct.games}场</span>` : ''}
            ${ct.ppg ? `<span>${ct.ppg}分</span>` : ''}
            ${ct.rpg ? `<span>${ct.rpg}板</span>` : ''}
            ${ct.apg ? `<span>${ct.apg}助</span>` : ''}
          </div>
        </div>
        <div class="compare-vs">VS</div>
        <div class="compare-player-slot empty">
          <div class="player-slot-plus" id="playerBPlus">+</div>
          <div class="player-slot-hint">选择第二个球员</div>
        </div>
      </div>

      <div class="compare-selector" style="margin-top:24px;">
        <div class="compare-selector-label">输入第二个球员名字</div>
        <div style="position:relative;">
          <input type="text" class="player-search-input" id="compareInputB"
                 placeholder="输入球员名字，例如 Stephen Curry"
                 autocomplete="off" spellcheck="false"/>
          <div class="autocomplete-dropdown" id="autocompleteDropdownB"></div>
        </div>
        <button class="search-btn" onclick="startCompareSearch('B')" style="margin-top:12px;">确认</button>
      </div>
    </div>
  `;

  // Add autocomplete listener for compare input B
  const compareInputB = document.getElementById('compareInputB');
  const dropdownB = document.getElementById('autocompleteDropdownB');

  compareInputB.addEventListener('input', (e) => {
    const query = e.target.value.trim();
    if (query.length < 2) {
      dropdownB.classList.remove('show');
      return;
    }
    clearTimeout(compareSearchTimeoutB);
    compareSearchTimeoutB = setTimeout(async () => {
      try {
        const res = await fetch(`/api/player/search?q=${encodeURIComponent(query)}`);
        const json = await res.json();
        showCompareAutocomplete('B', json.results || []);
      } catch (err) {
        dropdownB.classList.remove('show');
      }
    }, 200);
  });

  compareInputB.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
      dropdownB.classList.remove('show');
      startCompareSearch('B');
    }
  });

  compareInputB.addEventListener('blur', () => {
    setTimeout(() => dropdownB.classList.remove('show'), 200);
  });

  compareInputB.focus();
}

async function pollCompareJobStatus(jobId, playerName, slot) {
  const content = document.getElementById('playerContent');
  let pollInterval = null;

  const isUrlPattern = (name) => !name || name.includes('www.') || name.includes('.com') || name.includes('basketball-reference');

  const poll = async () => {
    try {
      const res = await fetch(`/api/player/job/${jobId}`);
      const job = await res.json();

      if (job.status === 'completed' && job.data) {
        // Validate data - if name looks like URL, data is corrupted
        const meta = job.data.meta || {};
        if (isUrlPattern(meta.name_en)) {
          if (pollInterval) clearInterval(pollInterval);
          content.innerHTML = `<div class="error-box"><strong>数据加载失败</strong>球员信息格式错误，请尝试刷新页面后重试。</div>
            <div style="margin-top:12px;text-align:center;">
              <button class="search-btn" onclick="exitCompareMode(); switchTab('compare');">重新选择球员</button>
            </div>`;
          return;
        }

        if (pollInterval) clearInterval(pollInterval);
        if (slot === 'A') {
          playerAData = job.data;
          showPlayerAPreview();
        } else {
          playerBData = job.data;
          showCompareView();
        }
      } else if (job.status === 'failed') {
        if (pollInterval) clearInterval(pollInterval);
        content.innerHTML = `<div class="error-box"><strong>抓取失败</strong>${job.error || '未知错误'}</div>`;
      } else if (job.status === 'completed' && !job.data) {
        // Job completed but no data - likely scrape failed silently
        if (pollInterval) clearInterval(pollInterval);
        content.innerHTML = `<div class="error-box"><strong>抓取失败</strong>未能获取到球员数据，请重试。</div>
          <div style="margin-top:12px;text-align:center;">
            <button class="search-btn" onclick="exitCompareMode(); switchTab('compare');">重新选择球员</button>
          </div>`;
      }
      // Otherwise keep polling
    } catch (err) {
      if (pollInterval) clearInterval(pollInterval);
      content.innerHTML = `<div class="error-box"><strong>加载失败</strong>${err.message}</div>`;
    }
  };

  // Initial poll
  await poll();

  // Set up interval if still active
  pollInterval = setInterval(poll, 1500);
}

function showCompareView() {
  if (!playerAData || !playerBData) return;

  const content = document.getElementById('playerContent');

  const metaA = playerAData.meta || {};
  const metaB = playerBData.meta || {};

  // Validate - if name looks like a URL, data is corrupted
  const isUrlPattern = (name) => !name || name.includes('www.') || name.includes('.com') || name.includes('basketball-reference');
  if (isUrlPattern(metaA.name_en) || isUrlPattern(metaB.name_en)) {
    content.innerHTML = `<div class="error-box"><strong>数据加载失败</strong>球员信息格式错误，请尝试刷新页面后重试。如果问题持续，请联系支持。</div>
      <div style="margin-top:12px;text-align:center;">
        <button class="search-btn" onclick="exitCompareMode(); switchTab('compare');">重新选择球员</button>
      </div>`;
    return;
  }

  const ctA = playerAData.career_totals || {};
  const ctB = playerBData.career_totals || {};
  const perA = playerAData.per_game || [];
  const perB = playerBData.per_game || [];

  // Calculate peak stats (best season per game)
  const peakA = getPeakStats(perA);
  const peakB = getPeakStats(perB);

  const html = `
    <div class="compare-view active">
      <div class="compare-header">
        <div class="compare-title">球员数据对比</div>
        <button class="compare-close" onclick="exitCompareMode()">关闭</button>
      </div>
      <div class="compare-players">
        <div class="compare-player-card player-a">
          <div class="player-meta-card" style="margin-bottom:0;border:none;padding:0;">
            <div class="player-avatar">${getInitials(metaA.name_en || '')}</div>
            <div class="player-info">
              <div class="player-name">${metaA.name_en || 'N/A'}</div>
              <div class="player-name-cn">${getCnName(metaA.name_en || '')}</div>
            </div>
          </div>
        </div>
        <div class="compare-vs-badge">VS</div>
        <div class="compare-player-card player-b">
          <div class="player-meta-card" style="margin-bottom:0;border:none;padding:0;">
            <div class="player-avatar">${getInitials(metaB.name_en || '')}</div>
            <div class="player-info">
              <div class="player-name">${metaB.name_en || 'N/A'}</div>
              <div class="player-name-cn">${getCnName(metaB.name_en || '')}</div>
            </div>
          </div>
        </div>
      </div>

      <div class="compare-players" style="margin-top:24px;">
        <table class="compare-stats-table">
          <tr>
            <th>球员</th>
            <th>${metaA.name_en?.split(' ').pop() || 'A'}</th>
            <th>${metaB.name_en?.split(' ').pop() || 'B'}</th>
          </tr>
          <tr>
            <td class="compare-stat-label">生涯赛季数</td>
            <td>${ctA.seasons || '-'}</td>
            <td>${ctB.seasons || '-'}</td>
          </tr>
          <tr>
            <td class="compare-stat-label">生涯总得分</td>
            <td class="${ctA.points > ctB.points ? 'compare-stat-better' : ''}">${ctA.points || '-'}</td>
            <td class="${ctB.points > ctA.points ? 'compare-stat-better' : ''}">${ctB.points || '-'}</td>
          </tr>
          <tr>
            <td class="compare-stat-label">生涯总篮板</td>
            <td class="${ctA.rebounds > ctB.rebounds ? 'compare-stat-better' : ''}">${ctA.rebounds || '-'}</td>
            <td class="${ctB.rebounds > ctA.rebounds ? 'compare-stat-better' : ''}">${ctB.rebounds || '-'}</td>
          </tr>
          <tr>
            <td class="compare-stat-label">生涯总助攻</td>
            <td class="${ctA.assists > ctB.assists ? 'compare-stat-better' : ''}">${ctA.assists || '-'}</td>
            <td class="${ctB.assists > ctA.assists ? 'compare-stat-better' : ''}">${ctB.assists || '-'}</td>
          </tr>
          <tr>
            <td class="compare-stat-label">生涯场均得分</td>
            <td class="${ctA.ppg > ctB.ppg ? 'compare-stat-better' : ''}">${ctA.ppg || '-'}</td>
            <td class="${ctB.ppg > ctA.ppg ? 'compare-stat-better' : ''}">${ctB.ppg || '-'}</td>
          </tr>
          <tr>
            <td class="compare-stat-label">生涯场均篮板</td>
            <td class="${ctA.rpg > ctB.rpg ? 'compare-stat-better' : ''}">${ctA.rpg || '-'}</td>
            <td class="${ctB.rpg > ctA.rpg ? 'compare-stat-better' : ''}">${ctB.rpg || '-'}</td>
          </tr>
          <tr>
            <td class="compare-stat-label">生涯场均助攻</td>
            <td class="${ctA.apg > ctB.apg ? 'compare-stat-better' : ''}">${ctA.apg || '-'}</td>
            <td class="${ctB.apg > ctA.apg ? 'compare-stat-better' : ''}">${ctB.apg || '-'}</td>
          </tr>
          <tr>
            <td class="compare-stat-label">投篮命中率</td>
            <td class="${ctA.fg_pct > ctB.fg_pct ? 'compare-stat-better' : ''}">${ctA.fg_pct ? (ctA.fg_pct * 100).toFixed(1) + '%' : '-'}</td>
            <td class="${ctB.fg_pct > ctA.fg_pct ? 'compare-stat-better' : ''}">${ctB.fg_pct ? (ctB.fg_pct * 100).toFixed(1) + '%' : '-'}</td>
          </tr>
          <tr>
            <td class="compare-stat-label">三分命中率</td>
            <td class="${ctA.three_pct > ctB.three_pct ? 'compare-stat-better' : ''}">${ctA.three_pct ? (ctA.three_pct * 100).toFixed(1) + '%' : '-'}</td>
            <td class="${ctB.three_pct > ctA.three_pct ? 'compare-stat-better' : ''}">${ctB.three_pct ? (ctB.three_pct * 100).toFixed(1) + '%' : '-'}</td>
          </tr>
          <tr>
            <td class="compare-stat-label">罚球命中率</td>
            <td class="${ctA.ft_pct > ctB.ft_pct ? 'compare-stat-better' : ''}">${ctA.ft_pct ? (ctA.ft_pct * 100).toFixed(1) + '%' : '-'}</td>
            <td class="${ctB.ft_pct > ctA.ft_pct ? 'compare-stat-better' : ''}">${ctB.ft_pct ? (ctB.ft_pct * 100).toFixed(1) + '%' : '-'}</td>
          </tr>
          <tr>
            <td class="compare-stat-label">巅峰赛季得分</td>
            <td class="${peakA.ppg > peakB.ppg ? 'compare-stat-better' : ''}">${peakA.ppg || '-'} PPG</td>
            <td class="${peakB.ppg > peakA.ppg ? 'compare-stat-better' : ''}">${peakB.ppg || '-'} PPG</td>
          </tr>
          <tr>
            <td class="compare-stat-label">巅峰赛季篮板</td>
            <td class="${peakA.rpg > peakB.rpg ? 'compare-stat-better' : ''}">${peakA.rpg || '-'} RPG</td>
            <td class="${peakB.rpg > peakA.rpg ? 'compare-stat-better' : ''}">${peakB.rpg || '-'} RPG</td>
          </tr>
          <tr>
            <td class="compare-stat-label">巅峰赛季助攻</td>
            <td class="${peakA.apg > peakB.apg ? 'compare-stat-better' : ''}">${peakA.apg || '-'} APG</td>
            <td class="${peakB.apg > peakA.apg ? 'compare-stat-better' : ''}">${peakB.apg || '-'} APG</td>
          </tr>
        </table>
      </div>
    </div>
  `;

  content.innerHTML = html;

  // Draw hexagon chart after content is set
  drawHexagonChart(ctA, ctB, metaA.name_en || '', metaB.name_en || '');
}

function drawHexagonChart(statsA, statsB, nameA, nameB) {
  // Stats to compare: PPG, RPG, APG, FG%, 3P%, FT%
  const labels = ['得分', '篮板', '助攻', '投篮%', '三分%', '罚球%'];
  const dataKeys = ['ppg', 'rpg', 'apg', 'fg_pct', 'three_pct', 'ft_pct'];

  // Get values and normalize to 0-100 scale (relative to max of both players)
  const valuesA = [];
  const valuesB = [];

  for (let i = 0; i < dataKeys.length; i++) {
    const fieldName = dataKeys[i];
    let valA = parseFloat(statsA[fieldName]);
    let valB = parseFloat(statsB[fieldName]);

    // Handle missing or invalid values
    if (isNaN(valA)) valA = 0;
    if (isNaN(valB)) valB = 0;

    // Use the maximum of both players as the scale for this stat
    const maxVal = Math.max(valA, valB, 0.001);
    const scale = maxVal > 0 ? maxVal : 1;

    // Normalize to 0-100 relative to the max of both players
    valuesA.push(Math.max(2, Math.min(100, (valA / scale) * 100)));
    valuesB.push(Math.max(2, Math.min(100, (valB / scale) * 100)));
  }

  // Create SVG hexagon
  const cx = 160, cy = 160, radius = 120;
  const chartHtml = createHexagonSvg(cx, cy, radius, labels, valuesA, valuesB, nameA, nameB);

  // Insert chart into the compare view (after stats table)
  const statsTable = document.querySelector('.compare-stats-table');
  if (statsTable) {
    const chartContainer = document.createElement('div');
    chartContainer.className = 'hexagon-chart-container';
    chartContainer.innerHTML = `
      <div class="hexagon-chart">
        ${chartHtml}
      </div>
      <div class="hexagon-legend">
        <div class="hexagon-legend-item">
          <div class="hexagon-legend-color-a"></div>
          <span>${nameA.split(' ').pop()}</span>
        </div>
        <div class="hexagon-legend-item">
          <div class="hexagon-legend-color-b"></div>
          <span>${nameB.split(' ').pop()}</span>
        </div>
      </div>
    `;
    statsTable.parentNode.insertBefore(chartContainer, statsTable.nextSibling);
  }
}

function createHexagonSvg(cx, cy, radius, labels, valuesA, valuesB, nameA, nameB) {
  const numAxes = labels.length;
  const angleStep = (Math.PI * 2) / numAxes;
  const gridLevels = [20, 40, 60, 80, 100];

  // SVG viewBox should accommodate labels outside the circle
  const viewBox = `0 0 ${cx * 2 + 60} ${cy * 2 + 60}`;
  let svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${viewBox}" width="100%" height="100%">`;

  // Draw grid hexagons
  for (const level of gridLevels) {
    const r = (level / 100) * radius;
    let points = [];
    for (let i = 0; i < numAxes; i++) {
      const angle = angleStep * i - Math.PI / 2;
      const x = cx + r * Math.cos(angle);
      const y = cy + r * Math.sin(angle);
      points.push(`${x},${y}`);
    }
    svg += `<polygon class="hexagon-grid" points="${points.join(' ')}"/>`;
  }

  // Draw axes
  for (let i = 0; i < numAxes; i++) {
    const angle = angleStep * i - Math.PI / 2;
    const x = cx + radius * Math.cos(angle);
    const y = cy + radius * Math.sin(angle);
    svg += `<line class="hexagon-axis" x1="${cx}" y1="${cy}" x2="${x}" y2="${y}"/>`;

    // Labels
    const labelRadius = radius + 20;
    const lx = cx + labelRadius * Math.cos(angle);
    const ly = cy + labelRadius * Math.sin(angle);
    svg += `<text class="hexagon-chart-label" x="${lx}" y="${ly}" dy="0.35em">${labels[i]}</text>`;
  }

  // Create hexagon area for player A
  let pointsA = [];
  let pointsB = [];
  for (let i = 0; i < numAxes; i++) {
    const angle = angleStep * i - Math.PI / 2;
    const rA = (valuesA[i] / 100) * radius;
    const rB = (valuesB[i] / 100) * radius;
    pointsA.push(`${cx + rA * Math.cos(angle)},${cy + rA * Math.sin(angle)}`);
    pointsB.push(`${cx + rB * Math.cos(angle)},${cy + rB * Math.sin(angle)}`);
  }

  svg += `<polygon class="hexagon-area-a" points="${pointsA.join(' ')}"/>`;
  svg += `<polygon class="hexagon-area-b" points="${pointsB.join(' ')}"/>`;

  svg += '</svg>';
  return svg;
}

function getPeakStats(perGame) {
  if (!perGame || perGame.length === 0) return {};

  let peak = { ppg: 0, rpg: 0, apg: 0, g: 0 };

  for (const s of perGame) {
    const ppg = parseFloat(s.PTS) || 0;
    const rpg = parseFloat(s.TRB) || 0;
    const apg = parseFloat(s.AST) || 0;
    const g = parseInt(s.G) || 0;

    // Only count seasons with meaningful games (at least 20 games)
    if (g >= 20) {
      if (ppg > peak.ppg) peak.ppg = ppg;
      if (rpg > peak.rpg) peak.rpg = rpg;
      if (apg > peak.apg) peak.apg = apg;
    }
  }

  return {
    ppg: peak.ppg > 0 ? peak.ppg.toFixed(1) : null,
    rpg: peak.rpg > 0 ? peak.rpg.toFixed(1) : null,
    apg: peak.apg > 0 ? peak.apg.toFixed(1) : null
  };
}

// ===== TAB SWITCHING =====
let currentTab = 'games';

function switchTab(tab) {
  currentTab = tab;

  // Update tab buttons
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.tab === tab);
  });

  // Show/hide sections
  document.getElementById('gamesSection').classList.toggle('hidden', tab !== 'games');
  document.getElementById('playerSection').classList.toggle('active', tab === 'player');
  document.getElementById('teamsSection').classList.toggle('hidden', tab !== 'teams');

  // Hide date input and related elements when in player tab
  const searchBar = document.querySelector('.search-bar');
  const quickDates = document.getElementById('quickDates');
  const compareBtn = document.getElementById('compareBtn');
  if (tab === 'player') {
    searchBar.style.display = 'none';
    quickDates.style.display = 'none';
    // Always show compare button in player tab
    compareBtn.style.display = 'inline-block';
  } else if (tab === 'teams') {
    searchBar.style.display = 'none';
    quickDates.style.display = 'none';
    compareBtn.style.display = 'none';
    // Load teams list if not yet loaded
    if (!window._teamsLoaded) loadTeamsList();
    // Render current team tab content (standings by default)
    loadTeamContent();
  } else {
    searchBar.style.display = 'flex';
    quickDates.style.display = 'flex';
    // Hide compare button in games tab (unless in compare mode)
    if (!compareMode) {
      compareBtn.style.display = 'none';
    }
  }
}

// ===== GO TO PLAYER =====
function goToPlayer(playerName) {
  if (!playerName) return;
  // Exit compare mode if active
  if (compareMode) exitCompareMode();
  // Switch to player tab
  switchTab('player');
  // Set input and search
  playerInput.value = playerName;
  searchPlayer();
}

// ===== TEAMS =====
let currentTeamTab = 'standings';
let currentTeamAbbr = '';
let currentTeamYear = (() => {
  const now = new Date();
  return now.getMonth() >= 6 ? now.getFullYear() + 1 : now.getFullYear();
})();
let teamsData = [];
const _teamCache = {};  // key: `${abbr}-${year}-${tab}`, value: {html, ts}
const _teamCacheMax = 20;
const _teamCacheTTL = 30 * 60 * 1000;  // 30 minutes

async function loadTeamsList() {
  window._teamsLoaded = true;
  const res = await fetch('/api/teams');
  const json = await res.json();
  teamsData = json.teams || [];
  const select = document.getElementById('teamSelect');
  select.innerHTML = '<option value="">— 选择球队 —</option>';
  // Add conference groups
  const east = teamsData.filter(t => ['ATL','BOS','BRK','CHO','CHI','CLE','DET','IND','MIA','MIL','NYK','ORL','PHI','TOR','WAS'].includes(t.abbr));
  const west = teamsData.filter(t => !east.includes(t));
  if (east.length) {
    const g1 = document.createElement('optgroup');
    g1.label = '东部联盟';
    east.sort((a,b) => a.name_cn.localeCompare(b.name_cn, 'zh'));
    east.forEach(t => { g1.appendChild(new Option(`${t.name_cn} (${t.abbr})`, t.abbr)); });
    select.appendChild(g1);
  }
  if (west.length) {
    const g2 = document.createElement('optgroup');
    g2.label = '西部联盟';
    west.sort((a,b) => a.name_cn.localeCompare(b.name_cn, 'zh'));
    west.forEach(t => { g2.appendChild(new Option(`${t.name_cn} (${t.abbr})`, t.abbr)); });
    select.appendChild(g2);
  }
  // Populate year dropdown dynamically (current year back to 2010)
  const yearSelect = document.getElementById('teamYearSelect');
  if (yearSelect && yearSelect.options.length === 0) {
    const currentYear = new Date().getFullYear();
    const currentNBAYear = new Date().getMonth() >= 6 ? currentYear + 1 : currentYear;
    for (let y = currentNBAYear; y >= 2010; y--) {
      const opt = document.createElement('option');
      opt.value = y;
      opt.textContent = `${y} 赛季`;
      yearSelect.appendChild(opt);
    }
  }
  if (yearSelect) yearSelect.value = currentTeamYear;
}

function switchTeamTab(tab) {
  currentTeamTab = tab;
  document.querySelectorAll('.teams-tab-btn').forEach(b => {
    b.classList.toggle('active', b.dataset.teamtab === tab);
  });
  loadTeamContent();
}

async function selectTeam(abbr) {
  currentTeamAbbr = abbr;
  if (!abbr) {
    document.getElementById('teamsContent').innerHTML = '';
    return;
  }
  document.getElementById('teamsContent').innerHTML = '<div class="player-loading">加载中...</div>';
  await loadTeamContent();
}

function selectTeamYear(year) {
  currentTeamYear = parseInt(year);
  if (currentTeamAbbr) {
    loadTeamContent();
  }
}

async function loadTeamContent() {
  const content = document.getElementById('teamsContent');
  if (currentTeamTab === 'standings') {
    await renderStandings();
  } else if (currentTeamTab === 'roster') {
    await renderTeamRoster();
  } else if (currentTeamTab === 'stats') {
    await renderTeamStats();
  }
}

async function renderStandings() {
  const content = document.getElementById('teamsContent');
  content.innerHTML = '<div class="player-loading">加载排名榜...</div>';
  try {
    const res = await fetch('/api/standings');
    const json = await res.json();
    const conferences = json.conferences || [];

    let html = '';
    for (const conf of conferences) {
      html += `<div class="standings-conf">
        <h3 class="standings-conf-title">${conf.name}</h3>
        <table class="standings-table">
          <thead>
            <tr>
              <th>#</th><th>球队</th><th>胜-负</th><th>胜率</th><th>胜场差</th><th>连胜</th>
              <th>场均得分</th><th>场均失分</th><th>近10场</th>
            </tr>
          </thead>
          <tbody>`;
      conf.teams.sort((a, b) => parseFloat(b.pct || 0) - parseFloat(a.pct || 0));
      conf.teams.forEach((t, i) => {
        const seed = i + 1;
        const streak = t.streak || '';
        const streakClass = streak.startsWith('W') ? 'pm-plus' : streak.startsWith('L') ? 'pm-minus' : '';
        const isCurrentTeam = t.abbr === currentTeamAbbr;
        const rowClass = isCurrentTeam ? 'highlight-row' : '';
        html += `<tr class="${rowClass}">
          <td class="seed-cell">${seed}</td>
          <td class="team-cell" onclick="selectTeamAndShow('${t.abbr}', 'roster')">
            <span class="team-name-cell">${t.abbr === currentTeamAbbr ? `▶ ` : ''}${t.location || ''} ${t.name}</span>
          </td>
          <td class="stat-cell">${t.wins}-${t.losses}</td>
          <td class="stat-cell">${t.pct || '-'}</td>
          <td class="stat-cell">${t.gb || '-'}</td>
          <td class="stat-cell ${streakClass}">${streak}</td>
          <td class="stat-cell">${t.pts_per_g || '-'}</td>
          <td class="stat-cell">${t.opp_pts_per_g || '-'}</td>
          <td class="stat-cell">${t.last10 || '-'}</td>
        </tr>`;
      });
      html += '</tbody></table></div>';
    }
    content.innerHTML = html;
  } catch (e) {
    content.innerHTML = `<div class="error-box">加载失败: ${e.message}</div>`;
  }
}

async function renderTeamRoster() {
  const content = document.getElementById('teamsContent');
  if (!currentTeamAbbr) { content.innerHTML = '<div class="empty-state">请先选择球队</div>'; return; }

  // Check cache
  const cacheKey = `${currentTeamAbbr}-${currentTeamYear}-roster`;
  const cached = _teamCache[cacheKey];
  if (cached && Date.now() - cached.ts < _teamCacheTTL) {
    content.innerHTML = cached.html;
    return;
  }

  content.innerHTML = '<div class="player-loading">加载阵容数据...</div>';
  try {
    const res = await fetch(`/api/team/${currentTeamAbbr}/roster?year=${currentTeamYear}`);
    if (!res.ok) { const e = await res.json(); throw new Error(e.error || '加载失败'); }
    const data = await res.json();
    const roster = data.roster || [];
    const t = data.totals || {};

    // Team summary
    let html = `<div class="team-summary-card">
      <div class="team-summary-title">${data.team_name}</div>
      <div class="team-summary-season">${data.season} 赛季</div>
      <div class="team-summary-stats">
        <div class="team-stat-chip"><span class="ts-label">赛季得分</span><span class="ts-val">${t.pts_per_g || '-'}</span></div>
        <div class="team-stat-chip"><span class="ts-label">篮板</span><span class="ts-val">${t.trb_per_g || '-'}</span></div>
        <div class="team-stat-chip"><span class="ts-label">助攻</span><span class="ts-val">${t.ast_per_g || '-'}</span></div>
      </div>
    </div>`;

    // Roster table
    html += `<table class="stats-table roster-table">
      <thead>
        <tr>
          <th></th><th>球员</th><th>位置</th><th>年龄</th><th>出场</th><th>首发</th>
          <th>时间</th><th>得分</th><th>篮板</th><th>助攻</th>
          <th>投篮</th><th>三分</th><th>罚球</th>
        </tr>
      </thead>
      <tbody>`;

    roster.forEach((p, i) => {
      const cnName = p.name_cn || p.name_en;
      html += `<tr>
        <td></td>
        <td>
          <span class="player-name clickable" onclick="goToPlayer('${p.name_en.replace(/'/g, "\\'")}')">${cnName}</span>
          <span class="player-name-cn">${p.name_en}</span>
        </td>
        <td class="stat-cell">${p.pos || '-'}</td>
        <td class="stat-cell">${p.age || '-'}</td>
        <td class="stat-cell">${p.games || '-'}</td>
        <td class="stat-cell">${p.games_started || '-'}</td>
        <td class="stat-cell mp-cell">${p.mp || '-'}</td>
        <td class="stat-cell">${p.pts || '-'}</td>
        <td class="stat-cell">${p.reb || '-'}</td>
        <td class="stat-cell">${p.ast || '-'}</td>
        <td class="stat-cell">${p.fg || '-'}</td>
        <td class="stat-cell">${p['3pt'] || '-'}</td>
        <td class="stat-cell">${p.ft || '-'}</td>
      </tr>`;
    });

    html += '</tbody></table>';
    content.innerHTML = html;

    // Cache result
    if (Object.keys(_teamCache).length >= _teamCacheMax) {
      const oldest = Object.keys(_teamCache).sort((a, b) => _teamCache[a].ts - _teamCache[b].ts)[0];
      delete _teamCache[oldest];
    }
    _teamCache[cacheKey] = { html, ts: Date.now() };
  } catch (e) {
    content.innerHTML = `<div class="error-box">加载失败: ${e.message}</div>`;
  }
}

async function renderTeamStats() {
  const content = document.getElementById('teamsContent');
  if (!currentTeamAbbr) { content.innerHTML = '<div class="empty-state">请先选择球队</div>'; return; }

  // Check cache
  const cacheKey = `${currentTeamAbbr}-${currentTeamYear}-stats`;
  const cached = _teamCache[cacheKey];
  if (cached && Date.now() - cached.ts < _teamCacheTTL) {
    content.innerHTML = cached.html;
    return;
  }

  content.innerHTML = '<div class="player-loading">加载球队数据...</div>';
  try {
    const res = await fetch(`/api/team/${currentTeamAbbr}/stats?year=${currentTeamYear}`);
    if (!res.ok) { const e = await res.json(); throw new Error(e.error || '加载失败'); }
    const data = await res.json();
    const s = data.stats || {};

    const statGroups = [
      { label: '得分', stats: [
        ['pts', '场均得分', s.pts], ['fg', '投篮命中', s.fg], ['fga', '投篮出手', s.fga], ['fg_pct', '投篮%', s.fg_pct],
        ['3pt', '三分命中', s['3pt']], ['3pta', '三分出手', s['3pta']], ['3p_pct', '三分%', s['3p_pct']],
        ['ft', '罚球命中', s.ft], ['fta', '罚球出手', s.fta], ['ft_pct', '罚球%', s.ft_pct],
      ]},
      { label: '篮板', stats: [
        ['reb', '场均篮板', s.reb], ['orb', '前场篮板', s.orb], ['drb', '后场篮板', s.drb],
      ]},
      { label: '其他', stats: [
        ['ast', '场均助攻', s.ast], ['stl', '场均抢断', s.stl], ['blk', '场均盖帽', s.blk],
        ['tov', '场均失误', s.tov], ['pf', '场均犯规', s.pf], ['games', '出场数', s.games],
        ['mp', '场均时间', s.mp],
      ]},
    ];

    let html = `<div class="team-summary-card">
      <div class="team-summary-title">${data.team_name}</div>
      <div class="team-summary-season">${data.season} 赛季 · 球队数据</div>
    </div>`;

    for (const group of statGroups) {
      html += `<div class="stat-group-card">
        <h4 class="stat-group-title">${group.label}</h4>
        <div class="stat-group-grid">`;
      for (const [key, label, val] of group.stats) {
        html += `<div class="stat-item-card">
          <div class="stat-item-label">${label}</div>
          <div class="stat-item-value">${val || '-'}</div>
        </div>`;
      }
      html += '</div></div>';
    }

    content.innerHTML = html;

    // Cache result
    if (Object.keys(_teamCache).length >= _teamCacheMax) {
      const oldest = Object.keys(_teamCache).sort((a, b) => _teamCache[a].ts - _teamCache[b].ts)[0];
      delete _teamCache[oldest];
    }
    _teamCache[cacheKey] = { html, ts: Date.now() };
  } catch (e) {
    content.innerHTML = `<div class="error-box">加载失败: ${e.message}</div>`;
  }
}

function selectTeamAndShow(abbr, tab) {
  currentTeamAbbr = abbr;
  document.getElementById('teamSelect').value = abbr;
  if (tab) {
    currentTeamTab = tab;
    document.querySelectorAll('.teams-tab-btn').forEach(b => b.classList.toggle('active', b.dataset.teamtab === tab));
  }
  // Sync year dropdown
  const yearSelect = document.getElementById('teamYearSelect');
  if (yearSelect) {
    yearSelect.value = currentTeamYear;
  }
  loadTeamContent();
}

// ===== PLAYER NAME TRANSLATION =====
let PLAYER_NAMES_CN = {};

async function loadTranslationDict() {
  try {
    const res = await fetch('/api/player/search?q=a');
    const json = await res.json();
    if (json.results) {
      json.results.forEach(r => {
        PLAYER_NAMES_CN[r.en] = r.cn;
      });
    }
  } catch (e) {}
}

function getCnName(enName) {
  return PLAYER_NAMES_CN[enName] || enName;
}

function getInitials(enName) {
  const parts = enName.split(' ');
  if (parts.length >= 2) {
    return parts[0][0] + parts[1][0];
  }
  return enName.substring(0, 2).toUpperCase();
}

// ===== PLAYER SEARCH =====
let searchTimeout = null;
const playerInput = document.getElementById('playerSearchInput');
const dropdown = document.getElementById('autocompleteDropdown');

playerInput.addEventListener('input', (e) => {
  const query = e.target.value.trim();

  if (searchTimeout) clearTimeout(searchTimeout);

  if (query.length < 2) {
    dropdown.classList.remove('show');
    return;
  }

  searchTimeout = setTimeout(async () => {
    try {
      const res = await fetch(`/api/player/search?q=${encodeURIComponent(query)}`);
      const json = await res.json();
      showAutocomplete(json.results || []);
    } catch (err) {
      dropdown.classList.remove('show');
    }
  }, 200);
});

playerInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') {
    dropdown.classList.remove('show');
    searchPlayer();
  }
});

playerInput.addEventListener('blur', () => {
  // Delay to allow click on dropdown
  setTimeout(() => dropdown.classList.remove('show'), 200);
});

function showAutocomplete(results) {
  if (results.length === 0) {
    dropdown.classList.remove('show');
    return;
  }

  dropdown.innerHTML = results.map(r => `
    <div class="autocomplete-item" onclick="selectPlayer('${r.en.replace(/'/g, "\\'")}')">
      <span class="cn-name">${r.cn}</span>
      <span class="en-name">${r.en}</span>
    </div>
  `).join('');

  dropdown.classList.add('show');
}

function selectPlayer(name) {
  playerInput.value = name;
  dropdown.classList.remove('show');
  searchPlayer();
}

async function searchPlayer(forceRefresh = false) {
  const query = playerInput.value.trim();
  if (!query) return;

  // If in compare mode, search for player B
  if (compareMode && playerAData && !playerBData) {
    await startCompareSearch('B');
    return;
  }

  const content = document.getElementById('playerContent');
  content.innerHTML = '<div class="player-loading">正在连接服务器...</div>';

  try {
    // Use async API for non-cached requests
    const asyncUrl = `/api/player/async/${encodeURIComponent(query)}${forceRefresh ? '?refresh=1' : ''}`;
    const asyncRes = await fetch(asyncUrl);
    const asyncJson = await asyncRes.json();

    if (!asyncRes.ok) {
      content.innerHTML = `<div class="error-box"><strong>未找到球员</strong>${asyncJson.error || ''}</div>`;
      return;
    }

    // If cached, data is returned directly
    if (asyncJson.status === 'cached' && asyncJson.data) {
      playerAData = asyncJson.data;
      document.getElementById('compareBtn').style.display = 'inline-block';
      renderPlayerProfile(asyncJson.data);
      return;
    }

    // Otherwise, we have a job_id - poll for status
    if (asyncJson.job_id) {
      await pollJobStatus(asyncJson.job_id, query);
    }
  } catch (err) {
    content.innerHTML = `<div class="error-box"><strong>加载失败</strong>${err.message}</div>`;
  }
}

let _activeJobId = null;
let _pollInterval = null;

async function pollJobStatus(jobId, playerName) {
  const content = document.getElementById('playerContent');
  _activeJobId = jobId;

  // Show loading state
  content.innerHTML = `<div class="player-loading" id="asyncLoading">
    <div class="async-loading-text">正在后台抓取 ${playerName} 的数据...</div>
    <div class="async-loading-hint">您可以继续使用其他功能，数据就绪后会自动更新</div>
  </div>`;

  // Start polling status bar updates
  startStatusPolling();

  // Poll for job completion
  const poll = async () => {
    try {
      const res = await fetch(`/api/player/job/${jobId}`);
      const job = await res.json();

      if (job.status === 'completed' && job.data) {
        // Validate data before rendering
        const meta = job.data.meta || {};
        const isUrlPattern = (name) => !name || name.includes('www.') || name.includes('.com') || name.includes('basketball-reference');
        if (isUrlPattern(meta.name_en)) {
          content.innerHTML = `<div class="error-box"><strong>数据加载失败</strong>球员信息格式错误，请尝试刷新页面后重试。</div>
            <div style="margin-top:12px;text-align:center;">
              <button class="search-btn" onclick="searchPlayer()">重新搜索</button>
            </div>`;
          stopStatusPolling();
          _activeJobId = null;
          return;
        }
        playerAData = job.data;
        document.getElementById('compareBtn').style.display = 'inline-block';
        renderPlayerProfile(job.data);
        stopStatusPolling();
        _activeJobId = null;
      } else if (job.status === 'failed') {
        content.innerHTML = `<div class="error-box"><strong>抓取失败</strong>${job.error || '未知错误'}</div>`;
        stopStatusPolling();
        _activeJobId = null;
      } else if (job.status === 'completed' && !job.data) {
        // Job completed but no data - scrape likely failed silently
        content.innerHTML = `<div class="error-box"><strong>抓取失败</strong>未能获取到球员数据，请重试。</div>
          <div style="margin-top:12px;text-align:center;">
            <button class="search-btn" onclick="searchPlayer()">重新搜索</button>
          </div>`;
        stopStatusPolling();
        _activeJobId = null;
      }
      // Otherwise keep polling (queued or scraping)
    } catch (err) {
      console.error('Poll error:', err);
    }
  };

  // Initial poll
  await poll();

  // Set up interval if still active
  if (_activeJobId === jobId) {
    _pollInterval = setInterval(poll, 1500);
  }
}

function startStatusPolling() {
  // Poll for all jobs to update the status bar
  if (_pollInterval) return;
  updateAsyncStatusBar();
  _pollInterval = setInterval(updateAsyncStatusBar, 2000);
}

function stopStatusPolling() {
  if (_pollInterval) {
    clearInterval(_pollInterval);
    _pollInterval = null;
  }
  // Hide status bar if no active jobs
  checkAndHideStatusBar();
}

async function updateAsyncStatusBar() {
  try {
    const res = await fetch('/api/player/jobs');
    const data = await res.json();

    if (!data.jobs || data.jobs.length === 0) {
      hideStatusBar();
      return;
    }

    // Check if any job is active
    const activeJobs = data.jobs.filter(j => j.status === 'queued' || j.status === 'scraping');
    if (activeJobs.length === 0) {
      hideStatusBar();
      return;
    }

    // Show status bar
    const bar = document.getElementById('asyncStatusBar');
    if (bar) bar.style.display = 'block';

    // Update summary
    const summary = document.getElementById('asyncSummaryText');
    if (summary) {
      if (activeJobs.length === 1) {
        const job = activeJobs[0];
        const statusPart = job.status === 'scraping'
          ? (job.stage_message || '抓取中') + (job.estimated_remaining ? ` | 约${job.estimated_remaining}秒` : '')
          : '排队中';
        summary.textContent = `${job.player_name}: ${statusPart}`;
      } else {
        summary.textContent = `${activeJobs[0].player_name} 等${activeJobs.length}个任务`;
      }
    }

    // Update job list
    const list = document.getElementById('asyncJobList');
    if (list) {
      list.innerHTML = data.jobs.slice(0, 10).map(job => {
        const icon = job.status === 'completed' ? '&#10003;' :
                     job.status === 'failed' ? '&#10007;' :
                     job.status === 'scraping' ? '&#8635;' : '&#9711;';
        const iconClass = job.status;

        // Build detailed status text
        let statusText = '';
        if (job.status === 'completed') {
          statusText = '已完成';
        } else if (job.status === 'failed') {
          statusText = job.error || '失败';
        } else if (job.status === 'scraping') {
          // Show stage message and estimated time
          const stageText = job.stage_message || `抓取中 ${job.progress}%`;
          const etaText = job.estimated_remaining ? `预计剩余 ${job.estimated_remaining}秒` : '';
          statusText = `${stageText}${etaText ? ' | ' + etaText : ''}`;
        } else {
          statusText = '排队中';
        }

        const timeText = formatJobTime(job);

        return `<div class="async-job-item">
          <span class="async-job-icon ${iconClass}">${icon}</span>
          <div class="async-job-info">
            <div class="async-job-name">${job.player_name}</div>
            <div class="async-job-status">${statusText}</div>
          </div>
          ${job.status === 'scraping' ? `<div class="async-job-progress"><div class="async-job-progress-bar" style="width:${job.progress}%"></div></div>` : ''}
          <div class="async-job-time">${timeText}</div>
        </div>`;
      }).join('');
    }
  } catch (err) {
    console.error('Failed to update async status:', err);
  }
}

function formatJobTime(job) {
  if (job.completed_at) {
    return '刚刚';
  }
  if (job.started_at) {
    const secs = Math.floor((Date.now() / 1000) - job.started_at);
    if (secs < 60) return `${secs}秒`;
    return `${Math.floor(secs / 60)}分`;
  }
  const secs = Math.floor((Date.now() / 1000) - job.created_at);
  if (secs < 60) return `等待中`;
  return `等待${Math.floor(secs / 60)}分`;
}

function checkAndHideStatusBar() {
  // Check if there are still active jobs after a delay
  setTimeout(async () => {
    try {
      const res = await fetch('/api/player/jobs');
      const data = await res.json();
      const activeJobs = data.jobs.filter(j => j.status === 'queued' || j.status === 'scraping');
      if (activeJobs.length === 0) {
        hideStatusBar();
      }
    } catch (err) {}
  }, 1000);
}

function hideStatusBar() {
  const bar = document.getElementById('asyncStatusBar');
  if (bar) bar.style.display = 'none';
}

function toggleAsyncDetails() {
  const details = document.getElementById('asyncStatusDetails');
  const icon = document.getElementById('asyncToggleIcon');
  if (details) {
    const isHidden = details.style.display === 'none';
    details.style.display = isHidden ? 'block' : 'none';
    if (icon) icon.innerHTML = isHidden ? '&#9650;' : '&#9660;';
  }
}

function renderPlayerProfile(data) {
  const meta = data.meta || {};

  // Validate - if name looks like a URL, data is corrupted
  const isUrlPattern = (name) => !name || name.includes('www.') || name.includes('.com') || name.includes('basketball-reference');
  if (isUrlPattern(meta.name_en)) {
    const content = document.getElementById('playerContent');
    if (content) {
      content.innerHTML = `<div class="error-box"><strong>数据加载失败</strong>球员信息格式错误，请尝试刷新页面后重试。</div>
        <div style="margin-top:12px;text-align:center;">
          <button class="search-btn" onclick="searchPlayer()">重新搜索</button>
        </div>`;
    }
    return;
  }

  const perGame = data.per_game || [];
  const careerTotals = data.career_totals || {};
  const awards = data.awards || [];

  const nameCn = getCnName(meta.name_en || '');
  const initials = getInitials(meta.name_en || '');

  let awardsHtml = '';
  if (awards.length > 0) {
    // Group awards by season
    const bySeason = {};
    awards.forEach(a => {
      const season = a.season || 'Unknown';
      if (!bySeason[season]) bySeason[season] = [];
      bySeason[season].push(a);
    });

    // Sort seasons descending
    const seasons = Object.keys(bySeason).sort((a, b) => b.localeCompare(a));

    awardsHtml = seasons.map(season => {
      const seasonAwards = bySeason[season];
      // Deduplicate within season
      const seen = new Set();
      const unique = seasonAwards.filter(a => {
        if (seen.has(a.award)) return false;
        seen.add(a.award);
        return true;
      });
      const tags = unique.map(a => `<span class="award-tag">${a.display}</span>`).join('');
      return `<div class="award-season-row"><span class="award-season">${season}</span><div class="award-tags">${tags}</div></div>`;
    }).join('');
  } else {
    awardsHtml = '<span style="color:var(--text-dim);padding:16px 20px;display:block;">暂无荣誉记录</span>';
  }

  const html = `
    <div class="player-profile active">
      <div class="player-meta-card">
        <div class="player-avatar">${initials}</div>
        <div class="player-info">
          <div class="player-name">${meta.name_en || 'N/A'}</div>
          <div class="player-name-cn">${nameCn}</div>
          <div class="player-details">
            ${meta.position ? `<div class="player-detail">位置: <span>${meta.position.split(',')[0]}</span></div>` : ''}
            ${meta.body ? `<div class="player-detail">${meta.body}</div>` : ''}
            ${meta.birth ? `<div class="player-detail">生日: <span>${meta.birth}</span></div>` : ''}
            ${meta.experience ? `<div class="player-detail">球龄: <span>${meta.experience}</span></div>` : ''}
          </div>
        </div>
      </div>

      <div class="stats-section">
        <div class="stats-section-header">
          <span class="stats-section-title">生涯场均数据</span>
          <span class="stats-section-sub">${perGame.length} 个赛季</span>
        </div>
        <div class="career-totals-grid">
          <div class="career-total-item">
            <div class="career-total-value">${careerTotals.ppg || '-'}</div>
            <div class="career-total-label">场均得分 PPG</div>
          </div>
          <div class="career-total-item">
            <div class="career-total-value">${careerTotals.rpg || '-'}</div>
            <div class="career-total-label">场均篮板 RPG</div>
          </div>
          <div class="career-total-item">
            <div class="career-total-value">${careerTotals.apg || '-'}</div>
            <div class="career-total-label">场均助攻 APG</div>
          </div>
          <div class="career-total-item">
            <div class="career-total-value">${careerTotals.games || '-'}</div>
            <div class="career-total-label">总出场数 G</div>
          </div>
          <div class="career-total-item">
            <div class="career-total-value">${careerTotals.points || '-'}</div>
            <div class="career-total-label">生涯总得分 PTS</div>
          </div>
          <div class="career-total-item">
            <div class="career-total-value">${careerTotals.rebounds || '-'}</div>
            <div class="career-total-label">生涯总篮板 TRB</div>
          </div>
        </div>
      </div>

      <div class="stats-section">
        <div class="stats-section-header">
          <span class="stats-section-title">各赛季场均数据</span>
          <span class="stats-section-sub">常规赛</span>
        </div>
        <div style="max-height:400px;overflow-y:auto;">
          <table class="season-stats-table">
            <thead>
              <tr>
                <th>赛季</th><th>球队</th><th>出场</th><th>先发</th>
                <th>时间</th><th>得分</th><th>篮板</th><th>助攻</th>
                <th>投篮%</th><th>三分%</th><th>罚球%</th>
              </tr>
            </thead>
            <tbody>
              ${perGame.slice().reverse().map(s => `
                <tr>
                  <td>${s.season || ''}</td>
                  <td>${s.Team || ''}</td>
                  <td>${s.G || ''}</td>
                  <td>${s.GS || ''}</td>
                  <td>${s.MP || ''}</td>
                  <td><strong>${s.PTS || ''}</strong></td>
                  <td>${s.TRB || ''}</td>
                  <td>${s.AST || ''}</td>
                  <td>${s['FG%'] || ''}</td>
                  <td>${s['3P%'] || ''}</td>
                  <td>${s['FT%'] || ''}</td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      </div>

      <div class="stats-section">
        <div class="stats-section-header">
          <span class="stats-section-title">荣誉</span>
        </div>
        <div class="awards-grid">${awardsHtml}</div>
      </div>
    </div>
  `;

  document.getElementById('playerContent').innerHTML = html;
}

// ===== LIVE SCORES =====
let liveGames = [];

async function checkLiveGames() {
  try {
    const res = await fetch('/api/live/players');
    const json = await res.json();
    liveGames = json.games || [];
    const hasLive = liveGames.some(g => g.status === 'STATUS_IN_PROGRESS');
    const liveBtn = document.getElementById('liveBtn');
    if (liveBtn) {
      liveBtn.style.display = hasLive ? 'flex' : 'none';
    }
  } catch (e) {}
}

async function showLiveScores() {
  const content = document.getElementById('content');
  const statusBar = document.getElementById('statusBar');

  if (!liveGames.length) {
    await checkLiveGames();
  }

  if (!liveGames.length) {
    content.innerHTML = '<div class="empty-state"><div class="empty-icon">🏀</div><div class="empty-title">暂无直播比赛</div></div>';
    return;
  }

  statusBar.style.display = 'flex';
  setStatus('live', 'Live Scores', `${liveGames.length} games`);

  let html = '<div class="live-scores-section active">';

  for (const game of liveGames) {
    const isLive = game.status === 'STATUS_IN_PROGRESS';
    const period = game.period || 0;
    const clock = game.clock || '';
    const periodNames = ['', '1st', '2nd', '3rd', '4th', 'OT', '2OT', '3OT'];
    const periodStr = period <= 4 ? periodNames[period] : `OT${period - 4}`;
    const timeStr = isLive ? `${periodStr} ${clock}` : 'Final';

    const homeLeading = parseInt(game.home_score) > parseInt(game.away_score);
    const awayLeading = parseInt(game.away_score) > parseInt(game.home_score);

    const hasPlayers = game.players && game.players.length > 0;

    html += `
    <div class="live-game-card">
      <div class="live-game-header">
        <div class="live-game-status">
          ${isLive ? '<span class="live-dot"></span> LIVE' : '&#10004; FINAL'}
        </div>
        <div style="color:var(--text-dim);font-size:13px;">${timeStr}</div>
      </div>
      <div class="live-game-teams">
        <div class="live-team-row">
          <div class="live-team-name">
            <span class="cn">${game.away.cn}</span>
            <span class="en">${game.away.en}</span>
          </div>
          <div class="live-score ${awayLeading ? 'leading' : ''}">${game.away_score}</div>
        </div>
        <div class="live-team-row">
          <div class="live-team-name">
            <span class="cn">${game.home.cn}</span>
            <span class="en">${game.home.en}</span>
          </div>
          <div class="live-score ${homeLeading ? 'leading' : ''}">${game.home_score}</div>
        </div>
      </div>`;

    // Show player stats if available
    if (hasPlayers) {
      const awayAbbr = game.away ? game.away.abbr : '';
      const homeAbbr = game.home ? game.home.abbr : '';
      const awayPlayers = game.players.filter(p => p.team_abbr === awayAbbr && p.played);
      const homePlayers = game.players.filter(p => p.team_abbr === homeAbbr && p.played);

      // Sort by points descending
      const sortByPts = (a, b) => {
        const ptsA = parseInt(a.pts) || 0;
        const ptsB = parseInt(b.pts) || 0;
        return ptsB - ptsA;
      };
      awayPlayers.sort(sortByPts);
      homePlayers.sort(sortByPts);

      html += `<div class="live-game-stats">
        <div class="live-team-stats">
          <div class="live-team-stats-title">${game.away.cn}</div>
          <table class="live-player-table">
            <thead><tr><th>球员</th><th>时间</th><th>得分</th><th>篮板</th><th>助攻</th></tr></thead>
            <tbody>`;
      for (const p of awayPlayers.slice(0, 5)) {
        html += `<tr>
          <td class="player-name-cell clickable" onclick="goToPlayer('${(p.name_en || p.name_cn).replace(/'/g, "\\'")}')">${p.name_cn || p.name_en}</td>
          <td>${p.mp || '-'}</td>
          <td class="pts-cell">${p.pts || '0'}</td>
          <td>${p.reb || '0'}</td>
          <td>${p.ast || '0'}</td>
        </tr>`;
      }
      html += `</tbody></table></div>
        <div class="live-team-stats">
          <div class="live-team-stats-title">${game.home.cn}</div>
          <table class="live-player-table">
            <thead><tr><th>球员</th><th>时间</th><th>得分</th><th>篮板</th><th>助攻</th></tr></thead>
            <tbody>`;
      for (const p of homePlayers.slice(0, 5)) {
        html += `<tr>
          <td class="player-name-cell clickable" onclick="goToPlayer('${(p.name_en || p.name_cn).replace(/'/g, "\\'")}')">${p.name_cn || p.name_en}</td>
          <td>${p.mp || '-'}</td>
          <td class="pts-cell">${p.pts || '0'}</td>
          <td>${p.reb || '0'}</td>
          <td>${p.ast || '0'}</td>
        </tr>`;
      }
      html += `</tbody></table></div></div>`;
    }

    html += `</div>`;
  }

  html += '</div>';
  content.innerHTML = html;
}

// ===== INIT =====
document.getElementById('dateInput').addEventListener('keydown', (e) => {
  if (e.key === 'Enter') searchDate();
});

buildQuickDates();

// Auto-load today on first visit
(function init() {
  const t = getTodayStr();
  document.getElementById('dateInput').value = t;
  searchDate();
  loadTranslationDict();
  checkLiveGames();  // Check for live games on load
})();
