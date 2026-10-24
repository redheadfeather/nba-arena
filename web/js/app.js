/** NBA Arena 2: structured API client, hash navigation and data-first views. */
const $ = (s, root = document) => root.querySelector(s);
const h = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const f = (v, digits = 1) => v == null || !Number.isFinite(Number(v)) ? '—' : Number(v).toLocaleString('en-US', {maximumFractionDigits:digits, minimumFractionDigits:digits});
const integer = v => f(v, 0);
const pct = v => v == null ? '—' : f(v) + '%';
const icons = {grid:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z', ball:'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20 M2 12h20 M12 2v20 M5 5c8 4 6 10 14 14 M19 5C11 9 13 15 5 19',person:'M16 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0 M4 22v-3a8 8 0 0 1 16 0v3',shield:'m12 2 9 4v6c0 5-9 10-9 10S3 17 3 12V6z M8 12l3 3 5-6',chart:'M3 3v18h18 M7 16v-4 M12 16V7 M17 16V4',compare:'M3 7h18l-4-4 M21 17H3l4 4',star:'m12 3 2.8 5.7 6.3.9-4.6 4.4 1.1 6.3-5.6-3-5.6 3 1.1-6.3L3 9.6l6.2-.9z',arrow:'M5 12h14 M13 6l6 6-6 6',calendar:'M4 5h16v16H4z M8 2v6 M16 2v6 M4 11h16',search:'M16 10a6 6 0 1 1-12 0 6 6 0 0 1 12 0 M15 15l6 6',download:'M12 3v12 M7 10l5 5 5-5 M4 17v4h16v-4',close:'m5 5 14 14 M19 5 5 19',refresh:'M20 7V2l-3 3a8 8 0 1 0 3 10 M20 7h-5',chevron:'m9 5 7 7-7 7'};
const icon = name => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${icons[name] || icons.ball}"/></svg>`;
const image = (src, alt='', cls='') => /^https:\/\//.test(src || '') ? `<img src="${h(src)}" alt="${h(alt)}" class="${h(cls)}" loading="lazy" referrerpolicy="no-referrer">` : '';
const court = `<svg class="hero-court" viewBox="0 0 320 330" fill="none" aria-hidden="true"><g stroke="#c4df9c" stroke-width="1"><rect x="20" y="15" width="280" height="300" rx="2"/><path d="M20 165h280 M20 120a140 140 0 0 1 280 0 M20 210a140 140 0 0 0 280 0"/><circle cx="160" cy="165" r="42"/><path d="M110 15v83h100V15 M110 315v-83h100v83"/><circle cx="160" cy="98" r="37"/><circle cx="160" cy="232" r="37"/><path d="M140 34h40 M140 296h40"/><circle cx="160" cy="44" r="9"/><circle cx="160" cy="286" r="9"/></g></svg>`;
const labels = {overview:'全场视野',games:'比赛中心',players:'球员档案',player:'球员档案',teams:'球队与排名',team:'球队档案',leaders:'数据风向标',compare:'球员对比',saved:'我的主场'};
const metrics = {pts:['得分','PPG'],reb:['篮板','RPG'],ast:['助攻','APG'],stl:['抢断','SPG'],blk:['盖帽','BPG'],per:['效率','PER']};
const popular = [{id:'3975',name:'斯蒂芬·库里',name_en:'Stephen Curry',jersey:30},{id:'1966',name:'勒布朗·詹姆斯',name_en:'LeBron James',jersey:23},{id:'3945274',name:'卢卡·东契奇',name_en:'Luka Doncic',jersey:77},{id:'3112335',name:'尼古拉·约基奇',name_en:'Nikola Jokic',jersey:15}];
const S = {config:null,season:2027,date:'',teams:[],route:'overview',id:'',games:[],conference:0,gameFilter:'all',metric:'pts',chart:'pts',playerType:'regular',compareIds:['3975','1966'],compare:[],compareMode:'career',favorites:[],exportRows:[],exportName:'nba-arena',data:null};
try { const saved=JSON.parse(localStorage.getItem('arena:favorites') || '[]'); if(Array.isArray(saved)) S.favorites=saved.filter(x=>x && ['team','player'].includes(x.kind) && /^\d+$/.test(x.id)).slice(0,100); } catch {}
let viewController, refreshTimer, toastTimer, dialogController, overviewDateController, dialogTimer;
const searches = new Map();
const dialogMarkup = new WeakMap();
S.scorePage = 0;
S.scoreDate = '';
const scoreViewport = window.matchMedia('(max-width:680px)');
let scorePageSize = scoreViewport.matches ? 1 : 3;
function toast(message){ const el=$('#toast');el.textContent=message;el.classList.add('visible');clearTimeout(toastTimer);toastTimer=setTimeout(()=>el.classList.remove('visible'),2600); }
function notice(message){const el=$('#notice');el.textContent=message;el.hidden=!message;}
async function api(path, signal){
  const response=await fetch(path,{signal:signal ? AbortSignal.any([signal,AbortSignal.timeout(50000)]) : AbortSignal.timeout(50000)});
  const json=await response.json(); if(!response.ok) throw new Error(json.error || '数据暂不可用'); return json;
}
function metadata(responses){
  const metas=responses.filter(Boolean).map(r=>r.meta).filter(Boolean);
  const warnings=[...new Set(metas.flatMap(m=>m.warnings || []))];notice(warnings.join(' '));
  const latest=metas.map(m=>m.updated_at).filter(Boolean).sort()[0];
  $('#connectionText').textContent=metas.some(m=>m.stale)?'已保存的赛场数据':'赛事数据已同步';
  if(latest) $('#sourceNote').textContent=`数据来自 ESPN · 更新于 ${new Date(latest).toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit'})}（北京）· 比赛日按美国东部时间`;
}
const seasonName = year => `${year-1}–${String(year).slice(2)}`;
const dateISO = date => `${date.slice(0,4)}-${date.slice(4,6)}-${date.slice(6,8)}`;
const dateLabel = date => new Date(dateISO(date)+'T12:00:00Z').toLocaleDateString('zh-CN',{month:'long',day:'numeric',weekday:'long',timeZone:'UTC'});
const beijingTime = date => date ? new Date(date).toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}) : '时间待定';
const periodLabel = period => Number(period)>4?`加时 ${Number(period)-4}`:Number(period)>0?`第 ${Number(period)} 节`:'比赛进行中';
function gamePhase(game){
  const name=game.status_name || '';
  if(name==='STATUS_HALFTIME'||/halftime/i.test(game.status || ''))return '中场休息';
  if(name==='STATUS_DELAYED')return '比赛延迟';
  if(name==='STATUS_SUSPENDED')return '比赛暂停';
  if(name==='STATUS_POSTPONED')return '比赛延期';
  if(game.state==='post')return '已结束';
  if(game.state==='pre')return '即将开赛';
  const period=periodLabel(game.period),clock=String(game.clock || '');
  if(name==='STATUS_END_PERIOD'||/^0+(?:\.0+)?$|^0+:0+(?:\.0+)?$/.test(clock))return `${period}结束 · 等待更新`;
  return `${period} · ${clock || '计时暂不可用'}`;
}
const badge = game => `<span class="pill ${game.state==='in'?'live':''}">${game.state==='in'?'LIVE · '+h(gamePhase(game)):game.state==='post'?'FINAL · 已结束':h(gamePhase(game))}</span>`;
function intro(eyebrow,title,sub,actions=''){return `<div class="page-intro"><div><div class="eyebrow">${eyebrow}</div><h1>${h(title)}</h1><p class="subtitle">${h(sub)}</p></div><div class="intro-actions">${actions}</div></div>`;}
const exportButton = () => `<button class="btn" data-action="export">${icon('download')}导出数据</button>`;
const dateTools = () => `<div class="date-tools"><button class="date-arrow" data-action="date-prev" aria-label="前一天">‹</button><label class="date-picker">${icon('calendar')}<input type="date" data-input="date" aria-label="选择美国东部比赛日期" value="${dateISO(S.date)}"></label><button class="date-arrow" data-action="date-next" aria-label="后一天">›</button></div>`;
const empty = (title,sub,action='') => `<div class="empty">${icon('ball')}<h2>${h(title)}</h2><p>${h(sub)}</p>${action}</div>`;
const retry = error => empty('暂时没能连接赛场',error.message,`<button class="btn primary" data-action="refresh">${icon('refresh')}重新加载</button>`);
const metricCards = items => `<div class="page-metrics">${items.map(([label,value,unit='',note=''])=>`<div class="metric-card"><span class="label">${h(label)}</span><strong>${h(value)}<small>${h(unit)}</small></strong><p>${h(note)}</p></div>`).join('')}</div>`;
function scoreCard(g){return `<button class="score-card" data-action="game" data-id="${h(g.id)}" aria-label="查看${h(g.away?.name)}对${h(g.home?.name)}比赛详情"><div class="score-card-top">${badge(g)}<span>${h(beijingTime(g.date))}</span></div>${[g.away,g.home].filter(Boolean).map(t=>`<div class="score-team">${image(t.logo)}<span>${h(t.name)}</span><b class="${g.state==='post'&&!t.winner?'loser':''}">${g.state==='pre'?'—':integer(t.score)}</b></div>`).join('')}<div class="score-card-foot"><span>${h(g.venue || 'NBA')}</span><span>比赛分析 ↗</span></div></button>`;}
function featureMatch(g){return `<div class="feature-match">${featureSide(g.away)}<div class="feature-score">${g.state==='pre'?'VS':`${integer(g.away?.score)}<span class="score-dash">:</span>${integer(g.home?.score)}`}<small>${g.state==='pre'?h(beijingTime(g.date)):g.state==='post'?'全场比分':h(gamePhase(g))}</small></div>${featureSide(g.home)}</div>`;}
function featureSide(t){return `<div class="feature-team">${image(t?.logo)}<b>${h(t?.name || '待定')}</b><span>${h(t?.abbr)}</span></div>`;}
const leaderRows = players => players.map((p,i)=>`<a href="#player/${h(p.id)}" class="leader-row"><span class="rank">${String(i+1).padStart(2,'0')}</span><span class="player-thumb">${image(p.image)}</span><div class="leader-identity"><div class="player-name">${h(p.name)}</div><div class="player-en">${h(p.name_en)} · ${h(S.teams.find(t=>t.id===p.team_id)?.abbr || '')}</div></div><div class="leader-value">${f(p.value)}<small>${metrics[S.metric][1]}</small></div></a>`).join('');
function miniStandings(conf){return `<table class="mini-standings"><thead><tr><th>球队</th><th>胜 / 负</th><th>胜率</th></tr></thead><tbody>${(conf?.rows || []).slice(0,5).map((r,i)=>`<tr><td><div class="mini-team"><span>${i+1}</span>${image(r.team.logo)}<a href="#team/${h(r.team.id)}">${h(r.team.name)}</a></div></td><td>${integer(r.wins)}–${integer(r.losses)}</td><td class="positive">${pct(r.pct==null?null:r.pct*100)}</td></tr>`).join('')}</tbody></table>`;}
function overviewBrief(games){return `${h(dateLabel(S.date))}，${games.length?`${games.length} 场对决。`:'等待下一次精彩。'}从比分到表现，发现比赛的另一面。`;}
function overviewScores(games){
  if(!games.length)return empty('这个比赛日暂无赛程','点击左右箭头或使用日期选择器查看其他比赛日。');
  const pages=Math.ceil(games.length/scorePageSize);
  S.scorePage=Math.max(0,Math.min(S.scorePage,pages-1));
  const start=S.scorePage*scorePageSize,end=Math.min(start+scorePageSize,games.length);
  return `<div class="score-strip">${games.slice(start,end).map(scoreCard).join('')}</div><div class="score-page-meta"><span>${start+1}–${end} / ${games.length} 场</span><span>${S.scorePage<pages-1?'右箭头查看当天更多比赛 →':'当天比赛已展示完 · 右箭头进入下一天 →'}</span></div>`;
}
function syncOverviewScoreControls(){
  if(S.route!=='overview')return;
  const scores=$('#overviewScores');if(!scores)return;
  const busy=scores.getAttribute('aria-busy')==='true';
  const pages=S.scoreDate===S.date?Math.max(1,Math.ceil(S.games.length/scorePageSize)):1;
  const previous=$('[data-action="date-prev"]'),next=$('[data-action="date-next"]');
  for(const [button,label] of [[previous,S.scoreDate===S.date&&S.scorePage>0?'上一组比赛':'前一天'],[next,S.scoreDate===S.date&&S.scorePage<pages-1?'下一组比赛':'后一天']]){
    if(button){button.disabled=busy;button.setAttribute('aria-label',label);button.title=label;}
  }
}
function stepOverviewScores(direction){
  const scores=$('#overviewScores');
  if(S.route!=='overview'||!scores){shiftDate(direction);return;}
  if(scores.getAttribute('aria-busy')==='true')return;
  const page=S.scorePage+direction,pages=Math.ceil(S.games.length/scorePageSize);
  if(S.scoreDate===S.date&&page>=0&&page<pages){
    S.scorePage=page;scores.innerHTML=overviewScores(S.games);syncOverviewScoreControls();
  }else shiftDate(direction,direction<0?'last':'first');
}
scoreViewport.addEventListener('change',()=>{
  const first=S.scorePage*scorePageSize;
  scorePageSize=scoreViewport.matches?1:3;
  S.scorePage=Math.floor(first/scorePageSize);
  const scores=$('#overviewScores');
  if(S.route==='overview'&&scores&&S.scoreDate===S.date&&scores.getAttribute('aria-busy')!=='true'){
    scores.innerHTML=overviewScores(S.games);syncOverviewScoreControls();
  }
});
function overviewFeature(games){
  const featured=games.find(g=>g.state==='in') || games.find(g=>g.state==='post') || games[0];
  return `<div class="feature-top"><span class="eyebrow">${featured?'MATCH SPOTLIGHT / 焦点对决':'THE NEXT CHAPTER'}</span>${featured?badge(featured):'<span class="pill">休赛日</span>'}</div>${featured?featureMatch(featured):'<div><h2>留一点期待，<br>给下一场比赛。</h2><p class="subtitle">切换比赛日期，重温精彩对决。</p></div>'}<div class="feature-bottom"><span>${featured?h(featured.venue || 'NBA 赛场'):h(seasonName(S.season))+' NBA'}</span>${featured?`<button class="text-link" data-action="game" data-id="${h(featured.id)}">进入比赛 ${icon('arrow')}</button>`:'<a href="#games" class="text-link">浏览赛程 ↗</a>'}</div>`;
}
function overviewInsight(games){
  const closeGames=games.filter(g=>g.state==='post'&&g.home&&g.away).sort((a,b)=>Math.abs(a.home.score-a.away.score)-Math.abs(b.home.score-b.away.score));
  return `<span class="insight-icon">${closeGames.length?integer(Math.abs(closeGames[0].home.score-closeGames[0].away.score)):'↗'}</span><div><h3>${closeGames.length?'分之差，比赛的悬念留到最后':'建立你的篮球观察清单'}</h3><p>${closeGames.length?h(closeGames[0].away.name+' 与 '+closeGames[0].home.name+' 是当天分差最小的已结束对决。'):'关注喜欢的球队与球员，让每一次打开都有你的主场。'}</p></div><a class="text-link" href="#saved">我的主场 ${icon('arrow')}</a>`;
}
async function overview(signal){
  if(!['pts','reb','ast'].includes(S.metric))S.metric='pts';
  const results=await Promise.allSettled([api(`/api/games/${S.date}`,signal),api(`/api/leaders?season=${S.season}&metric=${S.metric}`,signal),api(`/api/standings?season=${S.season}`,signal)]); if(signal.aborted) return;
  const [games,leaders,standing]=results.map(r=>r.status==='fulfilled'?r.value:null);metadata([games,leaders,standing]);
  const failures=results.filter(r=>r.status==='rejected');if(failures.length) notice('部分数据暂不可用，可重新加载。'+failures.map(r=>r.reason.message).join(' '));
  S.games=games?.data.games || [];S.data={leaders:leaders?.data,standing:standing?.data};
  if(S.scoreDate!==S.date)S.scorePage=0;
  S.scoreDate=S.date;
  $('#view').innerHTML=intro('YOUR DAILY BASKETBALL BRIEF','全场视野','每一场比赛，每一份热爱。',`<a class="btn" href="#compare">${icon('compare')}球员对比</a><button class="btn primary" data-action="refresh">${icon('refresh')}刷新赛场</button>`)+`<div class="hero-grid"><section class="hero"><div class="eyebrow"><i></i> THE COURT IS CALLING</div><span class="hero-index">82</span><h2>每一场，<br>都值得<em>解读。</em></h2><p id="overviewBrief">${overviewBrief(S.games)}</p><a class="btn lime" href="#games">进入今日赛场 ${icon('arrow')}</a>${court}<span class="hero-tag">BEYOND THE SCORE</span></section><section class="feature-game" id="overviewFeature">${overviewFeature(S.games)}</section></div><section><div class="section-heading"><h2>赛场速递 <span>ON THE COURT</span></h2>${dateTools()}</div><div id="overviewScores" aria-busy="false">${overviewScores(S.games)}</div></section><div class="dashboard-lower"><section class="panel"><div class="panel-heading"><div><h2>球员风向标</h2><div class="eyebrow">${h(seasonName(S.season))} · REGULAR SEASON</div></div><div class="mini-tabs">${['pts','reb','ast'].map(m=>`<button data-action="metric" data-value="${m}" class="${S.metric===m?'active':''}">${metrics[m][0]}</button>`).join('')}</div></div>${leaders?.data.players.length?leaderRows(leaders.data.players.slice(0,5)):empty('榜单暂未就绪','赛季数据发布后会在这里更新。')}<div class="panel-foot"><span>赛季场均 · 数据源排名口径</span><a class="text-link" href="#leaders">完整榜单 ↗</a></div></section><section class="panel"><div class="panel-heading"><div><h2>联盟格局</h2><div class="eyebrow">THE RACE TO THE PLAYOFFS</div></div><div class="mini-tabs">${[0,1].map(i=>`<button data-action="conference" data-value="${i}" class="${S.conference===i?'active':''}">${i===0?'东部':'西部'}</button>`).join('')}</div></div>${miniStandings(standing?.data.conferences[S.conference])}<div class="panel-foot"><span>${h(seasonName(S.season))} 常规赛</span><a class="text-link" href="#teams">全部排名 ↗</a></div></section></div><div class="insight" id="overviewInsight">${overviewInsight(S.games)}</div>`;
  syncOverviewScoreControls();scheduleLive();
}
async function gamesPage(signal){
  const res=await api(`/api/games/${S.date}`,signal);if(signal.aborted)return;metadata([res]);S.games=res.data.games;
  const finished=S.games.filter(g=>g.state==='post'),live=S.games.filter(g=>g.state==='in');
  $('#view').innerHTML=intro('EVERY POSSESSION MATTERS','比赛中心','比赛日期按美国东部时间查询，开赛时间以北京时间展示。',`<button class="btn" data-action="today">今日赛程</button><button class="btn primary" data-action="refresh">${icon('refresh')}刷新</button>`)+metricCards([['当日对决',S.games.length,'场'],['进行中',live.length,'LIVE'],['已结束',finished.length,'FINAL'],['待开赛',S.games.filter(g=>g.state==='pre').length,'UP NEXT']])+`<div class="toolbar"><div class="segmented">${[['all','全部比赛'],['in','进行中'],['pre','待开赛'],['post','已结束'],['saved','我关注的']].map(([v,t])=>`<button data-action="game-filter" data-value="${v}" class="${S.gameFilter===v?'active':''}">${t}</button>`).join('')}</div>${dateTools()}</div><div id="gamesGrid"></div>`;
  renderGames();scheduleLive();S.exportRows=S.games.map(g=>({比赛日:S.date,客队:g.away?.name,主队:g.home?.name,客队得分:g.state==='pre'?'':g.away?.score,主队得分:g.state==='pre'?'':g.home?.score,状态:g.status,开赛时间:g.date}));S.exportName='games-'+S.date;
}
function renderGames(){const rows=S.games.filter(g=>S.gameFilter==='all'||(S.gameFilter==='saved'?S.favorites.some(x=>x.kind==='team'&&[g.home?.id,g.away?.id].includes(x.id)):g.state===S.gameFilter));$('#gamesGrid').innerHTML=rows.length?`<div class="games-grid">${rows.map(scoreCard).join('')}</div>`:empty('暂无符合条件的比赛',S.gameFilter==='saved'?'先在球队页面关注喜欢的球队，再回来查看它们的比赛。':'试试其他筛选条件或比赛日期。');}
function searchField(slot='player'){return `<div class="search-field">${icon('search')}<input type="search" data-search="${slot}" placeholder="搜索球员中英文名字…" aria-label="${slot==='player'?'搜索球员':'搜索对比球员 '+slot}" autocomplete="off"><span class="shortcut">/</span><div class="search-results" hidden role="region" aria-label="搜索结果"></div></div>`;}
function playersPage(){
  $('#view').innerHTML=intro('THE PEOPLE BEHIND THE NUMBERS','球员档案','沿着数据的轨迹，读懂一位球员的生涯。',`<a href="#compare" class="btn primary">${icon('compare')}进入球员对比</a>`)+searchField()+`<div class="section-heading" style="margin-top:32px"><h2>从他们开始 <span>PLAYER SPOTLIGHT</span></h2><span class="count-label">生涯数据 · 常规赛 & 季后赛</span></div><div class="quick-players">${popular.map(p=>`<a class="player-card" href="#player/${p.id}"><div class="player-card-art" data-number="${p.jersey}">${image('https://a.espncdn.com/i/headshots/nba/players/full/'+p.id+'.png',p.name)}</div><div class="player-card-info"><div class="player-name">${p.name}</div><div class="player-en">${p.name_en}</div><span>探索球员档案 ↗</span></div></a>`).join('')}</div><div class="insight"><span class="insight-icon">VS</span><div><h3>让数据，展开一场对话</h3><p>选择任意两位球员，对照生涯表现或所选赛季的场均数据。</p></div><a href="#compare" class="text-link">开始对比 ${icon('arrow')}</a></div>`;
}
function saveButton(kind,data){const exists=S.favorites.some(x=>x.kind===kind&&x.id===data.id);return `<button class="icon-btn ${exists?'saved':''}" data-action="save" data-kind="${kind}" data-id="${h(data.id)}" aria-label="${exists?'取消关注':'关注'}${h(data.name)}" aria-pressed="${exists}">${icon('star')}</button>`;}
function careerRows(player){
  // A traded season may include team splits and a total row. A chart needs one point per season.
  const grouped=new Map();for(const row of player.seasons){if(!grouped.has(row.year))grouped.set(row.year,[]);grouped.get(row.year).push(row);}
  return [...grouped.values()].map(rows=>{
    const total=rows.find(r=>['0','-1'].includes(r.team.id)||/total|tot/i.test(r.team.abbr));if(total)return total;if(rows.length===1)return rows[0];
    const gp=rows.reduce((sum,r)=>sum+(r.stats.gp || 0),0),stats={gp};
    for(const key of ['pts','reb','ast','stl','blk','min'])stats[key]=gp?rows.reduce((sum,r)=>sum+(r.stats[key] || 0)*(r.stats.gp || 0),0)/gp:null;
    return {...rows[0],stats};
  }).sort((a,b)=>a.year-b.year);
}
function lineChart(player){
  const rows=careerRows(player).filter(r=>r.stats[S.chart]!=null);if(!rows.length)return empty('暂无赛季曲线','该比赛类型尚无可用数据。');
  const W=580,H=210,L=32,R=15,T=18,B=28,max=Math.max(5,...rows.map(r=>r.stats[S.chart]))*1.12;
  const xy=rows.map((r,i)=>[L+i*(W-L-R)/Math.max(1,rows.length-1),H-B-r.stats[S.chart]/max*(H-T-B)]);
  const points=xy.map(p=>p.join(',')).join(' ');
  return `<svg class="career-chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="${h(metrics[S.chart][0])}逐赛季变化"><defs><linearGradient id="chartFill" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#a6c778" stop-opacity=".35"/><stop offset="1" stop-color="#a6c778" stop-opacity="0"/></linearGradient></defs>${[0,.25,.5,.75,1].map(n=>`<line class="chart-grid" x1="${L}" x2="${W-R}" y1="${H-B-n*(H-T-B)}" y2="${H-B-n*(H-T-B)}"/><text class="chart-label" x="3" y="${H-B-n*(H-T-B)+3}">${integer(n*max)}</text>`).join('')}<polygon points="${L},${H-B} ${points} ${xy.at(-1)[0]},${H-B}" fill="url(#chartFill)"/><polyline points="${points}" class="chart-path"/>${xy.map(([x,y],i)=>`<circle class="chart-dot" cx="${x}" cy="${y}" r="3"><title>${h(rows[i].season)}：${f(rows[i].stats[S.chart])}</title></circle>${i%Math.max(1,Math.ceil(rows.length/6))===0||i===rows.length-1?`<text class="chart-label" text-anchor="middle" x="${x}" y="${H-5}">${h(rows[i].season)}</text>`:''}`).join('')}</svg>`;
}
function statsTable(rows, firstLabel='球员', includeSeason=false){
  const cols=[['gp','出场'],['min','时间'],['pts','得分'],['reb','篮板'],['ast','助攻'],['stl','抢断'],['blk','盖帽'],['tov','失误'],['fg_pct','投篮%'],['three_pct','三分%'],['ft_pct','罚球%']];
  return `<div class="table-scroll"><table class="data-table"><thead><tr><th>${firstLabel}</th>${includeSeason?'<th>球队</th>':''}${cols.map(([,v])=>`<th>${v}</th>`).join('')}</tr></thead><tbody>${rows.map(row=>`<tr><td>${includeSeason?h(row.season):`<a href="#player/${h(row.id)}" class="player-name">${h(row.name)}</a><div class="player-en">${h(row.position || '')}${row.starter?' · 首发':''}${row.dnp?' · 未出场':''}</div>`}</td>${includeSeason?`<td>${h(row.team.abbr || 'TOT')}</td>`:''}${cols.map(([key])=>`<td class="${key==='pts'?'highlight':''}">${row.dnp?'—':key==='gp'?integer(row.stats[key]):f(row.stats[key])}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
}
async function playerPage(signal){
  const res=await api(`/api/player/${S.id}?type=${S.playerType}`,signal);if(signal.aborted)return;metadata([res]);const p=S.data=res.data;
  $('#view').innerHTML=intro('PLAYER INTELLIGENCE','球员档案','从第一场比赛，到每一个生涯里程碑。',exportButton())+`<section class="player-hero"><div class="player-hero-copy"><div class="eyebrow">${h(p.position)} / #${h(p.jersey)} / ${h(p.team?.name || 'NBA')}</div><h1>${h(p.name)}</h1><div class="english-name">${h(p.name_en)}</div><div class="player-bio"><span>${h(p.age || '—')} 岁</span><span>${h(p.height)}</span><span>${h(p.weight)}</span></div><div class="hero-actions">${saveButton('player',p)}<button class="btn lime" data-action="compare-player" data-id="${h(p.id)}">${icon('compare')}加入对比</button></div></div><span class="player-jersey">${h(p.jersey)}</span>${image(p.image,p.name,'player-portrait')}</section><div class="toolbar"><div class="segmented">${[['regular','常规赛'],['playoffs','季后赛']].map(([v,t])=>`<button data-action="player-type" data-value="${v}" class="${S.playerType===v?'active':''}">${t}</button>`).join('')}</div><span class="count-label">${S.playerType==='regular'?'常规赛':'季后赛'} · 生涯场均数据</span></div>`+metricCards([['场均得分',f(p.career.pts),'PPG','生涯总得分 '+integer(p.career_totals.pts)],['场均篮板',f(p.career.reb),'RPG','生涯总篮板 '+integer(p.career_totals.reb)],['场均助攻',f(p.career.ast),'APG','生涯总助攻 '+integer(p.career_totals.ast)],['生涯出场',integer(p.career.gp),'GAMES','投篮命中率 '+pct(p.career.fg_pct)]])+`<div class="player-layout"><section class="panel chart-panel"><div class="chart-top"><h2>赛季轨迹</h2><div class="mini-tabs">${['pts','reb','ast'].map(m=>`<button data-action="chart" data-value="${m}" class="${S.chart===m?'active':''}">${metrics[m][0]}</button>`).join('')}</div></div><div id="careerChart">${lineChart(p)}</div></section><section class="panel"><div class="panel-heading"><h2>生涯荣誉</h2><span class="eyebrow">CAREER HONORS</span></div><div class="awards-list">${p.awards.slice(0,6).map(a=>`<div class="award" title="${h(a.seasons.join('、'))}"><strong>${h(a.count)}</strong>${h(a.name)}</div>`).join('') || '<p class="subtitle">数据源尚未提供荣誉信息。</p>'}</div><p class="awards-note">荣誉为整个生涯范围；悬停查看对应年份。</p></section></div><section class="panel"><div class="panel-heading"><h2>逐赛季表现</h2><span class="eyebrow">SEASON BY SEASON · 场均</span></div>${p.seasons.length?statsTable([...p.seasons].reverse(),'赛季',true):empty('暂无该类型的比赛记录','可以切换常规赛或季后赛查看。')}</section>${p.advanced.length?`<div class="insight"><span class="insight-icon">+</span><div><h3>更多生涯数据</h3><p>${p.advanced.map(a=>h(a.label)+' '+h(a.value)).join('　·　')}</p></div></div>`:''}`;
  S.exportRows=p.seasons.map(r=>({赛季:r.season,球队:r.team.abbr,...r.stats}));S.exportName='player-'+p.id+'-'+S.playerType;
}
async function standingsPage(signal){
  const res=await api(`/api/standings?season=${S.season}`,signal);if(signal.aborted)return;metadata([res]);S.data=res.data;
  $('#view').innerHTML=intro('THE LEAGUE LANDSCAPE','球队与排名','漫长赛季的每一步，都写在排名里。',exportButton())+`<div class="team-picker">${S.teams.map(t=>`<a class="team-chip" href="#team/${h(t.id)}">${image(t.logo)}${h(t.name)}</a>`).join('')}</div><div class="toolbar"><div class="segmented">${[0,1].map(i=>`<button data-action="conference" data-value="${i}" class="${S.conference===i?'active':''}">${i===0?'东部联盟':'西部联盟'}</button>`).join('')}</div><span class="count-label">${seasonName(S.season)} 常规赛 · 点击表头排序</span></div><div id="standingTable"></div><div class="standing-legend"><span><i></i>1–6 直接晋级区</span><span><i></i>7–10 附加赛区</span><span>赛季结束前，排名持续变化</span></div>`;
  renderStandings();
}
function renderStandings(sort='pct'){
  const original=S.data.conferences[S.conference]?.rows || [],rows=[...original].sort((a,b)=>(b[sort] ?? -Infinity)-(a[sort] ?? -Infinity));
  $('#standingTable').innerHTML=rows.length?`<section class="panel"><div class="table-scroll"><table class="data-table"><thead><tr><th>排名 / 球队</th>${[['wins','胜'],['losses','负'],['pct','胜率'],['diff','净胜分'],['ppg','场均得分'],['oppg','场均失分']].map(([k,t])=>`<th><button data-action="standing-sort" data-value="${k}">${t} ${sort===k?'↓':''}</button></th>`).join('')}<th>胜差</th><th>近十场</th><th>走势</th><th>关注</th></tr></thead><tbody>${rows.map(r=>{const rank=original.indexOf(r)+1;return `<tr><td><div class="team-cell"><span class="rank-cell ${rank<=6?'playoff':''}">${String(rank).padStart(2,'0')}</span>${image(r.team.logo)}<a href="#team/${h(r.team.id)}">${h(r.team.name)}<div class="player-en">${h(r.team.name_en)}</div></a></div></td><td>${integer(r.wins)}</td><td>${integer(r.losses)}</td><td class="highlight">${pct(r.pct==null?null:r.pct*100)}</td><td class="${r.diff>=0?'positive':'negative'}">${r.diff>0?'+':''}${f(r.diff)}</td><td>${f(r.ppg)}</td><td>${f(r.oppg)}</td><td>${h(r.gb)}</td><td>${h(r.last10)}</td><td class="${r.streak.startsWith('W')?'positive':'negative'}">${h(r.streak)}</td><td>${saveButton('team',r.team)}</td></tr>`;}).join('')}</tbody></table></div></section>`:empty('排名尚未发布','可以选择已完成的赛季查看联盟格局。');
  S.exportRows=rows.map(r=>({排名:original.indexOf(r)+1,球队:r.team.name,胜:r.wins,负:r.losses,胜率:r.pct,场均得分:r.ppg,场均失分:r.oppg,净胜分:r.diff}));S.exportName='standings-'+S.season;
}
async function teamPage(signal){
  const res=await api(`/api/team/${S.id}?season=${S.season}`,signal);if(signal.aborted)return;metadata([res]);const t=S.data=res.data,s=t.stats;
  $('#view').innerHTML=intro('ONE TEAM. ONE IDENTITY.','球队档案',`${seasonName(S.season)} 赛季阵容与表现`,exportButton())+`<div class="team-picker">${S.teams.map(x=>`<a class="team-chip ${x.id===t.id?'active':''}" href="#team/${h(x.id)}">${image(x.logo)}${h(x.name)}</a>`).join('')}</div><div class="team-banner">${image(t.logo,t.name)}<div><div class="eyebrow">TEAM PROFILE / ${h(t.abbr)}</div><h1>${h(t.name)}</h1><p>${h(t.name_en)} · ${seasonName(S.season)}</p></div>${saveButton('team',t)}</div>`+metricCards([['场均得分',f(s.pts),'PPG'],['场均篮板',f(s.reb),'RPG'],['场均助攻',f(s.ast),'APG'],['投篮命中率',pct(s.fg_pct),'FG%']])+`<section class="panel"><div class="panel-heading"><h2>${h(t.roster_label || "赛季阵容")}</h2><span class="eyebrow">${t.roster.length} PLAYERS · 场均</span></div>${t.roster.length?statsTable(t.roster):empty('所选赛季阵容暂不可用','请切换赛季或稍后重试。')}</section><p class="source-caption">${h(t.roster_note)}阵容不是任意历史时点的实时快照。</p><div class="insight"><span class="insight-icon">3PT</span><div><h3>投篮与防守</h3><p>三分命中率 ${pct(s.three_pct)}　·　罚球命中率 ${pct(s.ft_pct)}　·　场均抢断 ${f(s.stl)}　·　场均盖帽 ${f(s.blk)}　·　场均失误 ${f(s.tov)}</p></div></div>`;
  S.exportRows=t.roster.map(p=>({球员:p.name,英文名:p.name_en,位置:p.position,...p.stats}));S.exportName='roster-'+t.abbr+'-'+S.season;
}
async function leadersPage(signal){
  const res=await api(`/api/leaders?season=${S.season}&metric=${S.metric}`,signal);if(signal.aborted)return;metadata([res]);S.data=res.data;const players=res.data.players,metric=metrics[S.metric];
  $('#view').innerHTML=intro('LET THE NUMBERS SPEAK','数据风向标','找到这个赛季，最值得关注的名字。',exportButton())+`<div class="toolbar"><div class="segmented">${Object.entries(metrics).map(([k,[label]])=>`<button data-action="metric" data-value="${k}" class="${S.metric===k?'active':''}">${label}榜</button>`).join('')}</div><span class="count-label">${seasonName(S.season)} 常规赛</span></div>${players.length?`<div class="leader-podium">${players.slice(0,3).map((p,i)=>`<a class="podium-card" href="#player/${h(p.id)}"><span class="eyebrow">${metric[1]} LEADER</span><span class="podium-rank">0${i+1}</span><h3>${h(p.name)}</h3><div class="player-en">${h(p.name_en)}</div><div class="podium-value">${f(p.value)}<small>${metric[1]}</small></div>${image(p.image)}</a>`).join('')}</div><section class="panel"><div class="panel-heading"><h2>${metric[0]}榜 TOP ${players.length}</h2><span class="eyebrow">THE LEAGUE'S BEST</span></div>${leaderRows(players)}<div class="panel-foot"><span>排名、出场资格与统计范围采用数据源口径。</span><span>ESPN</span></div></section>`:empty('本赛季榜单尚未就绪','赛季初可能还没有符合统计资格的球员，可切换上一赛季查看。')}`;
  S.exportRows=players.map((p,i)=>({排名:i+1,球员:p.name,英文名:p.name_en,[metric[1]]:p.value}));S.exportName='leaders-'+S.metric+'-'+S.season;
}
function comparisonStats(p){if(S.compareMode==='career')return p.career;return careerRows(p).find(r=>r.year===S.season)?.stats || {};}
function radar(players){
  const dimensions=[['pts','得分',50],['reb','篮板',20],['ast','助攻',15],['stl','抢断',4],['blk','盖帽',5],['fg_pct','投篮%',100]],cx=170,cy=145,r=100;
  const point=(i,ratio)=>[cx+Math.sin(i*Math.PI/3)*r*ratio,cy-Math.cos(i*Math.PI/3)*r*ratio];
  const polygon=ratio=>dimensions.map((_,i)=>point(i,ratio).join(',')).join(' ');
  return `<svg class="radar" viewBox="0 0 340 300" role="img" aria-label="六项数据雷达对比">${[.25,.5,.75,1].map(n=>`<polygon points="${polygon(n)}" fill="${n===1?'#f5f7ee':'none'}" stroke="#dce4cf" stroke-width="1"/>`).reverse().join('')}${dimensions.map(([,label],i)=>{const[x,y]=point(i,1.25),[px,py]=point(i,1);return `<line x1="${cx}" y1="${cy}" x2="${px}" y2="${py}" stroke="#e1e7d8"/><text x="${x}" y="${y+4}" text-anchor="middle" class="chart-label">${label}</text>`;}).join('')}${players.map((p,index)=>{const stats=comparisonStats(p);return `<polygon points="${dimensions.map(([key,,max],i)=>point(i,Math.min(1,(stats[key] || 0)/max)).join(',')).join(' ')}" stroke="${index?'#e69b67':'#729e3e'}" fill="${index?'#e69b6725':'#729e3e30'}" stroke-width="2"/>`;}).join('')}</svg>`;
}
async function comparePage(signal){
  const results=await Promise.all(S.compareIds.map(id=>id?api(`/api/player/${id}?type=regular`,signal):null));if(signal.aborted)return;metadata(results);S.compare=results.map(r=>r?.data);
  renderCompare();
}
function renderCompare(){
  $('#view').innerHTML=intro('GREATNESS, SIDE BY SIDE','球员对比','两位球员，同一个尺度。让表现自己说话。',exportButton())+`<div class="compare-slots">${S.compare.map((p,i)=>`<section class="compare-slot"><div class="eyebrow">PLAYER ${i?'B / CHALLENGER':'A / THE BENCHMARK'}</div>${searchField(String(i))}${p?`<div class="compare-identity">${image(p.image)}<div><a href="#player/${h(p.id)}"><h3>${h(p.name)}</h3></a><p>${h(p.name_en)} · ${h(p.position)}</p></div></div>`:'<p class="subtitle">搜索并选择一位球员。</p>'}</section>`).join('')}</div><div class="toolbar"><div class="segmented">${[['career','生涯场均'],['season',seasonName(S.season)+' 赛季']].map(([v,t])=>`<button data-action="compare-mode" data-value="${v}" class="${S.compareMode===v?'active':''}">${t}</button>`).join('')}</div><span class="count-label">常规赛 · ${S.compareMode==='career'?'生涯范围不受顶部赛季影响':'所选赛季汇总'}</span></div><div id="compareBody"></div>`;
  const [a,b]=S.compare;if(!a||!b){$('#compareBody').innerHTML=empty('为这场对话，选好两位主角','使用上方搜索框选择球员。');return;}
  const sa=comparisonStats(a),sb=comparisonStats(b);
  if(S.compareMode==='season'&&(!Object.keys(sa).length||!Object.keys(sb).length)){$('#compareBody').innerHTML=empty('所选赛季数据不完整','其中一位球员没有该赛季数据，请切换赛季或使用生涯场均。');return;}
  const cols=[['pts','场均得分'],['reb','场均篮板'],['ast','场均助攻'],['stl','场均抢断'],['blk','场均盖帽'],['fg_pct','投篮命中率'],['three_pct','三分命中率'],['ft_pct','罚球命中率']];
  $('#compareBody').innerHTML=`<div class="compare-content"><section class="panel panel-body">${radar([a,b])}<div class="compare-legend"><span><i></i>${h(a.name)}</span><span><i></i>${h(b.name)}</span></div><p class="source-caption">固定量程：得分50 / 篮板20 / 助攻15 / 抢断4 / 盖帽5 / 投篮100%。缺失维度不构成评价。</p></section><section class="panel">${cols.map(([key,label])=>{const av=sa[key],bv=sb[key],max=Math.max(av || 0,bv || 0,1);return `<div class="comparison-row"><div class="comparison-val ${av!=null&&bv!=null&&av>bv?'win':''}">${f(av)}${key.endsWith('pct')&&av!=null?'%':''}<div class="comparison-bar"><i style="width:${(av || 0)/max*100}%"></i></div></div><span class="comparison-label">${label}</span><div class="comparison-val ${av!=null&&bv!=null&&bv>av?'win':''}">${f(bv)}${key.endsWith('pct')&&bv!=null?'%':''}<div class="comparison-bar"><i style="width:${(bv || 0)/max*100}%"></i></div></div></div>`;}).join('')}</section></div>`;
  S.exportRows=cols.map(([key,label])=>({指标:label,[a.name]:sa[key],[b.name]:sb[key]}));S.exportName='compare-'+a.id+'-'+b.id;
}
async function savedPage(signal){
  const res=await api(`/api/games/${S.date}`,signal);if(signal.aborted)return;metadata([res]);const watched=res.data.games.filter(g=>S.favorites.some(x=>x.kind==='team'&&[g.home?.id,g.away?.id].includes(x.id)));
  $('#view').innerHTML=intro('THIS IS YOUR HOME COURT','我的主场','把热爱留在这里，关注球队与球员。')+`<div class="saved-intro">${icon('star')}<div><h2>你的篮球，自成主场。</h2><p>关注清单保存在当前浏览器，无需登录。已关注 ${S.favorites.length} 个球队与球员。</p></div></div>${S.favorites.length?`<div class="follow-grid">${S.favorites.map(p=>`<article class="follow-card">${image(p.image)}<div><a href="#${p.kind}/${h(p.id)}">${h(p.name)}</a><p>${p.kind==='team'?'球队档案':'球员生涯'} ↗</p></div>${saveButton(p.kind,p)}</article>`).join('')}</div>`:empty('主场，等你来定义','在球队排名或球员档案中点击星标，即可加入关注。','<a href="#teams" class="btn primary">发现喜欢的球队 ↗</a>')}<div class="section-heading"><h2>关注球队的比赛</h2>${dateTools()}</div>${watched.length?`<div class="games-grid">${watched.map(scoreCard).join('')}</div>`:empty('这个比赛日，关注球队暂无赛程','切换日期查看其他比赛日，或再关注几支球队。')}`;
}
function dialogHeader(){return `<div class="dialog-top"><span class="eyebrow">GAME INTELLIGENCE / 比赛分析</span><div class="dialog-actions"><button class="icon-btn" data-action="game-refresh" aria-label="刷新比赛分析">${icon('refresh')}</button><button class="icon-btn" data-action="close-dialog" aria-label="关闭比赛详情">${icon('close')}</button></div></div>`;}
function gameMatchMarkup(g){
  const quarters=Math.max(g.home?.quarters.length || 0,g.away?.quarters.length || 0);
  return `<div class="feature-top"><span>${h(beijingTime(g.date))} · 北京时间</span>${badge(g)}</div>${featureMatch(g)}${quarters?`<table class="quarter-table"><thead><tr><th>球队</th>${Array.from({length:quarters},(_,i)=>`<th>${i<4?'Q'+(i+1):'OT'+(i-3)}</th>`).join('')}<th>总分</th></tr></thead><tbody>${[g.away,g.home].map(t=>`<tr><td>${h(t.name)}</td>${Array.from({length:quarters},(_,i)=>`<td>${integer(t.quarters[i])}</td>`).join('')}<td>${integer(t.score)}</td></tr>`).join('')}</tbody></table>`:''}`;
}
function gameStatsMarkup(g){
  const stats=g.team_stats || [],box=g.boxscore || [];
  const sides=[g.away,g.home].map(t=>stats.find(x=>x.team.id===t?.id)?.stats || {});
  const bars=[['totalRebounds','篮板'],['assists','助攻'],['turnovers','失误']].map(([key,label])=>{const a=parseFloat(sides[0][key])||0,b=parseFloat(sides[1][key])||0;return `<div><div class="stat-bar-head"><b>${h(sides[0][key] || '—')}</b><span>${label}</span><b>${h(sides[1][key] || '—')}</b></div><div class="dual-bar"><i style="width:${a+b?a/(a+b)*100:50}%"></i><i style="width:${a+b?b/(a+b)*100:50}%"></i></div></div>`;}).join('');
  return `${stats.length?`<div class="stat-bars">${bars}</div>`:''}${box.length?box.map(group=>`<section class="panel" style="margin-bottom:18px"><div class="panel-heading"><h2>${h(group.team.name)} · 技术统计</h2><button class="text-link" data-action="export-box" data-id="${h(group.team.id)}">${icon('download')}导出</button></div>${boxTable(group.players)}</section>`).join(''):empty(g.state==='pre'?'静候开场':'技术统计暂未发布','完整比赛数据将在数据源更新后显示。')}`;
}
function renderGameDialog(res){
  const g=res.data,dialog=$('#gameDialog'),scroll=dialog.scrollTop;
  const focused=document.activeElement,focusHref=focused?.getAttribute('href'),focusAction=focused?.dataset.action,focusId=focused?.dataset.id;
  if(!$('#dialogMatch'))$('#gameDialogBody').innerHTML='<div class="dialog-match" id="dialogMatch" role="status" aria-live="polite"></div><p class="dialog-live-status" id="dialogLiveStatus" role="status"></p><div id="dialogStats"></div><section class="plays" id="dialogPlays"></section><p class="source-caption" id="dialogSource"></p>';
  const plays=g.plays || [];
  const regions={
    '#dialogMatch':gameMatchMarkup(g),
    '#dialogStats':gameStatsMarkup(g),
    '#dialogPlays':plays.length?`<div class="section-heading"><h2>最后时刻 <span>RECENT POSSESSIONS</span></h2></div>${[...plays].reverse().slice(0,6).map(p=>`<div class="play-item"><span>${h(periodLabel(p.period))} · ${h(p.clock)}</span><p>${h(p.text)}</p></div>`).join('')}`:'',
    '#dialogSource':`数据来自 ESPN · 更新于 ${h(new Date(res.meta.updated_at).toLocaleString('zh-CN',{timeZone:'Asia/Shanghai'}))}（北京时间）`,
  };
  for(const [selector,html] of Object.entries(regions)){const node=$(selector);if(dialogMarkup.get(node)!==html){node.innerHTML=html;dialogMarkup.set(node,html);}}
  $('#dialogLiveStatus').textContent=res.meta.stale?'数据源暂不可用，正在展示缓存，比分与计时可能滞后。':g.state==='post'?'比赛已结束':g.state==='in'?'每 10 秒同步比分与计时 · 计时以赛场实际数据为准':'等待开赛 · 每 30 秒同步比赛状态';
  if(focused&&!focused.isConnected){
    const target=[...$('#gameDialogBody').querySelectorAll('a,button')].find(el=>focusHref?el.getAttribute('href')===focusHref:focusAction&&el.dataset.action===focusAction&&el.dataset.id===focusId);
    target?.focus({preventScroll:true});
  }
  dialog.scrollTop=scroll;
  S.dialogGame=g;
}
async function openGame(id){
  S.dialogGameId=id;S.dialogGame=null;
  const dialog=$('#gameDialog');if(!dialog.open)dialog.showModal();
  $('#gameDialogContent').innerHTML=dialogHeader()+'<div class="dialog-body" id="gameDialogBody"><div class="loading-detail"><span class="loader"></span><p>正在读取比赛技术统计…</p></div></div>';
  await refreshGameDialog();
}
async function refreshGameDialog(){
  const dialog=$('#gameDialog');if(!dialog.open||!S.dialogGameId)return;
  clearTimeout(dialogTimer);dialogController?.abort();
  const controller=dialogController=new AbortController(),signal=controller.signal,id=S.dialogGameId;
  const refresh=$('[data-action="game-refresh"]');if(refresh)refresh.disabled=true;
  try{
    const res=await api('/api/game/'+encodeURIComponent(id),signal);
    if(signal.aborted||!dialog.open||S.dialogGameId!==id)return;
    renderGameDialog(res);
  }catch(error){
    if(signal.aborted||!dialog.open)return;
    if(S.dialogGame)$('#dialogLiveStatus').textContent='同步失败，将自动重试。当前显示上次取得的比分与计时。';
    else $('#gameDialogBody').innerHTML=empty('比赛详情暂不可用',error.message,`<button class="btn primary" data-action="game-refresh">重新加载比赛分析</button>`);
  }finally{
    if(dialogController===controller){
      if(refresh?.isConnected)refresh.disabled=false;
      if(!signal.aborted&&dialog.open&&!document.hidden&&S.dialogGame?.state!=='post')dialogTimer=setTimeout(refreshGameDialog,S.dialogGame?.state==='pre'?30000:10000);
    }
  }
}
function stopGameDialogRefresh(){clearTimeout(dialogTimer);dialogController?.abort();}

function boxTable(players){const cols=[['min','时间'],['pts','得分'],['reb','篮板'],['ast','助攻'],['stl','抢断'],['blk','盖帽'],['tov','失误'],['pm','正负值']];return `<div class="table-scroll"><table class="data-table"><thead><tr><th>球员</th>${cols.map(([,label])=>`<th>${label}</th>`).join('')}<th>投篮</th><th>三分</th><th>罚球</th></tr></thead><tbody>${players.map(p=>`<tr><td><a href="#player/${h(p.id)}" class="player-name">${h(p.name)}</a><div class="player-en">${h(p.position)} ${p.dnp?'· 未出场':p.starter?'· 首发':''}</div></td>${cols.map(([key])=>`<td class="${key==='pts'?'highlight':''}">${p.dnp?'—':integer(p.stats[key])}</td>`).join('')}${['fg','three','ft'].map(k=>`<td>${p.dnp?'—':integer(p.stats[k+'m'])+'–'+integer(p.stats[k+'a'])}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;}
function exportCSV(rows,name){
  if(!rows.length){toast('暂无可导出的数据');return;}
  const keys=[...new Set(rows.flatMap(Object.keys))],cell=v=>'"'+String(v??'').replace(/^[=+@\t\r]/,"'").replaceAll('"','""')+'"';
  const csv='\uFEFF'+[keys.map(cell).join(','),...rows.map(r=>keys.map(k=>cell(r[k])).join(','))].join('\r\n');
  const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'})),a=document.createElement('a');a.href=url;a.download=name+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);toast('数据已导出');
}
function save(kind,id){
  const index=S.favorites.findIndex(x=>x.kind===kind&&x.id===id);
  if(index>=0){S.favorites.splice(index,1);toast('已取消关注');}
  else{
    const p=kind==='team'?S.teams.find(x=>x.id===id):(S.data?.id===id?S.data:S.compare.find(x=>x?.id===id));
    if(!p){toast('请先打开该档案再关注');return;}
    S.favorites.push({kind,id,name:p.name,image:kind==='team'?p.logo:p.image});toast('已加入我的主场');
  }
  try{localStorage.setItem('arena:favorites',JSON.stringify(S.favorites));}catch{toast('当前浏览器无法持久保存，关注仅本次有效');}
  updateSavedCount();
  document.querySelectorAll('[data-action="save"]').forEach(el=>{const exists=S.favorites.some(x=>x.kind===el.dataset.kind&&x.id===el.dataset.id);el.classList.toggle('saved',exists);el.setAttribute('aria-pressed',String(exists));el.setAttribute('aria-label',exists?'取消关注':'关注');});
  if(S.route==='saved')renderPage();
}
function updateSavedCount(){$('#savedCount').textContent=S.favorites.length;}
function scheduleLive(){clearTimeout(refreshTimer);if(!document.hidden&&S.date===S.config.date&&S.games.some(g=>g.state!=='post'))refreshTimer=setTimeout(()=>S.route==='overview'?updateOverviewGames(true):renderPage(true),S.games.some(g=>g.state==='in')?30000:60000);}
function writeURL(){const url=new URL(location.href);url.searchParams.set('date',S.date);url.searchParams.set('season',S.season);history.replaceState(null,'',url);}
function dateChanged(landing='first'){
  writeURL();
  document.querySelectorAll('[data-input="date"]').forEach(input=>input.value=dateISO(S.date));
  if(S.route==='overview'&&$('#overviewScores'))updateOverviewGames(false,landing);
  else renderPage();
}
function shiftDate(offset,landing='first'){const date=new Date(dateISO(S.date)+'T12:00:00Z');date.setUTCDate(date.getUTCDate()+offset);S.date=date.toISOString().slice(0,10).replaceAll('-','');dateChanged(landing);}
async function updateOverviewGames(quiet=false,landing=null){
  const scores=$('#overviewScores');
  if(!scores)return;
  clearTimeout(refreshTimer);
  overviewDateController?.abort();
  const controller=overviewDateController=new AbortController();
  const signal=AbortSignal.any([controller.signal,viewController.signal]);
  const date=S.date;
  scores.querySelector('.score-loading')?.remove();
  scores.setAttribute('aria-busy','true');
  syncOverviewScoreControls();
  scores.classList.toggle('is-updating',!quiet);
  if(!quiet)scores.insertAdjacentHTML('beforeend','<div class="score-loading" role="status"><span class="loader"></span>正在加载这个比赛日…</div>');
  try{
    const res=await api(`/api/games/${date}`,signal);
    if(signal.aborted||S.date!==date||!scores.isConnected)return;
    S.games=res.data.games;
    if(landing==='last')S.scorePage=Math.max(0,Math.ceil(S.games.length/scorePageSize)-1);
    else if(landing==='first'||S.scoreDate!==date)S.scorePage=0;
    S.scoreDate=date;
    metadata([res]);
    scores.innerHTML=overviewScores(S.games);
    $('#overviewBrief').innerHTML=overviewBrief(S.games);
    $('#overviewFeature').innerHTML=overviewFeature(S.games);
    $('#overviewInsight').innerHTML=overviewInsight(S.games);
    scheduleLive();
  }catch(error){
    if(signal.aborted||!scores.isConnected)return;
    scores.innerHTML=empty('这个比赛日暂时无法加载',error.message,'<button class="btn primary" data-action="overview-retry">重新加载比赛</button>');
  }finally{
    if(overviewDateController===controller){
      scores.setAttribute('aria-busy','false');
      scores.classList.remove('is-updating');
      scores.querySelector('.score-loading')?.remove();
      syncOverviewScoreControls();
    }
  }
}
async function renderPage(quiet=false){
  overviewDateController?.abort();
  viewController?.abort();viewController=new AbortController();const signal=viewController.signal;clearTimeout(refreshTimer);
  for(const entry of searches.values()){clearTimeout(entry.timer);entry.controller?.abort();}searches.clear();
  const [route='overview',id,...rest]=location.hash.slice(1).split('/');S.route=labels[route]?route:'overview';S.id=id || '';
  if(S.route==='compare'&&/^\d+$/.test(id || '')&&/^\d+$/.test(rest[0] || ''))S.compareIds=[id,rest[0]];
  document.querySelectorAll('[data-nav]').forEach(a=>{const active=a.dataset.nav===(S.route==='player'?'players':S.route==='team'?'teams':S.route);a.classList.toggle('active',active);if(active)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');});
  $('#routeLabel').textContent=labels[S.route];document.title=labels[S.route]+' · NBA Arena';notice('');S.exportRows=[];
  if(!quiet)$('#view').innerHTML='<div class="skeleton-grid" aria-label="正在加载"><div class="skeleton hero-skeleton"></div><div class="skeleton"></div><div class="skeleton"></div><div class="skeleton"></div></div>';
  $('#view').setAttribute('aria-busy','true');
  const views={overview,games:gamesPage,players:playersPage,player:playerPage,teams:standingsPage,team:teamPage,leaders:leadersPage,compare:comparePage,saved:savedPage};
  try{await views[S.route](signal);if(signal.aborted)return;$('#view').classList.remove('view-enter');requestAnimationFrame(()=>$('#view').classList.add('view-enter'));}
  catch(error){if(signal.aborted)return;$('#view').innerHTML=retry(error);$('#connectionText').textContent='连接暂不可用';}
  finally{if(!signal.aborted)$('#view').setAttribute('aria-busy','false');}
}
async function searchInput(input){
  const key=input.dataset.search,previous=searches.get(key);clearTimeout(previous?.timer);previous?.controller?.abort();const entry={controller:new AbortController(),timer:null};searches.set(key,entry);
  const results=$('.search-results',input.parentElement),query=input.value.trim();if(!query){results.hidden=true;return;}
  entry.timer=setTimeout(async()=>{
    results.hidden=false;results.innerHTML='<div class="search-result"><span class="subtitle">正在寻找球员…</span></div>';
    try{const res=await api('/api/player/search?q='+encodeURIComponent(query),entry.controller.signal);if(entry.controller.signal.aborted||!input.isConnected)return;
      results.innerHTML=res.data.length?res.data.map(p=>`<button class="search-result" data-action="search-select" data-slot="${h(key)}" data-id="${h(p.id)}">${image(p.image)}<span class="player-name">${h(p.name)}<span class="player-en" style="display:block">${h(p.name_en)}</span></span><small>${h(p.position)}</small></button>`).join(''):'<div class="search-result"><span class="subtitle">没有找到球员，试试完整英文名。</span></div>';
    }catch(error){if(!entry.controller.signal.aborted)results.innerHTML=`<div class="search-result"><span class="subtitle">${h(error.message)}</span></div>`;}
  },300);
}
document.addEventListener('input',event=>{if(event.target.matches('[data-search]'))searchInput(event.target);});
document.addEventListener('change',event=>{
  if(event.target.matches('[data-input="date"]')&&event.target.value){S.date=event.target.value.replaceAll('-','');dateChanged();}
  if(event.target.id==='seasonSelect'){S.season=Number(event.target.value);$('#sidebarSeason').innerHTML=seasonName(S.season)+' SEASON <span>↗</span>';writeURL();renderPage();}
});
document.addEventListener('click',event=>{
  const el=event.target.closest('[data-action]');if(!el){if(!event.target.closest('.search-field'))document.querySelectorAll('.search-results').forEach(x=>x.hidden=true);if(event.target.closest('a[href^="#"]'))$('#gameDialog').close();return;}
  const {action,value,id,kind,slot}=el.dataset;
  if(action==='refresh'){if(S.config)renderPage();else boot();}else if(action==='date-prev')stepOverviewScores(-1);else if(action==='date-next')stepOverviewScores(1);
  else if(action==='overview-retry')updateOverviewGames();
  else if(action==='today'){S.date=S.config.date;writeURL();renderPage();}
  else if(action==='game')openGame(id);else if(action==='game-refresh')refreshGameDialog();else if(action==='close-dialog')$('#gameDialog').close();
  else if(action==='save')save(kind,id);
  else if(action==='metric'){S.metric=value;renderPage();}
  else if(action==='conference'){S.conference=Number(value);renderPage();}
  else if(action==='game-filter'){S.gameFilter=value;document.querySelectorAll('[data-action="game-filter"]').forEach(b=>b.classList.toggle('active',b===el));renderGames();}
  else if(action==='standing-sort')renderStandings(value);
  else if(action==='player-type'){S.playerType=value;renderPage();}
  else if(action==='chart'){S.chart=value;$('#careerChart').innerHTML=lineChart(S.data);document.querySelectorAll('[data-action="chart"]').forEach(b=>b.classList.toggle('active',b===el));}
  else if(action==='compare-player'){S.compareIds=[id,S.compareIds.find(x=>x!==id)||'3975'];location.hash='compare/'+S.compareIds.join('/');}
  else if(action==='compare-mode'){S.compareMode=value;renderCompare();}
  else if(action==='search-select'){if(slot==='player'){S.playerType='regular';location.hash='player/'+id;}else{S.compareIds[Number(slot)]=id;const target='#compare/'+S.compareIds.join('/');if(location.hash===target)renderPage();else location.hash=target;}}
  else if(action==='export')exportCSV(S.exportRows,S.exportName);
  else if(action==='export-box'){const group=S.dialogGame?.boxscore.find(x=>x.team.id===id);if(group)exportCSV(group.players.map(p=>({球员:p.name,首发:p.starter,未出场:p.dnp,...p.stats})),'boxscore-'+S.dialogGame.id+'-'+id);}
});
$('#gameDialog').addEventListener('close',()=>{if(!$('#gameDialog').open)stopGameDialogRefresh();});
$('#gameDialog').addEventListener('click',event=>{if(event.target===$('#gameDialog')){const r=event.target.getBoundingClientRect();if(event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom)event.target.close();}});
document.addEventListener('keydown',event=>{
  if(event.key==='/'&&!event.target.matches('input,textarea,select')){const input=$('[data-search]');if(input){event.preventDefault();input.focus();}}
  if(event.key==='Escape')document.querySelectorAll('.search-results').forEach(x=>x.hidden=true);
  if(event.key==='Enter'&&event.target.matches('[data-search]')){const first=$('.search-result[data-id]',event.target.parentElement);if(first)first.click();}
});
window.addEventListener('hashchange',()=>{if($('#gameDialog').open)$('#gameDialog').close();window.scrollTo(0,0);renderPage();});
document.addEventListener('visibilitychange',()=>{if(document.hidden)stopGameDialogRefresh();else if($('#gameDialog').open&&S.dialogGame?.state!=='post')refreshGameDialog();clearTimeout(refreshTimer);if(!document.hidden&&S.route==='overview'&&$('#overviewScores'))updateOverviewGames(true);else if(!document.hidden&&S.route==='games')renderPage(true);});
async function boot(){
  document.querySelectorAll('[data-icon]').forEach(el=>el.innerHTML=icon(el.dataset.icon));updateSavedCount();
  try{
    const config=await api('/api/config');S.config=config.data;const query=new URLSearchParams(location.search);
    S.season=/^\d{4}$/.test(query.get('season') || '')&&Number(query.get('season'))<=S.config.season&&Number(query.get('season'))>=1947?Number(query.get('season')):S.config.season;
    const date=query.get('date');S.date=/^\d{8}$/.test(date || '')&&!isNaN(Date.parse(dateISO(date)))?date:S.config.date;
    $('#seasonSelect').innerHTML=Array.from({length:S.config.season-2009},(_,i)=>S.config.season-i).map(y=>`<option value="${y}" ${y===S.season?'selected':''}>${seasonName(y)}</option>`).join('');
    $('#sidebarSeason').innerHTML=seasonName(S.season)+' SEASON <span>↗</span>';
    try{S.teams=(await api('/api/teams')).data;}catch{notice('球队列表暂不可用，其他功能仍可使用。');}
    await renderPage();
  }catch(error){$('#view').innerHTML=retry(error);}
}
boot();
