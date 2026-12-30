const errorEl = document.getElementById("error");
const outputEl = document.getElementById("output");
const historyEl = document.getElementById("history-list");

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

const COOLDOWN_SECONDS = 60;

async function errorMessage(res) {
  if (res.status === 429) {
    return "Too many requests. Please wait a moment and try again.";
  }
  if (res.status === 413) return "File too large (max 1 MB).";
  if (res.status >= 500) return "Server error, please try again later.";

  const body = await res.json().catch(() => ({}));
  if (Array.isArray(body.detail)) {
    return body.detail
      .map((d) => d.msg.replace(/^Value error, /, ""))
      .join(", ");
  }
  return typeof body.detail === "string" ? body.detail : "Something went wrong";
}

function startCooldown(seconds) {
  const buttons = document.querySelectorAll("button[type=submit]");
  buttons.forEach((b) => {
    b.dataset.label ??= b.textContent;
    b.disabled = true;
  });

  let left = seconds;
  const tick = () => {
    if (left <= 0) {
      buttons.forEach((b) => {
        b.disabled = false;
        b.textContent = b.dataset.label;
      });
      return;
    }
    buttons.forEach((b) => (b.textContent = `Try again in ${left}s`));
    left -= 1;
    setTimeout(tick, 1000);
  };
  tick();
}

function summaryCard(value, label) {
  const card = el("div", "summary-card");
  card.append(
    el("span", "summary-value", value),
    el("span", "summary-label", label),
  );
  return card;
}

function renderResult(data) {
  outputEl.replaceChildren();

  if (data.filename) outputEl.append(el("h3", "", data.filename));

  if (data.transformed != undefined) {
    const card = el("div", "card");
    const pre = el("pre", "", data.transformed);
    pre.style.whiteSpace = "pre-wrap";
    pre.style.margin = "0";
    card.append(el("h2", "", "Transformed text"), pre);
    outputEl.append(card);
  }

  if (data.summary) {
    const s = data.summary;
    const card = el("div", "card");
    const cards = el("div", "summary-cards");
    cards.append(
      summaryCard(s.lines, "Lines"),
      summaryCard(s.sentences, "Sentences"),
      summaryCard(Number(s.avg_word_length).toFixed(2), "Avg. word length"),
    );
    card.append(el("h2", "", "Summary"), cards);
    outputEl.append(card);
  }

  if (data.result) {
    const r = data.result;
    const wrap = el("div", "card");
    wrap.append(el("h2", "", "All stats"));

    const stats = el("div", "stats");
    const rows = [
      ["Words", r.words],
      ["Characters", r.characters_with_space],
      ["Characters without spaces", r.characters_without_space],
      ["Lines", r.lines],
      ["Sentences", r.sentences],
      ["Avg. word length", Number(r.avg_word_length).toFixed(2)],
    ];
    for (const [label, value] of rows) {
      const row = el("div", "stat");
      row.append(el("p", "", label), el("span", "", value));
      stats.append(row);
    }
    wrap.append(stats);

    const entries = Object.entries(r.top_word_frequency ?? {});
    if (entries.length) {
      const max = Math.max(...entries.map(([, c]) => c), 1);
      const table = el("table", "freq");
      for (const [word, count] of entries) {
        const tr = el("tr");
        const bar = el("td", "bar");
        const fill = el("div");
        fill.style.width = Math.round((count / max) * 100) + "%";
        bar.append(fill);
        tr.append(el("td", "", word), bar, el("td", "", count));
        table.append(tr);
      }
      wrap.append(el("h3", "", "Top words"), table);
    }

    const details = el("details");
    details.append(el("summary", "", "Text"), el("p", "", r.text ?? ""));
    wrap.append(details);

    outputEl.append(wrap);
  }
}

function renderHistory(items) {
  historyEl.replaceChildren();
  for (const item of items) {
    const card = el("div", "card");
    const cards = el("div", "summary-cards");
    cards.append(
      summaryCard(item.word_count, "Words"),
      summaryCard(item.character_count, "characters"),
    );
    card.append(el("p", "", item.raw_text), cards);
    historyEl.append(card);
  }
}

async function refreshHistory() {
  const res = await fetch("/analyze/history", { credentials: "same-origin" });
  if (res.ok) renderHistory(await res.json());
}

async function submitHandler(e) {
  e.preventDefault();
  const form = e.currentTarget;
  errorEl.textContent = "";

  const button = form.querySelector("button[type=submit]");
  button.disabled = true;
  let cooldown = 0;

  try {
    const fd = new FormData(form);
    const options = { method: "POST", credentials: "same-origin" };

    if (form.hasAttribute("data-multipart")) {
      options.body = fd;
    } else {
      const data = Object.fromEntries(fd);
      data.frequent = Number(data.frequent);
      options.headers = { "Content-Type": "application/json" };
      options.body = JSON.stringify(data);
    }

    const res = await fetch(form.dataset.action, options);

    if (res.status === 401) {
      window.location.assign("/login");
      return;
    }
    if (!res.ok) {
      if (res.status === 429) cooldown = COOLDOWN_SECONDS;
      errorEl.textContent = await errorMessage(res);
      return;
      // const body = await res.json().catch(() => ({}));
      // errorEl.textContent = errorMessage(body);
      // return;
    }

    renderResult(await res.json());
    refreshHistory();
  } catch {
    errorEl.textContent = "Network error, please try again.";
  } finally {
    if (cooldown) startCooldown(cooldown);
    else button.disabled = false;
  }
}

document.querySelectorAll("form[data-action]").forEach((form) => {
  form.addEventListener("submit", submitHandler);
});

document.getElementById("logout-btn").addEventListener("click", async () => {
  await fetch("/logout", { method: "POST", credentials: "same-origin" });
  window.location.assign("/login");
});
