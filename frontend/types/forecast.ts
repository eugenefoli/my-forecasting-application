import { cn } from "@/lib/utils";

export function clx(...inputs: Parameters<typeof cn>) {
  return cn(...inputs);
}
