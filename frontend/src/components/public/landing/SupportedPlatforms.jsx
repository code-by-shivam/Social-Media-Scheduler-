import { Bookmark, Camera, Globe, Linkedin, Share2 } from "lucide-react";
import RevealOnScroll from "@/components/public/RevealOnScroll";

const PLATFORMS = [
  { name: "LinkedIn", icon: Linkedin },
  { name: "Instagram", icon: Camera },
  { name: "Facebook", icon: Share2 },
  { name: "X / Twitter", icon: Globe },
  { name: "Pinterest", icon: Bookmark },
];

export default function SupportedPlatforms() {
  return (
    <section className="border-y border-border bg-card/50 py-8">
      <div className="mx-auto max-w-7xl px-5 sm:px-6">
        <RevealOnScroll>
          <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
            <div className="max-w-md">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-foreground">
                Supported Social Platforms
              </h2>
              <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                Connect and manage multiple authorized accounts per organization workspace.
                Supported publishing and analytics capabilities depend on each platform&apos;s
                authorized API scope and account permissions.
              </p>
            </div>

            <ul className="flex flex-wrap items-center gap-2.5">
              {PLATFORMS.map((platform) => {
                const Icon = platform.icon;
                return (
                  <li
                    key={platform.name}
                    className="inline-flex items-center gap-2 rounded-lg border border-border bg-card px-3.5 py-2 text-xs font-semibold text-foreground shadow-2xs"
                  >
                    <Icon className="h-3.5 w-3.5 text-brand" aria-hidden="true" />
                    <span>{platform.name}</span>
                  </li>
                );
              })}
            </ul>
          </div>
        </RevealOnScroll>
      </div>
    </section>
  );
}
