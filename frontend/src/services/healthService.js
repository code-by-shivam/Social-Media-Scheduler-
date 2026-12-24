import api from "@/services/api";

export async function fetchHealthStatus() {
  const { data } = await api.get("/health");
  return data;
}
