import { dataClient } from "@wx/client";
import { failure, stationList } from "./views.ts";

const api = dataClient(import.meta.env.VITE_DATA_API ?? "http://127.0.0.1:8001");
const app = document.querySelector<HTMLElement>("#app")!;

async function render(): Promise<void> {
  try {
    app.innerHTML = stationList(await api.stations());
  } catch (error) {
    app.innerHTML = failure(String(error));
  }
}

window.addEventListener("hashchange", render);
void render();
