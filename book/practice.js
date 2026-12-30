// The manuscript and print edition include every answer even without JavaScript.
const practice = document.querySelector("#practice");
const answers = [...document.querySelectorAll(".answer")];
function showAnswer(answer, visible) {
  answer.hidden = !visible;
  const toggle = document.querySelector('[aria-controls="' + answer.id + '"]');
  toggle.setAttribute("aria-expanded", String(visible));
  toggle.textContent = visible ? "Скрыть ответ" : "Показать ответ";
}
for (const answer of answers) {
  const toggle = document.querySelector('[aria-controls="' + answer.id + '"]');
  toggle.onclick = () => showAnswer(answer, answer.hidden);
}
practice.onclick = () => {
  const visible = practice.getAttribute("aria-pressed") === "true";
  for (const answer of answers) showAnswer(answer, visible);
  practice.setAttribute("aria-pressed", String(!visible));
  practice.textContent = visible ? "Скрыть ответы" : "Показать все ответы";
};
for (const button of document.querySelectorAll(".copy")) {
  button.onclick = async () => {
    const source = button.closest("figure").querySelector("pre");
    try {
      await navigator.clipboard.writeText(source.textContent);
      button.textContent = "Скопировано";
    } catch {
      const selection = window.getSelection();
      selection.selectAllChildren(source);
      button.textContent = "Текст выделен · Ctrl+C / ⌘C";
    }
    setTimeout(() => {button.textContent = "Скопировать";}, 2500);
  };
}
for (const cap of document.querySelectorAll(".keymap button")) {
  cap.onclick = () => {
    document.querySelector(".keymap .selected")?.classList.remove("selected");
    cap.classList.add("selected");
    const topic = document.getElementById(cap.dataset.page);
    const link = document.createElement("a");
    link.href = "#" + topic.id;
    link.textContent = topic.querySelector("h1").textContent + " →";
    document.querySelector(".keyhint").replaceChildren(
      "S" + cap.dataset.switch + " · " + cap.title, link
    );
  };
}
