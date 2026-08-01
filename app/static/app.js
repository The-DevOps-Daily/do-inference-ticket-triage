const form = document.querySelector("#ticket-form");
const submitButton = document.querySelector("#submit-button");
const description = document.querySelector("#description");
const characterCount = document.querySelector("#character-count");
const emptyState = document.querySelector("#empty-state");
const errorState = document.querySelector("#error-state");
const errorMessage = document.querySelector("#error-message");
const analysis = document.querySelector("#analysis");
const resultPanel = document.querySelector(".result-panel");
const accessCodeField = document.querySelector("#access-code-field");
const latency = document.querySelector("#latency");

const exampleTicket = {
  subject: "Production API timing out after this morning's deploy",
  description:
    "Since 09:20 UTC, every request to our production API has taken more than 30 seconds " +
    "and roughly half return a 504. Our status page still shows everything operational. " +
    "This is blocking checkout for our customers. We deployed version 2.4 about ten minutes " +
    "before the issue began. Please help us identify whether we need to roll back.",
  customer_plan: "business",
};

document.querySelector("#load-example").addEventListener("click", () => {
  document.querySelector("#subject").value = exampleTicket.subject;
  description.value = exampleTicket.description;
  document.querySelector("#customer-plan").value = exampleTicket.customer_plan;
  updateCharacterCount();
  description.focus();
});

description.addEventListener("input", updateCharacterCount);

document.querySelector("#copy-response").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  const text = document.querySelector("#draft-response").textContent;
  await navigator.clipboard.writeText(text);
  button.textContent = "Copied";
  window.setTimeout(() => {
    button.textContent = "Copy";
  }, 1500);
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  setLoading(true);
  showState("empty");

  const payload = {
    subject: document.querySelector("#subject").value,
    description: description.value,
    customer_plan: document.querySelector("#customer-plan").value,
  };
  const accessCode = document.querySelector("#access-code").value;
  const headers = {"Content-Type": "application/json"};
  if (accessCode) {
    headers["X-App-Access-Token"] = accessCode;
  }

  try {
    const response = await fetch("/api/triage", {
      method: "POST",
      headers,
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(readError(data));
    }
    renderAnalysis(data);
  } catch (error) {
    errorMessage.textContent =
      error instanceof Error ? error.message : "The request could not be completed.";
    showState("error");
  } finally {
    setLoading(false);
  }
});

async function loadConfiguration() {
  try {
    const response = await fetch("/api/config");
    if (!response.ok) {
      throw new Error("Configuration request failed");
    }
    const config = await response.json();
    document.querySelector("#model-name").textContent = config.model;
    accessCodeField.hidden = !config.access_token_required;
  } catch {
    document.querySelector("#model-name").textContent = "Unavailable";
  }
}

function renderAnalysis(data) {
  const result = data.analysis;
  setText("#urgency", result.urgency);
  document.querySelector("#urgency").dataset.urgency = result.urgency;
  setText("#category", humanize(result.category));
  setText("#sentiment", humanize(result.sentiment));
  setText("#summary", result.summary);
  setText("#recommended-action", result.recommended_action);
  setText("#draft-response", result.draft_response);

  const tagList = document.querySelector("#tags");
  tagList.replaceChildren();
  for (const tagText of result.tags) {
    const tag = document.createElement("span");
    tag.className = "tag";
    tag.textContent = `#${tagText.replace(/^#/, "")}`;
    tagList.appendChild(tag);
  }

  latency.textContent = `${data.latency_ms} ms`;
  latency.hidden = false;

  const usage = data.usage;
  document.querySelector("#usage-line").textContent =
    usage && usage.total_tokens
      ? `${data.model} · ${usage.total_tokens.toLocaleString()} tokens`
      : data.model;
  showState("analysis");
}

function showState(state) {
  emptyState.hidden = state !== "empty";
  errorState.hidden = state !== "error";
  analysis.hidden = state !== "analysis";
  if (state !== "analysis") {
    latency.hidden = true;
  }
}

function setLoading(isLoading) {
  submitButton.disabled = isLoading;
  submitButton.classList.toggle("is-loading", isLoading);
  resultPanel.setAttribute("aria-busy", String(isLoading));
}

function setText(selector, value) {
  document.querySelector(selector).textContent = value;
}

function humanize(value) {
  return value.replaceAll("_", " ");
}

function readError(data) {
  if (typeof data.detail === "string") {
    return data.detail;
  }
  if (Array.isArray(data.detail) && data.detail.length > 0) {
    return data.detail.map((item) => item.msg).join(" ");
  }
  return "The inference request failed. Please try again.";
}

function updateCharacterCount() {
  characterCount.textContent = description.value.length.toLocaleString();
}

loadConfiguration();
updateCharacterCount();
