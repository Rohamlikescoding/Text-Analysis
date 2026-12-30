
const errorEl = document.getElementById("error");
const successEl = document.getElementById("success");

const COOLDOWN_SECONDS = 60;

document.querySelectorAll("form[data-action]").forEach((form) => {
  form.addEventListener("submit", (e) => submitHandler(e, form));
});

async function errorMessage(res) {
  if (res.status === 429) {
    return "Too many attempts. Please wait a moment and try again.";
  }

  const body = await res.json().catch(() => ({}));

  if (Array.isArray(body.detail)) {
    return body.detail
      .map((d) => String(d.msg ?? d).replace(/^Value error, /, ""))
      .join(", ");
  }

  if (typeof body.detail === "string") return body.detail;
  if (typeof body.error === "string") return body.error;

  if (res.status >= 500) {
    return "Server error, please try again later.";
  }

  return "Something went wrong.";
}

function startCooldown(button, seconds) {
  const originalLabel = button.dataset.label ?? button.textContent;

  button.dataset.label = originalLabel;
  button.disabled = true;

  let left = seconds;

  const tick = () => {
    if (left <= 0) {
      button.disabled = false;
      button.textContent = originalLabel;
      return;
    }

    button.textContent = `Try again in ${left}s`;
    left--;

    setTimeout(tick, 1000);
  };

  tick();
}

async function submitHandler(e, form) {
  e.preventDefault();

  const button = form.querySelector('button[type="submit"]');

  if (!button || button.disabled) return;

  if (errorEl) errorEl.textContent = "";
  if (successEl) successEl.textContent = "";

  button.disabled = true;

  let cooldown = 0;

  try {
    const res = await fetch(form.dataset.action, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(Object.fromEntries(new FormData(form))),
      credentials: "same-origin",
    });

    if (res.ok) {
      if (form.dataset.next) {
        window.location.assign(form.dataset.next);
        return;
      }

      if (form.dataset.switchTo) {
        const target = document.getElementById(form.dataset.switchTo);

        if (target) target.checked = true;

        if (successEl) {
          successEl.textContent = form.dataset.success ?? "Done.";
        }

        form.reset();
      }

      return;
    }

    if (res.status === 429) {
      cooldown = COOLDOWN_SECONDS;
    }

    const message = await errorMessage(res);

    if (errorEl) errorEl.textContent = message;

  } catch {
    if (errorEl) {
      errorEl.textContent = "Network error, please try again.";
    }

  } finally {
    if (cooldown) {
      startCooldown(button, cooldown);
    } else {
      button.disabled = false;
    }
  }
}
