document.addEventListener("DOMContentLoaded", async () => {
  const workspace = document.querySelector(".project-workspace");
  if (!workspace || !location.pathname.startsWith("/projects/")) return;
  const style = document.createElement("link");
  style.rel = "stylesheet";
  style.href = "/static/css/project-analysis-timeline.css?v=20260827-3";
  document.head.append(style);
  const section = document.createElement("section");
  section.className = "surface project-analysis";
  section.id = "project-analysis";
  section.innerHTML = `<header class="analysis-heading"><h2>项目进度分析</h2><p>查看当月项目进展，并对比任务计划与实际节奏。</p></header><div class="analysis-selected-project" id="analysis-selected-project" hidden><div class="analysis-selected-project-label"><span>项目名称：</span><strong id="analysis-selected-project-name"></strong></div><button type="button" class="analysis-report-button" id="download-project-report"><span aria-hidden="true">↓</span>导出报告</button></div><div class="analysis-recent"><div class="analysis-section-title"><h3>当月项目进度</h3><p>本月最近更新的 5 个未归档项目，按完成进度从高到低排列。</p></div><div id="recent-project-chart" class="recent-project-chart"></div><div id="recent-project-empty" class="analysis-empty" hidden>本月暂无更新项目</div></div><div class="analysis-comparison"><div class="analysis-toolbar"><div><h3>计划与实际进度</h3><p>搜索项目，查看计划与实际进度。</p></div><div class="analysis-picker"><div class="analysis-project-search" id="analysis-project-search-box" role="combobox" aria-expanded="false" aria-haspopup="listbox"><span aria-hidden="true">⌕</span><input id="analysis-project-search" type="search" placeholder="搜索项目" aria-label="搜索项目" aria-controls="analysis-project-results" autocomplete="off" autocapitalize="off" spellcheck="false"><div id="analysis-project-results" class="analysis-project-results" role="listbox" hidden></div></div></div></div><div id="analysis-placeholder" class="analysis-placeholder"><span>↔</span><h3>选择一个项目开始分析</h3><p>系统会根据工作任务日期生成计划与实际时间轴。</p></div><div id="analysis-detail" hidden><div class="analysis-project-meta"><div class="analysis-project-title"><div id="analysis-duration" class="analysis-duration"></div></div><div id="analysis-summary" class="analysis-summary"></div></div><div id="analysis-missing" class="analysis-missing" hidden></div><div id="analysis-timeline" class="analysis-timeline"></div></div></div>`;
  section.insertAdjacentHTML("beforeend", `<section class="cost-analysis" id="cost-analysis" hidden><div class="cost-heading"><div><h3>成本分析</h3><p>按费率和人天估算计划与实际成本。</p></div><div class="cost-controls"><label>货币单位<select id="cost-unit" class="form-select"><option>元</option><option>美元</option><option>欧元</option><option>英镑</option></select></label><button type="button" class="btn btn-light" id="add-cost-rate">＋ 添加费率</button><button type="button" class="btn btn-primary" id="save-cost-rates">保存费率</button></div></div><div class="cost-empty-state" id="cost-placeholder" hidden><span>￥</span><h3>选择一个项目开始分析</h3><p>选择项目后查看计划与实际成本。</p></div><div class="cost-summary"><div><span>计划成本</span><strong id="cost-planned-amount">0 元</strong></div><div><span>实际成本</span><strong id="cost-actual-amount">0 元</strong></div></div><div id="cost-chart" class="cost-chart"></div><div id="cost-empty" class="analysis-empty" hidden>添加费率后即可查看计划与实际成本。</div><div class="cost-rate-heading"><div><h4>费率表</h4><p>不同级别可使用不同的人天费率。</p></div></div><div class="cost-rate-table-wrap"><table class="cost-rate-table"><thead><tr><th>级别</th><th>费率/人天</th><th>计划人天</th><th>实际人天</th><th>计划成本</th><th>实际成本</th><th>操作</th></tr></thead><tbody id="cost-rate-body"></tbody><tfoot><tr><th>总计</th><td>—</td><td id="cost-planned-days-total">0</td><td id="cost-actual-days-total">0</td><td id="cost-planned-total">0 元</td><td id="cost-actual-total">0 元</td><td>—</td></tr></tfoot></table></div></section>`);
  workspace.after(section);
  section.querySelector(".analysis-recent")?.remove();
  section.querySelector(".analysis-heading h2").textContent = "计划与实际";
  section.querySelector(".analysis-heading p").textContent = "搜索项目，查看进度与成本差异。";
  section.querySelector(".analysis-toolbar h3").textContent = "01 · 进度分析";
  section.querySelector(".analysis-toolbar p").textContent = "对比任务计划与实际执行节奏。";
  section.querySelector(".analysis-heading").append(section.querySelector(".analysis-picker"));
  const costHeading = section.querySelector(".cost-heading");
  costHeading.querySelector("h3").textContent = "02 · 成本分析";
  costHeading.querySelector("p").textContent = "按人员级别、人天与费率对比计划和实际成本。";
  const oldCostControls = section.querySelector(".cost-controls");
  oldCostControls.innerHTML = `<button type="button" class="cost-settings-button" id="open-cost-config" aria-label="打开成本配置" title="成本配置">⚙</button>`;
  const costSummary = section.querySelector(".cost-summary");
  costSummary.insertAdjacentHTML("beforeend", `<div><span>成本差异</span><strong id="cost-difference-amount">0 元</strong></div><div><span>差异比例</span><strong id="cost-difference-ratio">0%</strong></div>`);
  const costDialog = document.createElement("dialog");
  costDialog.id = "cost-config-dialog";
  costDialog.className = "cost-config-dialog";
  costDialog.innerHTML = `<form method="dialog" class="cost-dialog-shell"><header><div><h3>成本配置</h3><p>设置项目币种、级别费率及计划与实际人天。</p></div><button type="button" class="cost-dialog-close" id="close-cost-config" aria-label="关闭">×</button></header><div class="cost-dialog-toolbar"><label>币种<select id="cost-unit"><option value="CNY">人民币</option><option value="USD">美元</option></select></label><button type="button" class="btn btn-light" id="add-cost-rate">＋ 添加费率</button></div><div class="cost-dialog-table"></div><footer><button type="button" class="btn btn-light" id="cancel-cost-config">取消</button><button type="button" class="btn btn-primary" id="save-cost-rates">保存</button></footer></form>`;
  document.body.append(costDialog);
  costDialog.querySelector(".cost-dialog-table").append(section.querySelector(".cost-rate-table-wrap"));
  const costDeleteDialog = document.createElement("dialog");
  costDeleteDialog.className = "cost-delete-dialog";
  costDeleteDialog.innerHTML = `<div class="cost-delete-shell"><h3>删除这个费率级别？</h3><p>该级别已填写成本数据，删除后保存才会生效。</p><div><button type="button" class="btn btn-light" data-cost-delete-cancel>取消</button><button type="button" class="btn btn-danger" data-cost-delete-confirm>删除</button></div></div>`;
  document.body.append(costDeleteDialog);
  const esc = value => String(value ?? "").replace(/[&<>"']/g, char => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char]));
  const parse = value => new Date(`${value}T00:00:00`);
  const iso = value => { const d = new Date(value); return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,"0")}-${String(d.getDate()).padStart(2,"0")}`; };
  const days = (a, b) => Math.round((parse(b) - parse(a)) / 86400000);
  const add = (value, count) => { const d = parse(value); d.setDate(d.getDate() + count); return iso(d); };
  const short = value => `${String(parse(value).getMonth()+1).padStart(2,"0")}/${String(parse(value).getDate()).padStart(2,"0")}`;
  let data;
  try { const response = await fetch("/projects/analysis/data/", {headers:{Accept:"application/json"}}); data = await response.json(); }
  catch (error) { section.innerHTML = `<div class="analysis-empty">进度分析暂时无法加载</div>`; return; }
  const searchBox = section.querySelector("#analysis-project-search-box"), searchInput = section.querySelector("#analysis-project-search"), results = section.querySelector("#analysis-project-results");
  const analysisHistoryKey = "studio.projectAnalysisSearchHistory", analysisHistoryLimit = 8;
  const placeholder = section.querySelector("#analysis-placeholder"), detail = section.querySelector("#analysis-detail"), selectedProject = section.querySelector("#analysis-selected-project"), selectedProjectName = section.querySelector("#analysis-selected-project-name"), reportButton = section.querySelector("#download-project-report"), timeline = section.querySelector("#analysis-timeline"), summary = section.querySelector("#analysis-summary"), duration = section.querySelector("#analysis-duration"), missing = section.querySelector("#analysis-missing");
  const costSection = section.querySelector("#cost-analysis"), costPlaceholder = section.querySelector("#cost-placeholder");
  const costUnit = costDialog.querySelector("#cost-unit");
  const costBody = costDialog.querySelector("#cost-rate-body");
  const costChartEl = section.querySelector("#cost-chart");
  const costEmpty = section.querySelector("#cost-empty");
  const costDrafts = new Map();
  let costProject = null;
  let pendingDeleteIndex = -1;
  const numberValue = value => { const number = Number(value); return Number.isFinite(number) ? number : 0; };
  const numberText = value => Number(numberValue(value).toFixed(2)).toLocaleString("zh-CN", {maximumFractionDigits:2});
  const currencyCode = value => ["USD", "美元", "$"].includes(String(value)) ? "USD" : "CNY";
  const money = (value, unit = costUnit.value) => unit === "USD" ? `$${numberText(value)}` : `${numberText(value)} 元`;
  const durationFor = project => {
    const dated = project.tasks.filter(task => task.start_date && task.end_date);
    const planStart = project.start_date || dated.map(task => task.start_date).sort()[0];
    const planEnd = project.end_date || dated.map(task => task.end_date).sort().at(-1);
    if (!planStart || !planEnd) return {plannedDays:0, actualDays:0};
    const plannedDays = Math.max(0, days(planStart, planEnd));
    const adjustment = dated.reduce((total, task) => total + timingState(task).delta, 0);
    return {plannedDays, actualDays:Math.max(0, plannedDays + adjustment)};
  };
  const freshCostRates = project => {
    const saved = (project.cost?.rates || []).map(rate => ({...rate}));
    if (saved.length) return saved;
    const projectDays = durationFor(project);
    return [{level:"A", rate:0, planned_days:projectDays.plannedDays, actual_days:projectDays.actualDays}];
  };
  const costRatesFor = project => {
    const key = String(project.id);
    if (!costDrafts.has(key)) costDrafts.set(key, freshCostRates(project));
    return costDrafts.get(key);
  };
  const costTotals = rates => rates.reduce((totals, rate) => {
    const rateValue = numberValue(rate.rate), planned = numberValue(rate.planned_days), actual = numberValue(rate.actual_days);
    totals.plannedDays += planned;
    totals.actualDays += actual;
    totals.plannedCost += rateValue * planned;
    totals.actualCost += rateValue * actual;
    return totals;
  }, {plannedDays:0, actualDays:0, plannedCost:0, actualCost:0});
  const niceAxisMax = value => {
    if (value <= 0) return 1;
    const power = 10 ** Math.floor(Math.log10(value));
    const scaled = value / power;
    return ([1, 2, 3, 5, 10].find(item => item >= scaled) || 10) * power;
  };
  const axisMoney = (value, unit = costUnit.value) => {
    const amount = numberValue(value);
    if (unit === "USD") {
      if (amount >= 1e9) return `$${numberText(amount / 1e9)}十亿`;
      if (amount >= 1e6) return `$${numberText(amount / 1e6)}百万`;
      if (amount >= 1e3) return `$${numberText(amount / 1e3)}千`;
      return `$${numberText(amount)}`;
    }
    if (amount >= 1e8) return `${numberText(amount / 1e8)}亿元`;
    if (amount >= 1e4) return `${numberText(amount / 1e4)}万元`;
    return `${numberText(amount)}元`;
  };
  const updateCostVisuals = () => {
    if (!costProject) return;
    const rates = costRatesFor(costProject), totals = costTotals(rates), unit = costUnit.value;
    const difference = totals.actualCost - totals.plannedCost;
    const ratio = totals.plannedCost ? difference / totals.plannedCost * 100 : null;
    section.querySelector("#cost-planned-amount").textContent = money(totals.plannedCost, unit);
    section.querySelector("#cost-actual-amount").textContent = money(totals.actualCost, unit);
    const differenceEl = section.querySelector("#cost-difference-amount");
    const ratioEl = section.querySelector("#cost-difference-ratio");
    differenceEl.textContent = `${difference > 0 ? "+" : ""}${money(difference, unit)}`;
    ratioEl.textContent = ratio === null ? "—" : `${ratio > 0 ? "+" : ""}${numberText(ratio)}%`;
    [differenceEl, ratioEl].forEach(element => { element.classList.remove("is-over", "is-under"); if (difference) element.classList.add(difference > 0 ? "is-over" : "is-under"); });
    costDialog.querySelector("#cost-planned-days-total").textContent = numberText(totals.plannedDays);
    costDialog.querySelector("#cost-actual-days-total").textContent = numberText(totals.actualDays);
    costDialog.querySelector("#cost-planned-total").textContent = money(totals.plannedCost, unit);
    costDialog.querySelector("#cost-actual-total").textContent = money(totals.actualCost, unit);
    const hasCost = rates.some(rate => numberValue(rate.rate) || numberValue(rate.planned_days) || numberValue(rate.actual_days));
    costChartEl.hidden = !hasCost;
    costEmpty.hidden = hasCost;
    if (!hasCost || !window.echarts) return;
    const chart = echarts.getInstanceByDom(costChartEl) || echarts.init(costChartEl);
    const breakdown = mode => rates.map(rate => `${esc(rate.level)}：${money(numberValue(rate.rate) * numberValue(rate[mode]), unit)}`).join("<br>");
    const actualColor = totals.actualCost > totals.plannedCost ? "#ef4444" : "#18a67e";
    chart.setOption({animationDuration:280,grid:{left:68,right:110,top:18,bottom:28,containLabel:true},tooltip:{trigger:"item",backgroundColor:"#fff",borderColor:"#dfe5ee",textStyle:{color:"#344054",fontSize:11},formatter:item => `<strong>${item.name}成本 ${money(item.value, unit)}</strong><br>${item.data.breakdown}`},xAxis:{type:"value",min:0,max:niceAxisMax(Math.max(totals.plannedCost, totals.actualCost)),axisLabel:{color:"#98a2b3",fontSize:9,formatter:value => axisMoney(value, unit)},splitLine:{lineStyle:{color:"#eef1f5"}}},yAxis:{type:"category",inverse:true,data:["计划","实际"],axisLabel:{color:"#344054",fontSize:11,fontWeight:600},axisTick:{show:false},axisLine:{show:false}},series:[{type:"bar",barWidth:22,data:[{value:totals.plannedCost,itemStyle:{color:"#b8c0cc"},breakdown:breakdown("planned_days")},{value:totals.actualCost,itemStyle:{color:actualColor},breakdown:breakdown("actual_days")}],label:{show:true,position:"right",color:"#667085",fontSize:10,formatter:item => money(item.value, unit)},itemStyle:{borderRadius:[0,7,7,0]}}]});
  };
  const renderCostDialog = project => {
    const rates = costRatesFor(project);
    costBody.innerHTML = rates.map((rate, index) => `<tr data-cost-index="${index}"><td><input class="cost-input" data-cost-field="level" value="${esc(rate.level)}" aria-label="费率级别"></td><td><input class="cost-input number" data-cost-field="rate" type="number" min="0" step="0.01" value="${numberValue(rate.rate)}" aria-label="费率"></td><td><input class="cost-input number" data-cost-field="planned_days" type="number" min="0" step="0.01" value="${numberValue(rate.planned_days)}" aria-label="计划人天"></td><td><input class="cost-input number" data-cost-field="actual_days" type="number" min="0" step="0.01" value="${numberValue(rate.actual_days)}" aria-label="实际人天"></td><td class="cost-row-total cost-plan-row"></td><td class="cost-row-total cost-actual-row"></td><td><button type="button" class="btn btn-light cost-delete" data-cost-index="${index}">删除</button></td></tr>`).join("");
    const refreshRows = () => {
      costBody.querySelectorAll("tr[data-cost-index]").forEach(row => {
        const rate = rates[Number(row.dataset.costIndex)];
        row.querySelector(".cost-plan-row").textContent = money(numberValue(rate.rate) * numberValue(rate.planned_days));
        row.querySelector(".cost-actual-row").textContent = money(numberValue(rate.rate) * numberValue(rate.actual_days));
      });
      updateCostVisuals();
    };
    costBody.querySelectorAll("[data-cost-field]").forEach(input => input.addEventListener("input", () => { const row = input.closest("tr"), rate = rates[Number(row.dataset.costIndex)]; rate[input.dataset.costField] = input.value; refreshRows(); }));
    costBody.querySelectorAll(".cost-delete").forEach(button => button.addEventListener("click", () => {
      const index = Number(button.dataset.costIndex), rate = rates[index];
      if (numberValue(rate.rate) || numberValue(rate.planned_days) || numberValue(rate.actual_days)) { pendingDeleteIndex = index; costDeleteDialog.showModal(); return; }
      rates.splice(index, 1); renderCostDialog(project);
    }));
    refreshRows();
  };
  const renderCostSection = project => {
    costProject = project;
    costSection.hidden = false;
    costPlaceholder.hidden = !!project;
    costSection.classList.toggle("is-empty", !project);
    section.querySelector(".cost-settings-button").hidden = !project;
    costSummary.hidden = !project;
    if (!project) { costChartEl.hidden = true; costEmpty.hidden = true; return; }
    costUnit.value = currencyCode(project.cost?.unit);
    costRatesFor(project);
    updateCostVisuals();
  };
  const reportStateColor = state => ({completed:"#18a67e", early:"#40a7e8", late:"#ef4444", in_progress:"#f5c400", not_started:"#b8c0cc"}[state.group] || "#b8c0cc");
  const reportSvgText = (x, y, value, attrs = "") => `<text x="${x}" y="${y}" style="${attrs.replace(/"/g, "&quot;")}">${esc(value)}</text>`;
  const downloadProjectReport = async () => {
    if (!costProject || !reportButton) return;
    const originalText = reportButton.innerHTML;
    reportButton.disabled = true;
    reportButton.textContent = "生成中…";
    try {
      const width = Math.max(1100, Math.min(1800, Math.round(section.getBoundingClientRect().width))), left = 118, right = 54, plotWidth = width - left - right;
      const dated = costProject.tasks.filter(task => task.start_date && task.end_date), today = iso(new Date());
      const plannedEnd = task => task.end_date, actualEnd = task => task.completed_at || task.forecast_end_date || task.end_date;
       const text = "font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Microsoft YaHei,sans-serif";
      const parts = [`<svg xmlns="http://www.w3.org/2000/svg" width="${width}" viewBox="0 0 ${width} 1000" fill="none"><rect width="${width}" height="1000" fill="#fff"/>`];
      parts.push(reportSvgText(width / 2, 32, `项目名称：${costProject.name}`, `${text};font-size:18px;font-weight:600;fill:#17233d;text-anchor:middle`));
      parts.push(`<line x1="32" y1="54" x2="${width - 32}" y2="54" stroke="#edf0f4"/>`);
      parts.push(reportSvgText(32, 88, "01 · 进度分析", `${text};font-size:16px;font-weight:600;fill:#17233d`), reportSvgText(32, 109, "对比任务计划与实际执行节奏。", `${text};font-size:11px;fill:#98a2b3`));
      const counts = {completed:0, early:0, late:0, in_progress:0, not_started:0};
      costProject.tasks.forEach(task => { counts[timingState(task).group] += 1; });
      const planStart = costProject.start_date || dated.map(task => task.start_date).sort()[0], planEnd = costProject.end_date || dated.map(task => task.end_date).sort().at(-1);
      const plannedDays = planStart && planEnd ? Math.max(0, days(planStart, planEnd)) : 0;
      const durationInfo = planStart && planEnd ? `计划总天数 ${plannedDays} 天　实际总天数 ${Math.max(0, plannedDays + dated.reduce((sum, task) => sum + timingState(task).delta, 0))} 天` : "尚未填写项目日期";
      parts.push(`<rect x="32" y="126" width="${width - 64}" height="58" rx="10" fill="#f8fafc" stroke="#e7ecf3"/>`, reportSvgText(52, 161, durationInfo, `${text};font-size:11px;fill:#667085`));
      const stats = [["总任务",costProject.tasks.length,"#344054"],["已完成",counts.completed,"#087c60"],["已提前",counts.early,"#2386c8"],["已逾期",counts.late,"#d92d20"],["进行中",counts.in_progress,"#b58100"],["未开始",counts.not_started,"#667085"]];
      let statX = width - 54;
      stats.slice().reverse().forEach(([label, value, color]) => { const labelText = `${label} ${value}`, statWidth = labelText.length * 8 + 22; statX -= statWidth; parts.push(`<rect x="${statX}" y="143" width="${statWidth - 5}" height="24" rx="12" fill="#fff" stroke="#e5eaf1"/>`, reportSvgText(statX + (statWidth - 5) / 2, 159, labelText, `${text};font-size:10px;font-weight:600;fill:${color};text-anchor:middle`)); statX -= 6; });
      let y = 204;
      if (!dated.length) {
        parts.push(`<rect x="32" y="${y}" width="${width - 64}" height="188" rx="11" fill="#fff" stroke="#e3e9f1"/>`, reportSvgText(width / 2, y + 98, "请先在工作任务列表中补充开始和结束日期", `${text};font-size:12px;fill:#98a2b3;text-anchor:middle`));
        y += 212;
      } else {
        const starts = dated.map(task => task.start_date), ends = dated.map(task => actualEnd(task)), min = add([today, ...starts].sort()[0], -2), max = add([today, ...ends].sort().at(-1), 2), total = Math.max(1, days(min, max)), dayWidth = plotWidth / total, blockHeight = 52, slotHeight = 68;
        const place = (tasks, getEnd) => { const slots = []; return tasks.map(task => { const x = left + days(min, task.start_date) * dayWidth, endX = left + days(min, getEnd(task)) * dayWidth + dayWidth; let slot = slots.findIndex(end => x > end + 8); if (slot < 0) { slot = slots.length; slots.push(endX); } else slots[slot] = endX; return {task, x, width:Math.max(dayWidth, endX - x), slot}; }); };
        const planBlocks = place(dated, plannedEnd), actualBlocks = place(dated, actualEnd), planHeight = Math.max(1, ...planBlocks.map(item => item.slot + 1)) * slotHeight, axisY = y + planHeight + 30, actualY = axisY + 46, actualHeight = Math.max(1, ...actualBlocks.map(item => item.slot + 1)) * slotHeight, chartBottom = actualY + actualHeight + 10;
        parts.push(`<rect x="32" y="${y - 12}" width="${width - 64}" height="${chartBottom - y + 24}" rx="11" fill="#fff" stroke="#e3e9f1"/>`);
        planBlocks.forEach(item => { const top = y + item.slot * slotHeight, state = timingState(item.task); parts.push(`<line x1="${item.x + item.width / 2}" y1="${top + blockHeight}" x2="${item.x + item.width / 2}" y2="${axisY}" stroke="#dce3ed"/>`); });
        actualBlocks.forEach(item => { const top = actualY + item.slot * slotHeight; parts.push(`<line x1="${item.x + item.width / 2}" y1="${axisY}" x2="${item.x + item.width / 2}" y2="${top}" stroke="#dce3ed"/>`); });
        parts.push(reportSvgText(52, y + 20, "计划", `${text};font-size:12px;font-weight:600;fill:#667085`), reportSvgText(52, actualY + 20, "实际", `${text};font-size:12px;font-weight:600;fill:#667085`));
        parts.push(`<line x1="${left}" y1="${axisY}" x2="${left + plotWidth}" y2="${axisY}" stroke="#dce3ed"/>`);
        const step = total > 120 ? 14 : total > 60 ? 7 : total > 30 ? 5 : 2;
        for (let i = 0; i <= total; i += step) { const tickX = left + i * dayWidth; parts.push(`<line x1="${tickX}" y1="${axisY - 6}" x2="${tickX}" y2="${axisY + 6}" stroke="#dce3ed"/>`, reportSvgText(tickX, axisY - 12, short(add(min, i)), `${text};font-size:9px;fill:#98a2b3;text-anchor:middle`)); }
        parts.push(reportSvgText(left - 22, axisY + 24, String(parse(min).getFullYear()), `${text};font-size:11px;font-weight:600;fill:#667085;text-anchor:end`));
        const todayX = left + days(min, today) * dayWidth; parts.push(`<line x1="${todayX}" y1="${y - 4}" x2="${todayX}" y2="${chartBottom}" stroke="#f97066" stroke-dasharray="4 4"/>`, reportSvgText(todayX, axisY - 20, `今天 ${short(today)}`, `${text};font-size:9px;fill:#d92d20;text-anchor:middle`));
        const block = (item, isActual) => { const task = item.task, state = timingState(task, isActual ? actualEnd(task) : undefined), top = (isActual ? actualY : y) + item.slot * slotHeight, color = reportStateColor(state), label = `${task.sequence}-${task.name}`, second = isActual ? `实际结束 ${short(actualEnd(task))}` : `计划结束 ${short(task.end_date)}`; return [`<rect x="${item.x}" y="${top}" width="${item.width}" height="${blockHeight}" rx="10" fill="#fff" stroke="#dce3ed"/>`, `<rect x="${item.x}" y="${top}" width="${item.width}" height="4" rx="2" fill="${color}"/>`, reportSvgText(item.x + 12, top + 23, label.length > 26 ? `${label.slice(0, 25)}…` : label, `${text};font-size:12px;font-weight:600;fill:#344054`), reportSvgText(item.x + 12, top + 41, second, `${text};font-size:10px;fill:#98a2b3`), ...(isActual ? [reportSvgText(item.x + 12, top + 54, state.text, `${text};font-size:10px;fill:${color}`)] : [])].join(""); };
        planBlocks.forEach(item => parts.push(block(item, false))); actualBlocks.forEach(item => parts.push(block(item, true)));
        y = chartBottom + 24;
      }
      parts.push(`<line x1="32" y1="${y}" x2="${width - 32}" y2="${y}" stroke="#edf0f4"/>`, reportSvgText(32, y + 36, "02 · 成本分析", `${text};font-size:16px;font-weight:600;fill:#17233d`), reportSvgText(32, y + 57, "按人员级别、人天与费率对比计划和实际成本。", `${text};font-size:11px;fill:#98a2b3`));
      const rates = costRatesFor(costProject), totals = costTotals(rates), unit = costUnit.value, difference = totals.actualCost - totals.plannedCost, ratio = totals.plannedCost ? difference / totals.plannedCost * 100 : null, cardY = y + 74, cardGap = 14, cardWidth = (width - 64 - cardGap * 3) / 4;
      [["计划成本",money(totals.plannedCost,unit),"#17233d"],["实际成本",money(totals.actualCost,unit),"#17233d"],["成本差异",`${difference > 0 ? "+" : ""}${money(difference,unit)}`,difference > 0 ? "#d92d20" : "#087c60"],["差异比例",ratio === null ? "—" : `${ratio > 0 ? "+" : ""}${numberText(ratio)}%`,difference > 0 ? "#d92d20" : "#087c60"]].forEach(([label,value,color],index) => { const x = 32 + index * (cardWidth + cardGap); parts.push(`<rect x="${x}" y="${cardY}" width="${cardWidth}" height="62" rx="10" fill="#f8fafc" stroke="#e7ecf3"/>`, reportSvgText(x + 16, cardY + 22, label, `${text};font-size:10px;fill:#98a2b3`), reportSvgText(x + 16, cardY + 47, value, `${text};font-size:16px;font-weight:600;fill:${color}`)); });
       const chartY = cardY + 88, chartHeight = 128, maxCost = niceAxisMax(Math.max(totals.plannedCost, totals.actualCost)), barMax = width - left - right - 140, bar = (value, top, color, label) => { const barWidth = maxCost ? value / maxCost * barMax : 0; return `<text x="${left - 12}" y="${top + 17}" style="${text};font-size:11px;fill:#667085;text-anchor:end">${esc(label)}</text><rect x="${left}" y="${top}" width="${Math.max(0,barWidth)}" height="22" rx="5" fill="${color}"/><text x="${left + barWidth + 10}" y="${top + 16}" style="${text};font-size:10px;fill:#667085">${esc(money(value,unit))}</text>`; };
      parts.push(`<line x1="${left}" y1="${chartY + chartHeight}" x2="${left + barMax}" y2="${chartY + chartHeight}" stroke="#eef1f5"/>`, bar(totals.plannedCost, chartY + 16, "#b8c0cc", "计划"), bar(totals.actualCost, chartY + 70, totals.actualCost > totals.plannedCost ? "#ef4444" : "#18a67e", "实际"));
      const height = chartY + chartHeight + 34;
      const svg = parts.join("").replace(`viewBox="0 0 ${width} 1000"`, `viewBox="0 0 ${width} ${height}"`) + "</svg>";
      const svgUrl = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
      const image = await new Promise((resolve, reject) => { const element = new Image(); element.onload = () => resolve(element); element.onerror = reject; element.src = svgUrl; });
      const scale = 2, canvas = document.createElement("canvas");
      canvas.width = width * scale;
      canvas.height = height * scale;
      const context = canvas.getContext("2d");
      context.fillStyle = "#fff";
      context.fillRect(0, 0, canvas.width, canvas.height);
      context.drawImage(image, 0, 0, canvas.width, canvas.height);
      const link = document.createElement("a"), filename = String(costProject.name || "项目").replace(/[\\/:*?"<>|]/g, "_");
      link.href = canvas.toDataURL("image/jpeg", .92);
      link.download = `${filename}-项目分析报告.jpg`;
      link.click();
      window.showToast?.("报告已下载", "success");
    } catch { window.showToast?.("报告生成失败，请稍后重试", "error"); }
    finally { reportButton.disabled = false; reportButton.innerHTML = originalText; }
  };
  const downloadVisibleProjectReport = async () => {
    if (!costProject || !reportButton) return;
    const originalText = reportButton.innerHTML;
    let renderHost = null, svgUrl = "", jpgUrl = "";
    reportButton.disabled = true;
    reportButton.textContent = "生成中…";
    try {
      const width = Math.ceil(section.getBoundingClientRect().width);
      const capture = section.cloneNode(true);
      capture.querySelector(".analysis-heading")?.remove();
      capture.querySelector("#download-project-report")?.remove();
      capture.style.margin = "0";
      capture.style.width = `${width}px`;
      capture.setAttribute("xmlns", "http://www.w3.org/1999/xhtml");
      renderHost = document.createElement("div");
      renderHost.style.cssText = `position:fixed;left:-100000px;top:0;width:${width}px;background:#fff;z-index:-1`;
      renderHost.append(capture);
      document.body.append(renderHost);
      const sourceCanvases = [...section.querySelectorAll("canvas")];
      [...capture.querySelectorAll("canvas")].forEach((canvas, index) => {
        const source = sourceCanvases[index];
        if (!source) return;
        const image = document.createElement("img"), bounds = source.getBoundingClientRect();
        image.src = source.toDataURL("image/png");
        image.style.cssText = source.style.cssText;
        image.style.width = `${bounds.width}px`;
        image.style.height = `${bounds.height}px`;
        canvas.replaceWith(image);
      });
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      const css = [...document.styleSheets].map(sheet => { try { return [...sheet.cssRules].map(rule => rule.cssText).join("\n"); } catch { return ""; } }).join("\n");
      const style = document.createElement("style");
      style.textContent = css;
      capture.prepend(style);
      const height = Math.ceil(capture.getBoundingClientRect().height);
      const html = new XMLSerializer().serializeToString(capture);
      const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}"><foreignObject width="100%" height="100%">${html}</foreignObject></svg>`;
      svgUrl = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
      const image = await new Promise((resolve, reject) => { const item = new Image(); item.onload = () => resolve(item); item.onerror = () => reject(new Error("页面截图生成失败")); item.src = svgUrl; });
      const scale = Math.max(2, Math.min(3, window.devicePixelRatio || 2)), canvas = document.createElement("canvas"), context = canvas.getContext("2d");
      canvas.width = Math.round(width * scale);
      canvas.height = Math.round(height * scale);
      context.scale(scale, scale);
      context.fillStyle = "#fff";
      context.fillRect(0, 0, width, height);
      context.drawImage(image, 0, 0, width, height);
      const jpg = await new Promise(resolve => canvas.toBlob(resolve, "image/jpeg", .94));
      if (!jpg) throw new Error("图片生成失败");
      jpgUrl = URL.createObjectURL(jpg);
      const link = document.createElement("a"), filename = String(costProject.name || "项目").replace(/[\\/:*?"<>|]/g, "_");
      link.href = jpgUrl;
      link.download = `${filename}-项目分析报告.jpg`;
      link.click();
      window.showToast?.("报告已下载", "success");
    } catch (error) { window.showToast?.(error.message || "报告生成失败，请稍后重试", "error"); }
    finally {
      renderHost?.remove();
      if (svgUrl.startsWith("blob:")) URL.revokeObjectURL(svgUrl);
      if (jpgUrl) setTimeout(() => URL.revokeObjectURL(jpgUrl), 1000);
      reportButton.disabled = false;
      reportButton.innerHTML = originalText;
    }
  };
  reportButton.addEventListener("click", downloadVisibleProjectReport);
  const discardCostDraft = () => {
    if (!costProject) return;
    costDrafts.set(String(costProject.id), freshCostRates(costProject));
    costUnit.value = currencyCode(costProject.cost?.unit);
    updateCostVisuals();
    costDialog.close();
  };
  section.querySelector("#open-cost-config").addEventListener("click", () => { if (costProject) { renderCostDialog(costProject); costDialog.showModal(); } });
  costDialog.querySelector("#close-cost-config").addEventListener("click", discardCostDraft);
  costDialog.querySelector("#cancel-cost-config").addEventListener("click", discardCostDraft);
  costDialog.querySelector("#add-cost-rate").addEventListener("click", () => { if (!costProject) return; const rates = costRatesFor(costProject); if (rates.length >= 30) return window.showToast?.("费率行数不能超过 30 行", "error"); rates.push({level:"", rate:0, planned_days:0, actual_days:0}); renderCostDialog(costProject); costBody.querySelector("tr:last-child [data-cost-field=level]")?.focus(); });
  costUnit.addEventListener("change", () => { updateCostVisuals(); renderCostDialog(costProject); });
  costDeleteDialog.querySelector("[data-cost-delete-cancel]").addEventListener("click", () => costDeleteDialog.close());
  costDeleteDialog.querySelector("[data-cost-delete-confirm]").addEventListener("click", () => { if (costProject && pendingDeleteIndex >= 0) { costRatesFor(costProject).splice(pendingDeleteIndex, 1); renderCostDialog(costProject); } pendingDeleteIndex = -1; costDeleteDialog.close(); });
  costDialog.querySelector("#save-cost-rates").addEventListener("click", async () => {
    if (!costProject) return;
    const rates = costRatesFor(costProject).map(rate => ({level:String(rate.level || "").trim(), rate:numberValue(rate.rate), planned_days:numberValue(rate.planned_days), actual_days:numberValue(rate.actual_days)}));
    const levels = rates.map(rate => rate.level.toLocaleLowerCase());
    if (rates.some(rate => !rate.level)) return window.showToast?.("请输入每个费率级别", "error");
    if (new Set(levels).size !== levels.length) return window.showToast?.("费率级别不能重复", "error");
    try {
      const token = document.querySelector("[name=csrfmiddlewaretoken]")?.value || window.getCookie?.("csrftoken") || "";
      const response = await fetch(costProject.cost_update_url, {method:"POST", headers:{"Content-Type":"application/json","X-CSRFToken":token,Accept:"application/json"}, body:JSON.stringify({unit:costUnit.value, rates})});
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.error || "保存失败");
      costProject.cost = payload.cost;
      costDrafts.set(String(costProject.id), payload.cost.rates.map(rate => ({...rate})));
      renderCostSection(costProject);
      costDialog.close();
      window.showToast?.("成本配置已保存", "success");
    } catch (error) { window.showToast?.(error.message || "成本配置保存失败", "error"); }
  });
  const timingState = (task, actual = task.completed_at || task.forecast_end_date || task.end_date) => {
    const delta = actual && task.end_date ? days(task.end_date, actual) : 0;
    if (task.status === "completed" && delta > 0) return {className:"blocked", group:"late", text:`已逾期 · 逾期 ${delta} 天完成`, delta};
    if (task.status === "completed" && delta < 0) return {className:"early", group:"early", text:`已提前 · 提前 ${Math.abs(delta)} 天完成`, delta};
    if (task.status === "completed") return {className:"completed", group:"completed", text:"已完成", delta};
    if (task.status === "blocked") return {className:"blocked", group:"late", text:"已逾期", delta};
    if (task.status === "in_progress") return {className:"in_progress", group:"in_progress", text:"进行中", delta};
    return {className:"not_started", group:"not_started", text:"未开始", delta};
  };
  const updateDuration = (project, overrideId = "", overrideActual = "") => {
    const dated = project.tasks.filter(task => task.start_date && task.end_date);
    const planStart = project.start_date || dated.map(task => task.start_date).sort()[0], planEnd = project.end_date || dated.map(task => task.end_date).sort().at(-1);
    if (!planStart || !planEnd) { duration.innerHTML = ""; return; }
    const planDays = Math.max(0, days(planStart, planEnd));
    const adjustment = dated.reduce((total, task) => total + timingState(task, String(task.id) === String(overrideId) ? overrideActual : undefined).delta, 0);
    duration.innerHTML = `<span>计划总天数 <b>${planDays}</b> 天</span><span>实际总天数 <b>${Math.max(0, planDays + adjustment)}</b> 天</span>`;
  };
  function render(id) {
    const project = data.projects.find(item => String(item.id) === String(id));
    placeholder.hidden = !!project; detail.hidden = !project; selectedProject.hidden = !project; if (!project) { searchInput.value = ""; renderCostSection(null); return; }
    searchInput.value = project.name;
    localStorage.setItem("projectAnalysisSelected", project.id);
    selectedProjectName.textContent = project.name;
    const counts = {completed:0, early:0, late:0, in_progress:0, not_started:0};
    project.tasks.forEach((task, index) => { task.sequence = index + 1; counts[timingState(task).group] += 1; });
    summary.innerHTML = `<span>总任务 <b>${project.tasks.length}</b></span><span class="done">已完成 <b>${counts.completed}</b></span><span class="early">已提前 <b>${counts.early}</b></span><span class="late">已逾期 <b>${counts.late}</b></span><span class="doing">进行中 <b>${counts.in_progress}</b></span><span class="waiting">未开始 <b>${counts.not_started}</b></span>`;
    const dated = project.tasks.filter(task => task.start_date && task.end_date), undated = project.tasks.filter(task => !task.start_date || !task.end_date);
    updateDuration(project);
    missing.hidden = !undated.length; missing.textContent = undated.length ? `${undated.length} 个任务待补充日期：${undated.map(x => x.name).join("、")}` : "";
    renderTimeline(project, dated);
    renderCostSection(project);
  }
  const readAnalysisHistory = () => { try { const ids = JSON.parse(localStorage.getItem(analysisHistoryKey) || "[]"); return Array.isArray(ids) ? ids.map(String).filter(id => data.projects.some(project => String(project.id) === id)).slice(0, analysisHistoryLimit) : []; } catch { return []; } };
  const writeAnalysisHistory = ids => { try { localStorage.setItem(analysisHistoryKey, JSON.stringify(ids.slice(0, analysisHistoryLimit))); } catch {} };
  const rememberAnalysisProject = id => writeAnalysisHistory([String(id), ...readAnalysisHistory().filter(item => item !== String(id))]);
  const closeProjectResults = () => { results.hidden = true; searchBox.setAttribute("aria-expanded", "false"); };
  const showProjectResults = () => {
    const query = searchInput.value.trim().toLocaleLowerCase();
    const historyIds = readAnalysisHistory(), historyMatches = historyIds.map(id => data.projects.find(project => String(project.id) === id)).filter(project => project && (!query || String(project.name || "").toLocaleLowerCase().includes(query))), showHistory = historyMatches.length > 0;
    const matches = (showHistory ? historyMatches : (query ? data.projects.filter(project => String(project.name || "").toLocaleLowerCase().includes(query)) : [])).slice(0, 8);
    const head = showHistory ? `<div class="analysis-search-history-head"><span>最近选择</span><button type="button" data-clear-analysis-history>清除</button></div>` : "";
    if (!matches.length && !query && !showHistory) { results.innerHTML = ""; results.hidden = true; searchBox.setAttribute("aria-expanded", "false"); return; }
    results.innerHTML = matches.length ? `${head}${matches.map(project => `<div class="analysis-project-option-row"><button type="button" class="analysis-project-option" role="option" data-project-id="${project.id}">${esc(project.name)}</button>${showHistory ? `<button type="button" class="analysis-project-history-delete" data-history-id="${project.id}" aria-label="删除搜索记录：${esc(project.name)}">×</button>` : ""}</div>`).join("")}` : `<div class="analysis-project-no-results">未找到匹配项目</div>`;
    results.hidden = false;
    searchBox.setAttribute("aria-expanded", "true");
  };
  const chooseProject = id => { if (data.projects.some(project => String(project.id) === String(id))) { rememberAnalysisProject(id); closeProjectResults(); render(id); } };
  searchInput.addEventListener("focus", showProjectResults);
  searchInput.addEventListener("input", () => { showProjectResults(); if (!searchInput.value.trim()) render(""); });
  searchInput.addEventListener("keydown", event => {
    if (event.key === "Escape") { closeProjectResults(); return; }
    if (event.key === "Enter" && !results.hidden) { const first = results.querySelector("[data-project-id]"); if (first) { event.preventDefault(); chooseProject(first.dataset.projectId); } }
  });
  results.addEventListener("mousedown", event => { const remove = event.target.closest("[data-history-id]"), clear = event.target.closest("[data-clear-analysis-history]"); if (remove) { event.preventDefault(); writeAnalysisHistory(readAnalysisHistory().filter(id => id !== String(remove.dataset.historyId))); showProjectResults(); return; } if (clear) { event.preventDefault(); writeAnalysisHistory([]); results.innerHTML = ""; closeProjectResults(); return; } const option = event.target.closest("[data-project-id]"); if (option) { event.preventDefault(); chooseProject(option.dataset.projectId); } });
  document.addEventListener("click", event => { if (!searchBox.contains(event.target)) closeProjectResults(); });
  function layoutBlocks(tasks, getEnd, left, dayWidth) {
    const slots = [];
    return tasks.map(task => {
      const blockLeft = left(task.start_date), blockRight = left(getEnd(task)) + dayWidth;
      let slot = slots.findIndex(end => blockLeft > end + 8);
      if (slot < 0) { slot = slots.length; slots.push(blockRight); } else slots[slot] = blockRight;
      return {task, left:blockLeft, width:Math.max(dayWidth, blockRight - blockLeft), slot};
    });
  }
  function renderTimeline(project, tasks) {
    if (!tasks.length) { timeline.innerHTML = `<div class="timeline-empty">请先在工作任务列表中补充开始和结束日期</div>`; return; }
    const today = iso(new Date()), starts = tasks.map(x => x.start_date), ends = tasks.map(x => x.completed_at || x.forecast_end_date || x.end_date);
    const min = add([today, ...starts].sort()[0], -2), max = add([today, ...ends].sort().at(-1), 2), total = Math.max(1, days(min, max));
    const dayWidth = Math.max(12, Math.min(25, 1100 / total)), width = Math.max(760, total * dayWidth), left = value => days(min, value) * dayWidth;
    const blockHeight = 59, slotHeight = 72;
    const planBlocks = layoutBlocks(tasks, task => task.end_date, left, dayWidth), actualBlocks = layoutBlocks(tasks, task => task.completed_at || task.forecast_end_date || task.end_date, left, dayWidth);
    const planHeight = Math.max(1, ...planBlocks.map(item => item.slot + 1)) * slotHeight + 12, actualHeight = Math.max(1, ...actualBlocks.map(item => item.slot + 1)) * slotHeight + 12, axisTop = planHeight + 26, actualTop = axisTop + 26, canvasHeight = actualTop + actualHeight + 20;
    const step = total > 120 ? 14 : total > 60 ? 7 : total > 30 ? 5 : 2;
    let ticks = "";
    for (let i = 0; i <= total; i += step) ticks += `<span class="timeline-tick" style="left:${i * dayWidth}px">${short(add(min, i))}</span>`;
    const planConnectors = planBlocks.map(item => { const top = item.slot*slotHeight+8; return `<i class="timeline-connector" style="left:${item.left+item.width/2}px;top:${top+blockHeight}px;height:${Math.max(0,axisTop-(top+blockHeight))}px"></i>`; }).join("");
    const actualConnectors = actualBlocks.map(item => { const top = item.slot*slotHeight+8, axisOffset = axisTop-actualTop; return `<i class="timeline-connector" style="left:${item.left+item.width/2}px;top:${axisOffset}px;height:${Math.max(0,top-axisOffset)}px"></i>`; }).join("");
    const planHtml = planBlocks.map(item => { const task = item.task, state = timingState(task), top = item.slot*slotHeight+8; return `<div class="timeline-block plan ${state.className}" style="left:${item.left}px;top:${top}px;width:${item.width}px"><strong>${task.sequence}-${esc(task.name)}</strong><small>计划结束 ${short(task.end_date)}</small></div>`; }).join("");
    const actualHtml = actualBlocks.map(item => { const task = item.task, actual = task.completed_at || task.forecast_end_date || task.end_date, state = timingState(task, actual), top = item.slot*slotHeight+8; return `<div class="timeline-block actual ${state.className}" data-task-id="${task.id}" data-start="${task.start_date}" data-end="${actual}" style="left:${item.left}px;top:${top}px;width:${item.width}px"><strong>${task.sequence}-${esc(task.name)}</strong><small class="actual-date">实际结束 ${short(actual)}</small><small class="actual-state">${state.text}</small><i class="timeline-resize" role="slider" aria-label="调整 ${esc(task.name)} 的实际结束日期"></i></div>`; }).join("");
    timeline.innerHTML = `<div class="timeline-canvas" style="width:${width+106}px;height:${canvasHeight}px"><div class="timeline-lane-title plan" style="top:${axisTop-71}px">计划</div><div class="timeline-lane-track plan" style="left:72px;top:0;width:${width}px;height:${planHeight}px">${planConnectors}${planHtml}</div><div class="timeline-axis" style="left:72px;top:${axisTop}px;width:${width}px"><span class="timeline-year">${parse(min).getFullYear()}</span>${ticks}</div><div class="today-line" style="left:${72+left(today)}px;top:8px;height:${canvasHeight-16}px;--today-label-top:${axisTop-8}px"><span>今天 ${short(today)}</span></div><div class="timeline-lane-title actual" style="top:${axisTop+36}px">实际</div><div class="timeline-lane-track actual" style="left:72px;top:${actualTop}px;width:${width}px;height:${actualHeight}px">${actualConnectors}${actualHtml}</div></div>`;
    timeline.querySelectorAll(".timeline-resize").forEach(handle => bindResize(handle, project, dayWidth));
  }
  function bindResize(handle, project, dayWidth) {
    handle.addEventListener("pointerdown", event => {
      event.preventDefault(); const block = handle.parentElement, task = project.tasks.find(x => String(x.id) === block.dataset.taskId), startX = event.clientX, original = block.dataset.end, originalWidth = block.offsetWidth;
      handle.setPointerCapture(event.pointerId); const tip = document.createElement("div"); tip.className = "timeline-tooltip"; document.body.append(tip); let current = original;
      const move = e => { const delta = Math.round((e.clientX - startX) / dayWidth), candidate = add(original, delta); current = candidate < task.start_date ? task.start_date : candidate; block.style.width = `${Math.max(dayWidth, originalWidth + days(original, current) * dayWidth)}px`; block.querySelector(".actual-date").textContent = `实际结束 ${short(current)}`; block.querySelector(".actual-state").textContent = timingState(task, current).text; updateDuration(project, task.id, current); tip.textContent = `实际结束 ${short(current)}`; tip.style.left = `${e.clientX + 12}px`; tip.style.top = `${e.clientY - 34}px`; };
      const up = async () => { handle.removeEventListener("pointermove", move); handle.removeEventListener("pointerup", up); tip.remove(); if (current === original) return; try { const response = await fetch(task.update_url, {method:"POST",headers:{"Content-Type":"application/json","X-CSRFToken":document.cookie.match(/csrftoken=([^;]+)/)?.[1] || ""},body:JSON.stringify({end_date:current})}), payload = await response.json(); if (!response.ok) throw new Error(payload.error || "保存失败"); if (payload.completed) task.completed_at = payload.end_date; else task.forecast_end_date = payload.end_date; task.status = payload.status; task.status_label = payload.status_label; render(project.id); window.showToast?.("进度日期已保存", "success"); } catch (error) { window.showToast?.(error.message, "error"); render(project.id); } };
      handle.addEventListener("pointermove", move); handle.addEventListener("pointerup", up);
    });
  }
  renderCostSection(null);
  const remembered = localStorage.getItem("projectAnalysisSelected");
  if (remembered && data.projects.some(x => String(x.id) === remembered)) { rememberAnalysisProject(remembered); render(remembered); }
});
