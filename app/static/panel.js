import { api } from "./api.js";

const byId = (id) => document.getElementById(id);

function show(text, isError = false) {
  byId("message").textContent = text;
  byId("message").classList.toggle("text-danger", isError);
}

function handle(error) {
  if (error.status === 401) location.href = "/";
  else show(error.message, true);
}

function makeRow(link) {
  const row = byId("row").content.cloneNode(true).firstElementChild;
  const short = row.querySelector(".short");
  // textContent kullanılır: linkin içinde HTML olsa bile çalışmaz (XSS önlemi).
  short.textContent = link.short_url.replace(/^https?:\/\//, "");
  short.href = link.short_url;
  row.querySelector(".target").textContent = link.target_url;
  row.querySelector(".target").title = link.target_url;
  row.querySelector(".clicks").textContent = `${link.clicks} tıklanma`;
  row.querySelector(".copy").addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(link.short_url);
      show("Link kopyalandı.");
    } catch {
      show("Kopyalanamadı. Linki seçip elle kopyala.", true);
    }
  });
  row.querySelector(".delete").addEventListener("click", async () => {
    if (!confirm("Bu link silinsin mi? Kısa adres artık açılmaz.")) return;
    try {
      await api(`links/${link.id}`, "DELETE");
      await refresh();
      show("Link silindi.");
    } catch (error) {
      handle(error);
    }
  });
  return row;
}

async function refresh() {
  const links = await api("links");
  byId("links").replaceChildren(...links.map(makeRow));
  byId("empty").hidden = links.length > 0;
}

byId("form").addEventListener("submit", async (event) => {
  event.preventDefault();
  byId("submit").disabled = true;
  try {
    await api("links", "POST", { target_url: byId("url").value.trim() });
    byId("url").value = "";
    await refresh();
    show("Link kısaltıldı.");
  } catch (error) {
    if (error.status === 422) error.message = "Geçerli bir adres yaz. http:// veya https:// ile başlamalı.";
    handle(error);
  } finally {
    byId("submit").disabled = false;
  }
});

byId("logout").addEventListener("click", async () => {
  try {
    await api("logout", "POST");
    location.href = "/";
  } catch (error) {
    handle(error);
  }
});

// Kısa link başka sekmede açılır; geri dönünce sayı güncellensin.
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) refresh().catch(handle);
});

try {
  byId("username").textContent = (await api("me")).username;
  await refresh();
} catch (error) {
  handle(error);
}
