import { api } from "./api.js";

const byId = (id) => document.getElementById(id);
let registering = false;

byId("switch").addEventListener("click", () => {
  registering = !registering;
  const action = registering ? "Kayıt ol" : "Giriş yap";
  byId("title").textContent = action;
  byId("submit").textContent = action;
  byId("switch-text").textContent = registering ? "Zaten hesabın var mı?" : "Hesabın yok mu?";
  byId("switch").textContent = registering ? "Giriş yap" : "Kayıt ol";
  byId("password").autocomplete = registering ? "new-password" : "current-password";
  byId("message").textContent = "";
});

byId("form").addEventListener("submit", async (event) => {
  event.preventDefault();
  byId("message").textContent = "";
  byId("submit").disabled = true;
  try {
    await api(registering ? "register" : "login", "POST", {
      username: byId("username").value,
      password: byId("password").value,
    });
    location.href = "/panel";
  } catch (error) {
    byId("message").textContent = error.message;
    byId("submit").disabled = false;
  }
});
