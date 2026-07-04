const form = document.getElementById("form");
const input = document.getElementById("question");
const send = document.getElementById("send");
const messages = document.getElementById("messages");
const sources = document.getElementById("sources");
const status = document.getElementById("status");
const themeToggle = document.getElementById("theme-toggle");

const storedTheme = localStorage.getItem("rag-chat-theme");
const prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
setTheme(storedTheme || (prefersDark ? "dark" : "light"));

function setTheme(theme) {
  const nextTheme = theme === "dark" ? "dark" : "light";
  document.documentElement.dataset.theme = nextTheme;
  localStorage.setItem("rag-chat-theme", nextTheme);
  themeToggle.setAttribute("aria-pressed", String(nextTheme === "dark"));
}

function addMessage(kind, label, text) {
  const wrap = document.createElement("article");
  wrap.className = `message ${kind}`;
  const title = document.createElement("div");
  title.className = "label";
  title.textContent = label;
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text;
  wrap.append(title, bubble);
  messages.append(wrap);
  messages.scrollTop = messages.scrollHeight;
}

function renderSources(data) {
  const retrieved = data.retrieved || [];
  if (!retrieved.length) {
    sources.className = "empty";
    sources.textContent = "No se recuperaron fuentes para esta pregunta.";
    return;
  }
  sources.className = "";
  sources.innerHTML = "";
  retrieved.forEach((item) => {
    const card = document.createElement("section");
    card.className = "source-card";
    const title = document.createElement("h2");
    title.textContent = `${item.rank || "-"} - ${item.source_file || "sin fuente"}`;
    const meta = document.createElement("div");
    meta.className = "meta";
    const section = (item.section_path || []).join(" > ") || "sin seccion";
    const pages = (item.pages || []).join(", ") || "sin pagina";
    meta.textContent = `${item.chunk_id || ""} - paginas ${pages} - ${section}`;
    const snippet = document.createElement("div");
    snippet.className = "snippet";
    snippet.textContent = item.content || "";
    const chips = document.createElement("div");
    chips.className = "chips";
    [
      `score ${Number(item.score || 0).toFixed(4)}`,
      item.retriever || "retriever",
      `bm25 ${item.fusion?.bm25_rank ?? "-"}`,
      `emb ${item.fusion?.embedding_rank ?? "-"}`,
    ].forEach((text) => {
      const chip = document.createElement("span");
      chip.className = "chip";
      chip.textContent = text;
      chips.append(chip);
    });
    card.append(title, meta, snippet, chips);
    sources.append(card);
  });
}

themeToggle.addEventListener("click", () => {
  const current = document.documentElement.dataset.theme;
  setTheme(current === "dark" ? "light" : "dark");
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const question = input.value.trim();
  if (!question) return;
  addMessage("user", "Tu", question);
  input.value = "";
  send.disabled = true;
  status.textContent = "Recuperando evidencia y generando respuesta...";
  try {
    const response = await fetch("/api/answer", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    const data = await response.json();
    if (!response.ok || data.error) {
      throw new Error(data.error || "Error generando respuesta.");
    }
    addMessage("assistant", `Respuesta - ${data.model || "OpenAI"}`, data.answer || "");
    renderSources(data);
    const total = data.retrieved ? data.retrieved.length : 0;
    status.textContent = `Respuesta generada con ${total} fuente(s) recuperada(s).`;
  } catch (error) {
    addMessage("error", "Error", error.message || String(error));
    status.textContent = "No se pudo completar la pregunta.";
  } finally {
    send.disabled = false;
    input.focus();
  }
});

input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});
