// Language: saved choice, else English.
(() => {
  const root = document.documentElement;
  const read = () => { try { return localStorage.getItem("lang"); } catch { return null; } };
  const save = (v) => { try { localStorage.setItem("lang", v); } catch {} };

  const apply = (lang) => {
    root.dataset.lang = lang;
    root.lang = lang === "pt" ? "pt-BR" : "en";
    document.querySelectorAll(".lang button").forEach((b) =>
      b.setAttribute("aria-pressed", String(b.dataset.set === lang)));
  };

  apply(read() ?? "en");

  document.querySelectorAll(".lang button").forEach((b) =>
    b.addEventListener("click", () => { apply(b.dataset.set); save(b.dataset.set); }));
})();
