import "@wx/ui/style.css";
import { ApiError, adminClient, dataClient, type QcReport } from "@wx/client";
import { layout } from "@wx/ui";
import { parseRoute } from "./route.ts";
import { session } from "./session.ts";
import { auditPage, failure, loginForm, stationAdmin, stationTable } from "./views.ts";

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

async function page(report: QcReport | null): Promise<void> {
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

/** A rejected token logs the operator out and asks again; any other failure is shown. */
async function render(report: QcReport | null = null): Promise<void> {
  try {
    await page(report);
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      session.logout();
      show(loginForm("Token nebyl přijat, přihlaste se znovu."));
    } else {
      show(failure(String(error)));
    }
  }
}

app.addEventListener("submit", (event) => {
  const form = event.target as HTMLFormElement;
  if (form.dataset.action !== "login") return;
  event.preventDefault();
  session.login(String(new FormData(form).get("token") ?? ""));
  void render();
});
/** Runs a change, then shows the page again, with the QC report when the change was a QC run. */
async function act(change: () => Promise<unknown>): Promise<void> {
  try {
    const result = await change();
    await render(result && typeof result === "object" && "checked" in result ? (result as QcReport) : null);
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      session.logout();
      show(loginForm("Token nebyl přijat, přihlaste se znovu."));
    } else {
      show(failure(String(error)));
    }
  }
}

app.addEventListener("click", async (event) => {
  const target = (event.target as HTMLElement).dataset;
  const station = target.station;
  if (target.action === "logout") {
    session.logout();
    await render();
  } else if (target.action === "qc" && station) {
    await act(() => adminApi().runQc(station));
  } else if ((target.action === "approve" || target.action === "reject") && target.id) {
    const id = Number(target.id);
    await act(() => (target.action === "approve" ? adminApi().approve(id) : adminApi().reject(id)));
  } else if (target.action === "approve-all" && station) {
    await act(() => adminApi().approveAll(station));
  } else if (target.action === "propose" && station) {
    await act(() => adminApi().propose(station));
  }
});
window.addEventListener("hashchange", () => render());
void render();
