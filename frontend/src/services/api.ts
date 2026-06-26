import axios from "axios";

export const api = axios.create({
  baseURL: "/api",
  headers: { "Content-Type": "application/json" },
});

export function setAuthToken(token: string | null) {
  if (token) {
    api.defaults.headers.common["Authorization"] = `Bearer ${token}`;
  } else {
    delete api.defaults.headers.common["Authorization"];
  }
}

export function createSSEConnection(
  url: string,
  onEvent: (event: string, data: any) => void,
  onError?: (err: any) => void
): () => void {
  const token = localStorage.getItem("token");
  const eventSource = new EventSource(`${api.defaults.baseURL || ""}${url}?token=${token}`);

  eventSource.onmessage = (event) => {
    try {
      const parsed = JSON.parse(event.data);
      onEvent(parsed.event || "message", parsed);
    } catch {
      onEvent("message", event.data);
    }
  };

  eventSource.addEventListener("status_update", (e: any) => onEvent("status_update", JSON.parse(e.data)));
  eventSource.addEventListener("research_finding", (e: any) => onEvent("research_finding", JSON.parse(e.data)));
  eventSource.addEventListener("question", (e: any) => onEvent("question", e.data));
  eventSource.addEventListener("outline_proposed", (e: any) => onEvent("outline_proposed", JSON.parse(e.data)));
  eventSource.addEventListener("graph_node_created", (e: any) => onEvent("graph_node_created", JSON.parse(e.data)));

  eventSource.onerror = (err) => {
    onError?.(err);
    eventSource.close();
  };

  return () => eventSource.close();
}
