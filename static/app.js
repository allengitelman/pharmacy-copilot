const state = {
  payer: "",
  plan: "",
  ndc11: "",
  benchmark: "observed",
};

const currency = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 0,
});

const preciseCurrency = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const payerFilter = document.getElementById("payerFilter");
const planFilter = document.getElementById("planFilter");
const ndcFilter = document.getElementById("ndcFilter");
const resetFilters = document.getElementById("resetFilters");
const chatComposer = document.getElementById("chatComposer");
const chatInput = document.getElementById("chatInput");
const benchmarkSelect = document.getElementById("benchmarkSelect");
const useTopPrompt = document.getElementById("useTopPrompt");
const navTabs = document.querySelectorAll(".nav-tab");
const sidePanels = document.querySelectorAll(".side-panel");
const promptChips = document.querySelectorAll(".prompt-chip");

let latestDashboardData = null;
let currentMessages = [];

function setOptions(select, options, defaultLabel, selectedValue) {
  select.innerHTML = "";
  const defaultOption = document.createElement("option");
  defaultOption.value = "";
  defaultOption.textContent = defaultLabel;
  select.appendChild(defaultOption);

  options.forEach((option) => {
    const node = document.createElement("option");
    node.value = option;
    node.textContent = option;
    if (option === selectedValue) node.selected = true;
    select.appendChild(node);
  });
}

function renderLeadStory(leadStory) {
  const panel = document.getElementById("leadStory");
  if (!leadStory) {
    panel.innerHTML = "<h3>No answer yet</h3><p>Ask a question above.</p>";
    return;
  }

  panel.innerHTML = `
    <h3>${leadStory.headline}</h3>
    <p>${leadStory.body}</p>
  `;
}

function renderChat(messages) {
  currentMessages = messages;
  const stream = document.getElementById("chatStream");
  stream.innerHTML = messages
    .map(
      (item) => `
        <div class="message ${item.role}">
          ${item.message}
        </div>
      `
    )
    .join("");
}

function renderOpportunities(recommendations) {
  const list = document.getElementById("opportunityList");
  if (!recommendations.length) {
    list.innerHTML = `<div class="mini-card"><p class="mini-title">No deals here</p><p class="mini-copy">Try a different filter.</p></div>`;
    return;
  }

  list.innerHTML = recommendations.slice(0, 6).map((item) => `
    <div class="mini-card">
      <p class="mini-title">${item.drug_name || item.ndc11}</p>
      <p class="mini-copy">${item.preferred_supplier} is the best source for ${item.payer} / ${item.plan}.</p>
      <div class="mini-value">${currency.format(item.upside_vs_current_supplier)} extra per year</div>
    </div>
  `).join("");
}

function renderPayerMix(topPayers) {
  const wrap = document.getElementById("payerMix");
  if (!topPayers.length) {
    wrap.innerHTML = `<div class="mini-card"><p class="mini-title">No payer data</p><p class="mini-copy">Try a different filter.</p></div>`;
    return;
  }

  const max = Math.max(...topPayers.map((item) => Number(item.annual_margin)));
  wrap.innerHTML = topPayers.map((item) => {
    const width = max > 0 ? (Number(item.annual_margin) / max) * 100 : 0;
    return `
      <div class="mini-card">
        <p class="mini-title">${item.payer_plan}</p>
        <p class="mini-copy">Estimated yearly margin ${currency.format(item.annual_margin)}</p>
        <div class="bar"><div class="bar-fill" style="width:${width}%"></div></div>
      </div>
    `;
  }).join("");
}

function benchmarkLabel() {
  const option = benchmarkSelect.options[benchmarkSelect.selectedIndex];
  return option ? option.textContent : "Observed paid amount";
}

function buildCopilotReply(question) {
  if (!latestDashboardData) {
    return "Data is not ready yet. Refresh and try again.";
  }

  const q = question.toLowerCase();
  const recommendations = latestDashboardData.recommendations || [];
  const summary = latestDashboardData.summary || {};
  const benchmark = benchmarkLabel();

  if (!recommendations.length) {
    return `I do not see any results in this view using ${benchmark}. Clear the filters and ask again.`;
  }

  const top = recommendations[0];
  const switched = recommendations.filter((item) => item.upside_vs_current_supplier > 0);
  const topPayer = summary.top_margin_payers?.[0];

  if (q.includes("secondary") || q.includes("supplier") || q.includes("source")) {
    const picks = switched.slice(0, 3);
    if (!picks.length) {
      return `Using ${benchmark}, I do not see a better supplier switch right now. Keep ${top.preferred_supplier} for ${top.drug_name || top.ndc11}.`;
    }
    return `Using ${benchmark}, the best switches are ${picks.map((item) => `${item.drug_name || item.ndc11} to ${item.preferred_supplier}`).join(", ")}.`;
  }

  if (q.includes("payer") || q.includes("plan") || q.includes("insurance")) {
    if (!topPayer) {
      return `I do not have enough payer data in this view using ${benchmark}.`;
    }
    return `${topPayer.payer_plan} looks best right now. Estimated yearly margin is ${currency.format(topPayer.annual_margin)} using ${benchmark}.`;
  }

  if (q.includes("ndc") || q.includes("drug") || q.includes("buy")) {
    return `Buy ${top.drug_name || top.ndc11} from ${top.preferred_supplier}. Estimated pay is ${preciseCurrency.format(top.reimbursement_per_rx)} and margin is ${preciseCurrency.format(top.estimated_margin_per_rx)} per fill using ${benchmark}.`;
  }

  if (q.includes("margin") || q.includes("volume") || q.includes("spend")) {
    return `This view covers ${summary.total_rxs?.toLocaleString("en-US") || 0} fills and about ${currency.format(summary.total_estimated_margin || 0)} in yearly margin using ${benchmark}. Best move: ${top.drug_name || top.ndc11} from ${top.preferred_supplier}.`;
  }

  return `Best move right now: buy ${top.drug_name || top.ndc11} from ${top.preferred_supplier}. I am using ${benchmark}.`;
}

function setActiveTab(tabName) {
  navTabs.forEach((tab) => {
    tab.classList.toggle("active", tab.dataset.tab === tabName);
  });
  sidePanels.forEach((panel) => {
    panel.classList.toggle("active", panel.dataset.panel === tabName);
  });
}

async function loadDashboard() {
  const params = new URLSearchParams();
  if (state.payer) params.set("payer", state.payer);
  if (state.plan) params.set("plan", state.plan);
  if (state.ndc11) params.set("ndc11", state.ndc11);

  const response = await fetch(`/dashboard/data?${params.toString()}`);
  const data = await response.json();
  latestDashboardData = data;

  setOptions(payerFilter, data.filters.payers, "All payers", state.payer);
  setOptions(planFilter, data.filters.plans, "All plans", state.plan);
  setOptions(ndcFilter, data.filters.ndcs, "All NDCs", state.ndc11);

  renderLeadStory(data.lead_story);
  renderOpportunities(data.recommendations);
  renderPayerMix(data.summary.top_margin_payers);

  if (!currentMessages.length) {
    renderChat([
      {
        role: "assistant",
        message: "Ask a question above. I will give you the best buy, best supplier, or best payer in plain language.",
      },
    ]);
  }
}

payerFilter.addEventListener("change", () => {
  state.payer = payerFilter.value;
  loadDashboard();
});

planFilter.addEventListener("change", () => {
  state.plan = planFilter.value;
  loadDashboard();
});

ndcFilter.addEventListener("change", () => {
  state.ndc11 = ndcFilter.value;
  loadDashboard();
});

benchmarkSelect.addEventListener("change", () => {
  state.benchmark = benchmarkSelect.value;
});

resetFilters.addEventListener("click", () => {
  state.payer = "";
  state.plan = "";
  state.ndc11 = "";
  loadDashboard();
});

navTabs.forEach((tab) => {
  tab.addEventListener("click", () => setActiveTab(tab.dataset.tab));
});

promptChips.forEach((chip) => {
  chip.addEventListener("click", () => {
    chatInput.value = chip.dataset.prompt;
    chatInput.focus();
  });
});

useTopPrompt.addEventListener("click", () => {
  const topChip = document.querySelector(".prompt-chip");
  if (!topChip) return;
  chatInput.value = topChip.dataset.prompt;
  chatInput.focus();
});

chatComposer.addEventListener("submit", (event) => {
  event.preventDefault();
  const question = chatInput.value.trim();
  if (!question) return;

  const nextMessages = [
    ...currentMessages,
    { role: "user", message: question },
    { role: "assistant", message: buildCopilotReply(question) },
  ];
  renderChat(nextMessages);
  chatInput.value = "";
});

setActiveTab("ask");
loadDashboard();
