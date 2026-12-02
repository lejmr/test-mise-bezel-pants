import "@wx/ui/style.css";
import { dataClient } from "@wx/client";
import { session } from "./session.ts";
import { loginForm, stationTable } from "./views.ts";

const data = dataClient(import.meta.env.VITE_DATA_API ?? "http://127.0.0.1:8001");
const app = document.querySelector<HTMLElement>("#app")!;

async function render(): Promise<void> {
  if (!session.token()) {
    app.innerHTML = loginForm();
    return;
  }
  app.innerHTML = stationTable(await data.stations());
}

app.addEventListener("submit", (event) => {
  const form = event.target as HTMLFormElement;
  if (form.dataset.action !== "login") return;
  event.preventDefault();
  session.login(String(new FormData(form).get("token") ?? ""));
  void render();
});
app.addEventListener("click", (event) => {
  if ((event.target as HTMLElement).dataset.action === "logout") {
    session.logout();
    void render();
  }
});
window.addEventListener("hashchange", render);
void render();
