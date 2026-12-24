import { useEffect, useId, useRef, useState } from "react";
import { Building2, Trash2, Upload } from "lucide-react";
import { validateLogoFile } from "@/constants/organization";

export default function OrganizationLogoUpload({
  file = null,
  existingPreviewUrl = null,
  onFileChange,
  onRemove,
  disabled = false,
  error = null,
}) {
  const inputId = useId();
  const inputRef = useRef(null);
  const [objectUrl, setObjectUrl] = useState(null);
  const [localError, setLocalError] = useState(null);

  useEffect(() => {
    if (!file) {
      setObjectUrl(null);
      return undefined;
    }
    const url = URL.createObjectURL(file);
    setObjectUrl(url);
    return () => {
      URL.revokeObjectURL(url);
    };
  }, [file]);

  const previewUrl = objectUrl || existingPreviewUrl;
  const displayError = error || localError;

  const handleInputChange = (event) => {
    const selected = event.target.files?.[0] || null;
    if (!selected) return;

    const validationError = validateLogoFile(selected);
    if (validationError) {
      setLocalError(validationError);
      event.target.value = "";
      return;
    }

    setLocalError(null);
    onFileChange?.(selected);
    event.target.value = "";
  };

  const handleRemove = () => {
    setLocalError(null);
    if (inputRef.current) {
      inputRef.current.value = "";
    }
    onRemove?.();
  };

  return (
    <div className="space-y-1.5">
      <label htmlFor={inputId} className="block text-sm font-medium text-foreground">
        Organization logo <span className="font-normal text-muted-foreground">(optional)</span>
      </label>

      <div className="flex items-center gap-3.5 rounded-lg border border-border bg-muted/50 p-3">
        <div className="flex h-14 w-14 shrink-0 items-center justify-center overflow-hidden rounded-xl border border-border bg-card text-muted-foreground">
          {previewUrl ? (
            <img
              src={previewUrl}
              alt="Organization logo preview"
              className="h-full w-full object-cover"
            />
          ) : (
            <Building2 className="h-6 w-6 text-muted-foreground" aria-hidden="true" />
          )}
        </div>

        <div className="min-w-0 flex-1 space-y-1.5">
          <div className="flex flex-wrap items-center gap-2">
            <input
              ref={inputRef}
              id={inputId}
              type="file"
              accept=".png,.jpg,.jpeg,.webp,image/png,image/jpeg,image/webp"
              onChange={handleInputChange}
              disabled={disabled}
              className="sr-only"
            />
            <button
              type="button"
              onClick={() => inputRef.current?.click()}
              disabled={disabled}
              className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-card px-3 py-1.5 text-xs font-medium text-foreground shadow-xs transition-colors hover:bg-muted disabled:cursor-not-allowed disabled:opacity-60"
            >
              <Upload className="h-3.5 w-3.5" />
              <span>{previewUrl ? "Replace Logo" : "Upload Logo"}</span>
            </button>

            {previewUrl && (
              <button
                type="button"
                onClick={handleRemove}
                disabled={disabled}
                className="inline-flex items-center gap-1 rounded-lg border border-destructive/30 bg-card px-2.5 py-1.5 text-xs font-medium text-destructive transition-colors hover:bg-destructive-bg disabled:cursor-not-allowed disabled:opacity-60"
              >
                <Trash2 className="h-3.5 w-3.5" />
                <span>Remove</span>
              </button>
            )}
          </div>

          <p className="text-xs text-muted-foreground">PNG, JPG, JPEG, or WebP. Max 2 MB.</p>
        </div>
      </div>

      {displayError && (
        <p role="alert" className="text-xs text-destructive">
          {displayError}
        </p>
      )}
    </div>
  );
}
