import { useEffect } from "react";
import { X } from "lucide-react";
import { cn } from "@/lib/utils";

export function Sheet({ open, onOpenChange, children }) {
  useEffect(() => {
    if (!open) return undefined;
    const handleKeyDown = (event) => {
      if (event.key === "Escape") {
        onOpenChange?.(false);
      }
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [open, onOpenChange]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      <div
        className="fixed inset-0 bg-sidebar/55 backdrop-blur-[1px] transition-opacity"
        aria-hidden="true"
        onClick={() => onOpenChange?.(false)}
      />
      {children}
    </div>
  );
}

export function SheetContent({ className, children, onClose }) {
  return (
    <div
      role="dialog"
      aria-modal="true"
      className={cn(
        "relative z-50 flex h-full w-full max-w-xl flex-col border-l border-border bg-card text-card-foreground shadow-2xl",
        className
      )}
    >
      {onClose && (
        <button
          type="button"
          onClick={onClose}
          aria-label="Close drawer"
          className="absolute top-4 right-4 rounded-md p-1.5 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
        >
          <X className="h-4 w-4" />
        </button>
      )}
      {children}
    </div>
  );
}

export function SheetHeader({ className, children }) {
  return (
    <div className={cn("border-b border-border px-6 py-4 pr-12", className)}>
      {children}
    </div>
  );
}

export function SheetTitle({ className, children }) {
  return (
    <h2 className={cn("font-heading text-lg font-semibold text-card-foreground", className)}>
      {children}
    </h2>
  );
}

export function SheetDescription({ className, children }) {
  return <p className={cn("mt-1 text-xs text-muted-foreground", className)}>{children}</p>;
}

export function SheetFooter({ className, children }) {
  return (
    <div
      className={cn(
        "flex flex-wrap items-center justify-end gap-2 border-t border-border bg-muted/60 px-6 py-4",
        className
      )}
    >
      {children}
    </div>
  );
}
