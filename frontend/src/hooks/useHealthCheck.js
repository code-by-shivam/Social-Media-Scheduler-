import { useQuery } from "@tanstack/react-query";
import { fetchHealthStatus } from "@/services/healthService";

export function useHealthCheck() {
  return useQuery({
    queryKey: ["health"],
    queryFn: fetchHealthStatus,
  });
}
