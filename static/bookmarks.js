document.querySelectorAll(".star").forEach(button => {
  button.onclick = async () => {
    const card = button.closest("article");
    const link = card.querySelector("a");
    const add = button.getAttribute("aria-pressed") !== "true";
    button.disabled = true;
    try {
      const result = await fetch("/bookmark", {
        method: "POST",
        headers: {"X-Token": document.querySelector('meta[name="token"]').content},
        body: new URLSearchParams({url: link.href, title: link.textContent, add: add ? "1" : "0"})
      });
      if (!result.ok) throw Error();
      button.setAttribute("aria-pressed", String(add));
      button.textContent = add ? "★ حذف از ذخیره‌ها" : "☆ ذخیره";
      const count = document.querySelector("#count");
      count.textContent = Number(count.textContent) + (add ? 1 : -1);
      const empty = document.querySelector("#empty");
      if (empty && !add) {
        card.remove();
        empty.hidden = !!document.querySelector("article");
      }
    } catch {
      alert("ذخیره انجام نشد. صفحه را تازه کن و دوباره تلاش کن.");
    } finally {
      button.disabled = false;
    }
  };
});
