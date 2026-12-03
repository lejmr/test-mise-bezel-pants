import "@wx/ui/style.css";
import { adminClient, dataClient, type QcReport } from "@wx/client";
import { layout } from "@wx/ui";
import { parseRoute } from "./route.ts";
import { session } from "./session.ts";
import { auditPage, loginForm, stationAdmin, stationTable } from "./views.ts";

const data = dataClient(import.meta.env.VITE_DATA_API ?? "http://127.0.0.1:8001");
const app = document.querySelector<HTMLElement>("#app")!;
const show = (body: string) => {
  app.innerHTML = layout(
    "Počasí – správa",
    [
      ["#/", "Stanice"],
      ["#/audit", "Rozhodnutí"],
    ],
    body,
  );
};

const adminApi = () =>
  adminClient(import.meta.env.VITE_ADMIN_API ?? "http://127.0.0.1:8002", session.token() ?? "");

async function render(report: QcReport | null = null): Promise<void> {
  if (!session.token()) {
    show(loginForm());
    return;
  }
  const route = parseRoute(location.hash);
  if (route.page === "audit") {
    show(auditPage(await adminApi().audit()));
    return;
  }
  if (route.page === "stations") {
    show(stationTable(await data.stations()));
    return;
  }
  const [station, flags, queue] = await Promise.all([
    data.station(route.id),
    adminApi().flags(route.id),
    adminApi().queue(route.id),
  ]);
  show(stationAdmin(station, flags, report, queue));
}

app.addEventListener("submit", (event) => {
  const form = event.target as HTMLFormElement;
  if (form.dataset.action !== "login") return;
  event.preventDefault();
  session.login(String(new FormData(form).get("token") ?? ""));
  void render();
});
app.addEventListener("click", async (event) => {
  const target = (event.target as HTMLElement).dataset;
  if (target.action === "logout") {
    session.logout();
    await render();
  } else if (target.action === "qc" && target.station) {
    await render(await adminApi().runQc(target.station));
  } else if ((target.action === "approve" || target.action === "reject") && target.id) {
    const id = Number(target.id);
    await (target.action === "approve" ? adminApi().approve(id) : adminApi().reject(id));
    await render();
  } else if (target.action === "propose" && target.station) {
    await adminApi().propose(target.station);
    await render();
  }
});
window.addEventListener("hashchange", () => render());
void render();
