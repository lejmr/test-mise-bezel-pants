import { ApiError, dataClient } from "@wx/client";
import { parseRoute } from "./route.ts";
import { failure, stationList, stationPage } from "./views.ts";

const api = dataClient(import.meta.env.VITE_DATA_API ?? "http://127.0.0.1:8001");
const app = document.querySelector<HTMLElement>("#app")!;

async function render(): Promise<void> {
  const route = parseRoute(location.hash);
  try {
    if (route.page === "stations") {
      app.innerHTML = stationList(await api.stations());
      return;
    }
    const [station, page, latest] = await Promise.all([
      api.station(route.id),
      api.series(route.id, { limit: 5000 }),
      api
        .latest(route.id)
        .catch((e: unknown) => (e instanceof ApiError && e.status === 404 ? null : Promise.reject(e))),
    ]);
    app.innerHTML = stationPage(station, page.points, latest);
  } catch (error) {
    app.innerHTML = failure(String(error));
  }
}

window.addEventListener("hashchange", render);
void render();
