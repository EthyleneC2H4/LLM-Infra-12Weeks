// Precomputed cases keep the offline reader usable without a kernel or network.
function selectFigure(panel, index) {
  const pick = panel.querySelector(`template[data-mini-value="${index}"]`);
  if (!pick) return;
  for (const button of panel.querySelectorAll("[data-input]")) {
    button.setAttribute("aria-pressed", Number(button.dataset.input) === index);
  }
  for (const figure of panel.querySelectorAll("[data-plot]"))
    figure.hidden = Number(figure.dataset.plot) !== index;
  panel.querySelector("[data-mini-call]").textContent =
    pick.content.textContent;
  panel.querySelector("[data-mini-out]").textContent = pick.dataset.output;
}

for (const panel of document.querySelectorAll(".reading-demo")) {
  const group = panel.querySelector(".change-case");
  const buttons = [...group.querySelectorAll("[data-input]")];
  group.addEventListener("click", (event) => {
    const button = event.target.closest("[data-input]");
    if (!button) return;
    const index = Number(button.dataset.input);
    selectFigure(panel, index);
    try {
      history.replaceState(null, "", "#" + panel.id + "-" + index);
    } catch {
      // Changing a variable still works in file viewers without history support.
    }
  });
  group.addEventListener("keydown", (event) => {
    if (!["ArrowRight", "ArrowLeft", "Home", "End"].includes(event.key)) return;
    const current = buttons.indexOf(event.target);
    if (current < 0) return;
    event.preventDefault();
    const n = buttons.length;
    const index = {
      Home: 0,
      End: n - 1,
      ArrowRight: (current + 1) % n,
      ArrowLeft: (current + n - 1) % n,
    }[event.key];
    buttons[index].focus();
    buttons[index].click();
  });
}
