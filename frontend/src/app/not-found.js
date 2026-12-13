import { EmptyState } from "@/components/ui";

export default function NotFound() {
  return <EmptyState icon="explore_off" title="Page not found" text="That page doesn't exist." href="/dashboard" action="Go to dashboard" />;
}
