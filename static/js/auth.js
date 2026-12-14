const errorEl = document.getElementById("error");
const successEl = document.getElementById("success");

document.querySelectorAll("form[data-action]").forEach((form) => {
  form.addEventListener("submit", (e) => submitHandler(e,form));
});

async function submitHandler(e,form) {
  e.preventDefault();
  errorEl.textContent = "";
  successEl.textContent = "";

  const button = form.querySelector("button[type=submit]");
  button.disabled = true;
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
        document.getElementById(form.dataset.switchTo).checked = true;
        successEl.textContent = form.dataset.success ?? "Done.";
        form.reset();
      }
      return;
    }

    const body = await res.json().catch(() => ({}));
    errorEl.textContent = Array.isArray(body.detail)
      ? body.detail.map((d) => d.msg.replace(/^Value error, /, "")).join(", ")
      : (body.detail ?? "Something went wrong");
  } catch {
    errorEl.textContent = "Network error, please try again.";
  } finally {
    button.disabled = false;
  }
}
