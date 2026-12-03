import "@wx/ui/style.css";
import { ApiError, dataClient } from "@wx/client";
import { layout } from "@wx/ui";
import { keepFresh } from "./refresh.ts";
import { parseRoute, startOf } from "./route.ts";
import { failure, stationList, stationPage } from "./views.ts";

const api = dataClient(import.meta.env.VITE_DATA_API ?? "http://127.0.0.1:8001");
const app = document.querySelector<HTMLElement>("#app")!;
const show = (body: string) => {
  app.innerHTML = layout("Počasí", [["#/", "Stanice"]], body);
};

async function render(): Promise<void> {
  const route = parseRoute(location.hash);
  try {
    if (route.page === "stations") {
      show(stationList(await api.stations()));
      return;
    }
    const [station, points, latest, quality] = await Promise.all([
      api.station(route.id),
      route.step
        ? api
            .resampled(route.id, route.step, { start: startOf(route.days, new Date()) })
            .then((s) => s.points)
        : api.series(route.id, { start: startOf(route.days, new Date()), limit: 5000 }).then((p) => p.points),
      api
        .latest(route.id)
        .catch((e: unknown) => (e instanceof ApiError && e.status === 404 ? null : Promise.reject(e))),
      api.quality(route.id),
    ]);
    show(
      stationPage(
        station,
        points,
        latest,
        route.step,
        quality,
        route.days,
        api.csvUrl(route.id, { start: startOf(route.days, new Date()) }),
      ),
    );
  } catch (error) {
    show(failure(String(error)));
  }
}

window.addEventListener("hashchange", render);
keepFresh(render, 60);
void render();
