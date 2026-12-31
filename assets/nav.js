// Side nav: scrolls to a section on click, and highlights the link for the
// section in the middle of the screen.
(() => {
  const highlight = (id) => {
    document.querySelectorAll(".side-nav a").forEach((link) => {
      if (link.hash === `#${id}`) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
    });
  };

  // The browser reports when a section crosses the middle of the screen, so
  // nothing has to run on every scroll frame.
  const observer = new IntersectionObserver(
    (entries) => entries.forEach((entry) => entry.isIntersecting && highlight(entry.target.id)),
    { rootMargin: "-50% 0px -50% 0px" },
  );
  document.querySelectorAll(".page-section").forEach((section) => observer.observe(section));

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
})();
