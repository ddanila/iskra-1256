const field = document.querySelector("input"), matches = document.querySelector("#matches");
const index = [...document.querySelectorAll(matches.dataset.index ?? "article")];
function clearSearch() {
  matches.replaceChildren();
  field.value = "";
}
field.addEventListener("input", () => {
  matches.replaceChildren();
  const q = field.value.trim().toLowerCase();
  if (!q) return;
  for (const article of index) {
    if (!(article.dataset.keys ?? article.textContent).toLowerCase().includes(q)) continue;
    const link = document.createElement("a");
    link.href = "#" + article.id;
    link.textContent = article.querySelector("h1,h2").textContent;
    link.onclick = clearSearch;
    matches.append(link);
  }
  if (!matches.childElementCount) matches.textContent = matches.dataset.empty ?? (document.documentElement.lang === "ru" ? "Команда не найдена. Проверьте карту кодов." : "No listed operation. See the opcode map for unlisted bytes.");
});
field.onkeydown = e => {
  if (e.key === "Escape") clearSearch();
  if (e.key === "Enter") matches.firstElementChild?.click();
};
document.addEventListener("click", e => {
  if (e.target !== field) clearSearch();
});
