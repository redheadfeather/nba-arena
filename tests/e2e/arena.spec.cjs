const {test,expect}=require('@playwright/test');
const fs=require('fs/promises');
const url='/?date=20260317&season=2026';
async function ready(page){await expect(page.locator('#view')).toHaveAttribute('aria-busy','false');}
let errors=[];
test.beforeEach(async({page})=>{errors=[];page.on('pageerror',error=>errors.push(error.message));});
test.afterEach(async()=>{expect(errors).toEqual([]);});

test('overview, full boxscore, quarter totals and player navigation',async({page})=>{
 await page.goto(url);await ready(page);await expect(page.locator('.score-card')).toHaveCount(3);
 await page.locator('.score-card').first().click();await expect(page.getByRole('dialog')).toBeVisible();
 await expect(page.locator('.quarter-table tbody tr')).toHaveCount(2);
 await expect(page.locator('.quarter-table tbody tr').first()).toContainText('106');
 await expect(page.locator('.quarter-table tbody tr').last()).toContainText('136');
 await expect(page.locator('.dialog-body .data-table tbody tr')).not.toHaveCount(0);
 await page.getByRole('button',{name:'关闭比赛详情'}).click();await expect(page.getByRole('dialog')).not.toBeVisible();
});

test('player search, career, chart and postseason',async({page})=>{
 await page.goto(url+'#players');await ready(page);
 await page.getByRole('searchbox',{name:'搜索球员',exact:true}).fill('库里');
 await page.locator('[data-action="search-select"][data-id="3975"]').click();await ready(page);
 await expect(page.locator('.english-name')).toHaveText('Stephen Curry');
 await expect(page.locator('.career-chart')).toHaveCount(1);await page.locator('[data-action="chart"][data-value="reb"]').click();
 await expect(page.locator('.career-chart')).toHaveAttribute('aria-label','篮板逐赛季变化');
 await page.goto(url+'#player/1966');await ready(page);await page.getByRole('button',{name:'季后赛',exact:true}).click();await ready(page);
 await expect(page.locator('.data-table tbody tr')).not.toHaveCount(0);
});

test('comparison supports season scope and a real CSV download',async({page})=>{
 await page.goto(url+'#compare');await ready(page);
 await expect(page.locator('.comparison-row')).toHaveCount(8);await expect(page.locator('.radar')).toHaveCount(1);
 await expect(page.locator('.compare-identity').first()).toContainText('Stephen Curry');
 await expect(page.locator('.compare-identity').last()).toContainText('LeBron James');
 await page.getByRole('button',{name:'2025–26 赛季',exact:true}).click();await expect(page.locator('.comparison-row')).toHaveCount(8);
 const downloadPromise=page.waitForEvent('download');await page.getByRole('button',{name:'导出数据'}).click();const download=await downloadPromise;
 expect(download.suggestedFilename()).toContain('compare-');const body=await fs.readFile(await download.path(),'utf8');expect(body).toContain('场均得分');expect(body).toContain('斯蒂芬');
});

test('standings, historical roster and persistent favorites',async({page})=>{
 await page.goto(url+'#teams');await ready(page);await expect(page.locator('.data-table tbody tr')).toHaveCount(15);
 await page.getByRole('button',{name:'净胜分',exact:false}).click();
 await page.locator('.team-chip[href="#team/13"]').click();await ready(page);await expect(page.locator('.team-banner')).toContainText('湖人');
 await expect(page.locator('.metric-card').first()).toContainText('116.3');await expect(page.locator('.data-table tbody tr')).toHaveCount(20);
 await page.getByRole('button',{name:'关注湖人',exact:true}).click();await expect(page.locator('#savedCount')).toHaveText('1');
 await page.reload();await ready(page);await expect(page.locator('[data-action="save"]')).toHaveAttribute('aria-pressed','true');
 await page.locator('[data-nav="saved"]').click();await ready(page);await expect(page.locator('.follow-card')).toHaveCount(1);
 await page.locator('.follow-card [data-action="save"]').click();await ready(page);await expect(page.locator('.follow-card')).toHaveCount(0);
});

test('leaderboard filters and game filters return honest empty states',async({page})=>{
 await page.goto(url+'#leaders');await ready(page);await page.getByRole('button',{name:'篮板榜'}).click();await ready(page);
 await expect(page.locator('.leader-value small').first()).toHaveText('RPG');
 await page.locator('[data-nav="games"]').click();await ready(page);await page.getByRole('button',{name:'进行中',exact:true}).click();
 await expect(page.locator('#gamesGrid')).toContainText('暂无符合条件的比赛');
 await page.getByRole('button',{name:'全部比赛',exact:true}).click();await expect(page.locator('.score-card')).toHaveCount(8);
});

test('2010 Lakers show Kobe and Pau rather than a current roster',async({page})=>{
 await page.goto(url+'#team/13');await ready(page);
 await page.getByRole('combobox',{name:'选择赛季'}).selectOption('2010');await ready(page);
 await expect(page.locator('.data-table')).toContainText('科比');
 await expect(page.locator('.data-table')).toContainText('加索尔');
 await expect(page.locator('.data-table')).not.toContainText('詹姆斯');
 await expect(page.locator('.data-table')).not.toContainText('东契奇');
 await expect(page.locator('.metric-card').first()).toContainText('101.7');
});

test('upstream error is recoverable and is never replaced with demo scores',async({page})=>{
 await page.route('**/api/games/*',route=>route.fulfill({status:502,contentType:'application/json',body:JSON.stringify({error:'数据源暂时无法连接，请稍后重试。'})}));
 await page.goto(url+'#games');await ready(page);await expect(page.locator('#view')).toContainText('数据源暂时无法连接');await expect(page.locator('.score-card')).toHaveCount(0);
 await page.unroute('**/api/games/*');await page.getByRole('button',{name:'重新加载'}).click();await ready(page);await expect(page.locator('.score-card')).toHaveCount(8);
});

test('initial connection failure can restart initialization',async({page})=>{
 await page.route('**/api/config',route=>route.fulfill({status:503,json:{error:'服务暂时不可用'}}));
 await page.goto(url);await expect(page.locator('#view')).toContainText('服务暂时不可用');
 await page.unroute('**/api/config');await page.getByRole('button',{name:'重新加载'}).click();await ready(page);
 await expect(page.locator('.score-card')).toHaveCount(3);
});

test('slow search results cannot overwrite the latest query',async({page})=>{
 await page.goto(url+'#players');await ready(page);
 await page.route('**/api/player/search*',async route=>{const query=new URL(route.request().url()).searchParams.get('q');if(query==='old')await new Promise(resolve=>setTimeout(resolve,650));await route.fulfill({json:{data:[{id:query==='old'?'1':'2',name:query,name_en:query,position:'G'}],meta:{}}}).catch(()=>{});});
 const input=page.getByRole('searchbox',{name:'搜索球员',exact:true});await input.fill('old');await page.waitForTimeout(350);await input.fill('latest');
 await expect(page.locator('.search-result')).toContainText('latest');await page.waitForTimeout(700);await expect(page.locator('.search-result')).toContainText('latest');
});

test('live polling refreshes once and stops after navigation',async({page,request})=>{
 const config=(await (await request.get('/api/config')).json()).data;
 const sample=await (await request.get('/api/games/20260317')).json();sample.data.games=sample.data.games.slice(0,1);sample.data.games[0].state='in';let calls=0;
 await page.clock.install();await page.route('**/api/games/*',route=>{calls++;return route.fulfill({json:sample});});
 await page.goto('/?date='+config.date+'&season=2026#games');await ready(page);expect(calls).toBe(1);
 await page.clock.fastForward(31000);await expect.poll(()=>calls).toBe(2);await ready(page);
 await page.locator('[data-nav="players"]').click();await ready(page);await page.clock.fastForward(61000);expect(calls).toBe(2);
});

test('mobile views remain inside the viewport with usable navigation',async({page})=>{
 await page.setViewportSize({width:390,height:844});
 for(const route of ['overview','games','players','player/1966','teams','team/13','leaders','compare','saved']){
  await page.goto(url+'#'+route);await ready(page);
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
 }
 await page.goto(url);await ready(page);await page.screenshot({path:'.work/verified-mobile.png',fullPage:true});
});

test('home date picker refreshes only game regions and preserves focus',async({page,request})=>{
 const sample=await (await request.get('/api/games/20260317')).json();sample.data.games=sample.data.games.slice(0,1);
 await page.route('**/api/games/20260318',async route=>{await new Promise(resolve=>setTimeout(resolve,200));await route.fulfill({json:sample});});
 await page.goto(url);await ready(page);
 await page.evaluate(()=>{window.homePanels=document.querySelector('.dashboard-lower');window.homeDate=document.querySelector('[data-input="date"]');window.homeHero=document.querySelector('.hero');});
 const calls=[];let navigations=0;page.on('request',r=>{if(r.url().includes('/api/'))calls.push(new URL(r.url()).pathname);if(r.isNavigationRequest()&&r.resourceType()==='document')navigations++;});
 await page.locator('[data-input="date"]').fill('2026-03-18');
 await expect(page.locator('#overviewScores')).toHaveAttribute('aria-busy','true');
 await expect(page.locator('.dashboard-lower')).toBeVisible();await expect(page.locator('.skeleton-grid')).toHaveCount(0);
 await expect(page.locator('#overviewScores')).toHaveAttribute('aria-busy','false');await expect(page.locator('.score-card')).toHaveCount(1);
 expect(calls).toEqual(['/api/games/20260318']);expect(navigations).toBe(0);
 expect(await page.evaluate(()=>window.homePanels===document.querySelector('.dashboard-lower')&&window.homeDate===document.querySelector('[data-input="date"]')&&window.homeHero===document.querySelector('.hero'))).toBe(true);
 await expect(page.locator('[data-input="date"]')).toBeFocused();await expect(page.locator('#overviewBrief')).toContainText('3月18日');
 await page.getByRole('button',{name:'后一天',exact:true}).click();await expect(page.locator('[data-input="date"]')).toHaveValue('2026-03-19');await expect(page.locator('#overviewScores')).toHaveAttribute('aria-busy','false');
 expect(calls).toEqual(['/api/games/20260318','/api/games/20260319']);
});

test('rapid home date changes keep the latest result',async({page,request})=>{
 const sample=await (await request.get('/api/games/20260317')).json();
 await page.goto(url);await ready(page);
 await page.route('**/api/games/2026031*',async route=>{const old=route.request().url().endsWith('18');await new Promise(resolve=>setTimeout(resolve,old?500:30));const body=structuredClone(sample);body.data.games=body.data.games.slice(0,old?1:2);await route.fulfill({json:body}).catch(()=>{});});
 await page.locator('[data-input="date"]').fill('2026-03-18');await page.waitForTimeout(70);await page.locator('[data-input="date"]').fill('2026-03-19');
 await expect(page.locator('#overviewScores')).toHaveAttribute('aria-busy','false');await page.waitForTimeout(600);
 await expect(page.locator('.score-card')).toHaveCount(2);await expect(page.locator('#overviewBrief')).toContainText('3月19日');
});

test('home date failure can retry inside the score region',async({page,request})=>{
 const sample=await (await request.get('/api/games/20260317')).json();let offline=true;
 await page.route('**/api/games/20260318',route=>route.fulfill(offline?{status:502,json:{error:'比赛接口暂不可用'}}:{json:sample}));
 await page.goto(url);await ready(page);await page.locator('[data-input="date"]').fill('2026-03-18');
 await expect(page.locator('#overviewScores')).toContainText('比赛接口暂不可用');await expect(page.locator('.dashboard-lower')).toBeVisible();
 offline=false;await page.getByRole('button',{name:'重新加载比赛',exact:true}).click();await expect(page.locator('#overviewScores')).toHaveAttribute('aria-busy','false');
 await expect(page.locator('.score-card')).toHaveCount(3);await expect(page.locator('.dashboard-lower')).toBeVisible();
});

test('retired Kobe can be searched and selected for comparison',async({page})=>{
 await page.goto(url+'#compare');await ready(page);
 const search=page.getByRole('searchbox',{name:'搜索对比球员 0',exact:true});
 await search.fill('科比·布莱恩特');await page.locator('[data-action="search-select"][data-id="110"]').click();await ready(page);
 await expect(page.locator('.compare-identity').first()).toContainText('Kobe Bryant');await expect(page.locator('.comparison-row')).toHaveCount(8);
 await page.locator('.compare-identity a').first().click();await ready(page);
 await expect(page.locator('.english-name')).toHaveText('Kobe Bryant');await expect(page.locator('.metric-card').first()).toContainText('33,643');
 await page.locator('[data-nav="players"]').click();await ready(page);await page.getByRole('searchbox',{name:'搜索球员',exact:true}).fill('Michael Jordan');
 await expect(page.locator('[data-action="search-select"][data-id="1035"]')).toBeVisible();
});

test('score arrows page through all games before changing date',async({page,request})=>{
 const all=(await (await request.get('/api/games/20260317')).json()).data.games;
 await page.goto(url);await ready(page);const calls=[];
 page.on('request',r=>{if(r.url().includes('/api/'))calls.push(new URL(r.url()).pathname);});
 await page.evaluate(()=>window.pagingPanels=document.querySelector('.dashboard-lower'));
 const shown=await page.locator('#overviewScores .score-card').evaluateAll(nodes=>nodes.map(n=>n.dataset.id));
 await expect(page.locator('.score-page-meta')).toContainText('1–3 / 8');
 await page.getByRole('button',{name:'下一组比赛',exact:true}).click();
 await expect(page.locator('[data-input="date"]')).toHaveValue('2026-03-17');await expect(page.locator('.score-page-meta')).toContainText('4–6 / 8');
 shown.push(...await page.locator('#overviewScores .score-card').evaluateAll(nodes=>nodes.map(n=>n.dataset.id)));
 await page.getByRole('button',{name:'下一组比赛',exact:true}).click();
 await expect(page.locator('#overviewScores .score-card')).toHaveCount(2);await expect(page.locator('.score-page-meta')).toContainText('7–8 / 8');
 shown.push(...await page.locator('#overviewScores .score-card').evaluateAll(nodes=>nodes.map(n=>n.dataset.id)));
 expect(shown).toEqual(all.map(g=>g.id));expect(calls).toEqual([]);
 await page.getByRole('button',{name:'后一天',exact:true}).click();await expect(page.locator('#overviewScores')).toHaveAttribute('aria-busy','false');
 await expect(page.locator('[data-input="date"]')).toHaveValue('2026-03-18');await expect(page.locator('.score-page-meta')).toContainText('1–3 / 8');
 await page.getByRole('button',{name:'前一天',exact:true}).click();await expect(page.locator('#overviewScores')).toHaveAttribute('aria-busy','false');
 await expect(page.locator('[data-input="date"]')).toHaveValue('2026-03-17');await expect(page.locator('.score-page-meta')).toContainText('7–8 / 8');
 await page.getByRole('button',{name:'上一组比赛',exact:true}).click();await expect(page.locator('.score-page-meta')).toContainText('4–6 / 8');
 expect(calls).toEqual(['/api/games/20260318','/api/games/20260317']);
 expect(await page.evaluate(()=>window.pagingPanels===document.querySelector('.dashboard-lower'))).toBe(true);
});

test('empty days can be crossed and calendar selection resets paging',async({page})=>{
 await page.route('**/api/games/20260318',route=>route.fulfill({json:{data:{date:'20260318',games:[]},meta:{}}}));
 await page.goto(url);await ready(page);
 await page.getByRole('button',{name:'下一组比赛',exact:true}).click();
 await page.locator('[data-input="date"]').fill('2026-03-18');await expect(page.locator('#overviewScores')).toHaveAttribute('aria-busy','false');
 await expect(page.locator('#overviewScores')).toContainText('这个比赛日暂无赛程');
 await page.getByRole('button',{name:'后一天',exact:true}).click();await expect(page.locator('#overviewScores')).toHaveAttribute('aria-busy','false');
 await expect(page.locator('[data-input="date"]')).toHaveValue('2026-03-19');await expect(page.locator('.score-page-meta')).toContainText('1–3 / 8');
 await page.getByRole('button',{name:'下一组比赛',exact:true}).click();
 await page.locator('[data-input="date"]').fill('2026-03-17');await expect(page.locator('#overviewScores')).toHaveAttribute('aria-busy','false');
 await expect(page.locator('.score-page-meta')).toContainText('1–3 / 8');
});

test('mobile score arrows show every game before advancing the date',async({page,request})=>{
 const all=(await (await request.get('/api/games/20260317')).json()).data.games;
 await page.setViewportSize({width:390,height:844});await page.goto(url);await ready(page);
 const ids=[];
 for(let i=0;i<all.length;i++){
  await expect(page.locator('[data-input="date"]')).toHaveValue('2026-03-17');
  await expect(page.locator('#overviewScores .score-card')).toHaveCount(1);
  ids.push(await page.locator('#overviewScores .score-card').getAttribute('data-id'));
  if(i<all.length-1)await page.getByRole('button',{name:'下一组比赛',exact:true}).click();
 }
 expect(ids).toEqual(all.map(g=>g.id));
 await page.getByRole('button',{name:'后一天',exact:true}).click();await expect(page.locator('#overviewScores')).toHaveAttribute('aria-busy','false');
 await expect(page.locator('[data-input="date"]')).toHaveValue('2026-03-18');
 expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});

test('live score refresh keeps the selected group and clamps a shorter list',async({page,request})=>{
 const config=(await (await request.get('/api/config')).json()).data;
 const sample=await (await request.get('/api/games/20260317')).json();sample.data.games[0].state='in';let calls=0;
 await page.clock.install();
 await page.route('**/api/games/*',route=>{calls++;const body=structuredClone(sample);if(calls>2)body.data.games=body.data.games.slice(0,4);return route.fulfill({json:body});});
 await page.goto('/?date='+config.date+'&season=2026');await ready(page);
 await page.getByRole('button',{name:'下一组比赛',exact:true}).click();await expect(page.locator('.score-page-meta')).toContainText('4–6 / 8');
 await page.clock.fastForward(31000);await expect.poll(()=>calls).toBe(2);await expect(page.locator('#overviewScores')).toHaveAttribute('aria-busy','false');
 await expect(page.locator('.score-page-meta')).toContainText('4–6 / 8');
 await page.clock.fastForward(31000);await expect.poll(()=>calls).toBe(3);await expect(page.locator('#overviewScores')).toHaveAttribute('aria-busy','false');
 await expect(page.locator('.score-page-meta')).toContainText('4–4 / 4');await expect(page.locator('#overviewScores .score-card')).toHaveCount(1);
});

test('game analysis syncs the real clock and stops after the final result',async({page,request})=>{
 const sample=await (await request.get('/api/game/401810846')).json();let calls=0,finished=false;
 await page.clock.install();await page.route('**/api/game/*',route=>{calls++;const body=structuredClone(sample);Object.assign(body.data,{state:finished?'post':'in',status_name:finished?'STATUS_FINAL':'STATUS_IN_PROGRESS',period:3,clock:calls===1?'4:23':finished?'00:00':'4:08'});return route.fulfill({json:body});});
 await page.goto(url+'#games');await ready(page);await page.locator('.score-card').first().click();
 const phase=page.locator('.dialog-match .feature-score small');await expect(phase).toHaveText('第 3 节 · 4:23');
 await page.evaluate(()=>window.liveStatsTable=document.querySelector('#dialogStats .data-table'));
 await page.clock.fastForward(11000);await expect.poll(()=>calls).toBe(2);await expect(phase).toHaveText('第 3 节 · 4:08');
 expect(await page.evaluate(()=>window.liveStatsTable===document.querySelector('#dialogStats .data-table'))).toBe(true);
 finished=true;await page.clock.fastForward(11000);await expect.poll(()=>calls).toBe(3);await expect(phase).toHaveText('全场比分');
 await expect(page.locator('#dialogLiveStatus')).toHaveText('比赛已结束');await page.clock.fastForward(31000);expect(calls).toBe(3);
});

test('game analysis distinguishes quarter breaks halftime overtime and missing time',async({page,request})=>{
 const sample=await (await request.get('/api/game/401810846')).json();
 const phases=[{period:4,clock:'00:00',status_name:'STATUS_IN_PROGRESS',text:'第 4 节结束 · 等待更新'},
  {period:2,clock:'00:00',status_name:'STATUS_HALFTIME',text:'中场休息'},
  {period:5,clock:'2:33',status_name:'STATUS_IN_PROGRESS',text:'加时 1 · 2:33'},
  {period:4,clock:'',status_name:'STATUS_IN_PROGRESS',text:'第 4 节 · 计时暂不可用'},
  {period:4,clock:'0.8',status_name:'STATUS_IN_PROGRESS',text:'第 4 节 · 0.8'}];let index=0;
 await page.route('**/api/game/*',route=>{const body=structuredClone(sample);Object.assign(body.data,{state:'in',...phases[index]});return route.fulfill({json:body});});
 await page.goto(url+'#games');await ready(page);await page.locator('.score-card').first().click();
 const phase=page.locator('.dialog-match .feature-score small');await expect(phase).toHaveText(phases[0].text);
 for(index=1;index<phases.length;index++){await page.getByRole('button',{name:'刷新比赛分析',exact:true}).click();await expect(phase).toHaveText(phases[index].text);}
});

test('game analysis recovers from refresh failure and stops when closed',async({page,request})=>{
 const sample=await (await request.get('/api/game/401810846')).json();let calls=0;
 await page.clock.install();await page.route('**/api/game/*',route=>{calls++;if(calls===2)return route.fulfill({status:502,json:{error:'offline'}});const body=structuredClone(sample);Object.assign(body.data,{state:'in',status_name:'STATUS_IN_PROGRESS',period:4,clock:calls===1?'1:12':'0:58'});return route.fulfill({json:body});});
 await page.goto(url+'#games');await ready(page);await page.locator('.score-card').first().click();
 const phase=page.locator('.dialog-match .feature-score small');await expect(phase).toHaveText('第 4 节 · 1:12');
 await page.clock.fastForward(11000);await expect(page.locator('#dialogLiveStatus')).toContainText('同步失败');await expect(phase).toHaveText('第 4 节 · 1:12');
 await page.clock.fastForward(11000);await expect(phase).toHaveText('第 4 节 · 0:58');await expect(page.locator('#dialogLiveStatus')).toContainText('每 10 秒同步');
 await page.getByRole('button',{name:'关闭比赛详情',exact:true}).click();await page.clock.fastForward(31000);expect(calls).toBe(3);
});
