import AppLayout from "@/components/layout/AppLayout";

export default function WorkspaceShell({ organizationId = null, children }) {
  return <AppLayout organizationId={organizationId}>{children}</AppLayout>;
}
