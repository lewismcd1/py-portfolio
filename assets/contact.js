// Contact form: sends the message to /api/contact without leaving the page.
(() => {
  const FAILED = "Sorry, your message couldn't be sent. Please try again later.";

  document.addEventListener("submit", async (event) => {
    const form = event.target;
    if (form.id !== "contact-form") return;
    event.preventDefault();

    const button = form.querySelector("button[type=submit]");
    const error = document.getElementById("contact-error");
    error.textContent = "";
    button.disabled = true;

    try {
      const response = await fetch(form.action, { method: "POST", body: new FormData(form) });
      const result = await response.json();
      if (response.ok) {
        form.style.display = "none";
        document.getElementById("contact-sent").textContent = "Thanks! Your message has been sent.";
      } else {
        error.textContent = result.error || FAILED;
      }
    } catch {
      error.textContent = FAILED;
    } finally {
      button.disabled = false;
    }
  });
})();
