// Side nav: scrolls to a section on click, and highlights the link for the
// section in the middle of the screen.
(() => {
  let queued = false;

  const update = () => {
    queued = false;
    const middle = window.innerHeight / 2;
    let current = null;
    document.querySelectorAll(".page-section").forEach((section) => {
      if (section.getBoundingClientRect().top <= middle) current = section.id;
    });
    document.querySelectorAll(".side-nav a").forEach((link) => {
      if (link.hash === `#${current}`) {
        link.setAttribute("aria-current", "true");
      } else {
        link.removeAttribute("aria-current");
      }
    });
  };

  const queue = () => {
    if (!queued) {
      queued = true;
      requestAnimationFrame(update);
    }
  };

  // Scroll directly rather than through the page router, which would treat the
  // click as a navigation and reset the contact form.
  document.addEventListener(
    "click",
    (event) => {
      if (event.target.closest?.(".to-top")) {
        window.scrollTo({ top: 0 });
        return;
      }
      const link = event.target.closest?.(".side-nav a");
      if (!link || event.metaKey || event.ctrlKey || event.shiftKey) return;
      const section = document.getElementById(link.hash.slice(1));
      if (!section) return;
      event.preventDefault();
      section.scrollIntoView();
      history.replaceState(history.state, "", link.hash);
    },
    true,
  );

  window.addEventListener("scroll", queue, { passive: true });
  window.addEventListener("resize", queue);
  window.addEventListener("load", queue);
  queue();
})();
