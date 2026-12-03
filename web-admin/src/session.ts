const KEY = "wx-admin-token";

/** The operator's token for this browser session; nothing survives closing the tab. */
export const session = {
  token: (store: Pick<Storage, "getItem"> = sessionStorage): string | null => store.getItem(KEY),
  login: (token: string, store: Pick<Storage, "setItem"> = sessionStorage) =>
    store.setItem(KEY, token.trim()),
  logout: (store: Pick<Storage, "removeItem"> = sessionStorage) => store.removeItem(KEY),
};
