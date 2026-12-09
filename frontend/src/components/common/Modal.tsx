import { useEffect, useId, useRef } from "react";
import { cn } from "@/utils/styleUtils";
import { X } from "./Icons";

interface ModalProps {
  isOpen: boolean;
  onClose: () => void;
  title?: string;
  ariaLabel?: string;
  children: React.ReactNode;
  footer?: React.ReactNode;
  maxWidth?:
    | "xs"
    | "sm"
    | "md"
    | "lg"
    | "xl"
    | "2xl"
    | "3xl"
    | "4xl"
    | "5xl"
    | "full";
  variant?: "default" | "lightbox";
  hideHeader?: boolean;
  panelClassName?: string;
  contentClassName?: string;
}

const MAX_WIDTH_CLASSES = {
  xs: "max-w-xs",
  sm: "max-w-sm",
  md: "max-w-md",
  lg: "max-w-lg",
  xl: "max-w-xl",
  "2xl": "max-w-2xl",
  "3xl": "max-w-3xl",
  "4xl": "max-w-4xl",
  "5xl": "max-w-5xl",
  full: "max-w-full",
} as const;

function isPointerOutsideDialog(
  e: PointerEvent,
  dialog: HTMLDialogElement,
): boolean {
  const rect = dialog.getBoundingClientRect();
  return (
    e.clientX < rect.left ||
    e.clientX > rect.right ||
    e.clientY < rect.top ||
    e.clientY > rect.bottom
  );
}

const Modal = ({
  isOpen,
  onClose,
  title,
  ariaLabel,
  children,
  footer,
  maxWidth = "lg",
  variant = "default",
  hideHeader = false,
  panelClassName,
  contentClassName,
}: ModalProps) => {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  const onCloseRef = useRef(onClose);

  useEffect(() => {
    onCloseRef.current = onClose;
  }, [onClose]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) {
      return;
    }

    if (isOpen) {
      if (!dialog.open) {
        if (typeof dialog.showModal === "function") {
          dialog.showModal();
        } else {
          dialog.setAttribute("open", "");
        }
      }
    } else if (dialog.open) {
      if (typeof dialog.close === "function") {
        dialog.close();
      } else {
        dialog.removeAttribute("open");
      }
    }
  }, [isOpen]);

  useEffect(() => {
    if (!isOpen) {
      return;
    }
    const dialog = dialogRef.current;
    if (!dialog) {
      return;
    }

    const handleClose = () => {
      dialog.returnValue = "";
      onCloseRef.current();
    };
    dialog.addEventListener("close", handleClose);

    // Safari fallback for light-dismiss when native closedby="any" is unsupported
    const supportsClosedBy =
      typeof HTMLDialogElement !== "undefined" &&
      "closedBy" in HTMLDialogElement.prototype;

    if (supportsClosedBy) {
      return () => {
        dialog.removeEventListener("close", handleClose);
      };
    }

    let pressedOutside = false;
    const handlePointerDown = (e: PointerEvent) => {
      pressedOutside = isPointerOutsideDialog(e, dialog);
    };
    const handlePointerUp = (e: PointerEvent) => {
      if (pressedOutside && isPointerOutsideDialog(e, dialog) && dialog.open) {
        dialog.close();
      }
      pressedOutside = false;
    };

    dialog.addEventListener("pointerdown", handlePointerDown);
    dialog.addEventListener("pointerup", handlePointerUp);
    return () => {
      dialog.removeEventListener("close", handleClose);
      dialog.removeEventListener("pointerdown", handlePointerDown);
      dialog.removeEventListener("pointerup", handlePointerUp);
    };
  }, [isOpen]);

  if (!isOpen) {
    return null;
  }

  const closedByAttr = { closedby: "any" } as Record<string, string>;

  if (variant === "lightbox") {
    return (
      <dialog
        ref={dialogRef}
        {...closedByAttr}
        aria-label={ariaLabel ?? "Image lightbox"}
        className="m-auto max-w-[95vw] max-h-[95vh] bg-transparent p-0 border-0 overflow-visible backdrop:bg-white/80 dark:backdrop:bg-black/80 backdrop:backdrop-blur-sm"
      >
        <div className="relative flex items-center justify-center">
          <button
            type="button"
            onClick={onClose}
            className="fixed top-4 right-4 text-black dark:text-white hover:text-gray-600 dark:hover:text-gray-300 transition-colors z-[60] focus-visible:outline-2 focus-visible:outline-offset-2"
            aria-label="Close lightbox"
          >
            <X size={32} />
          </button>
          {children}
        </div>
      </dialog>
    );
  }

  return (
    <dialog
      ref={dialogRef}
      {...closedByAttr}
      aria-labelledby={!hideHeader && title ? titleId : undefined}
      aria-label={hideHeader || !title ? (ariaLabel ?? title ?? "Dialog") : undefined}
      className={cn(
        "m-auto w-[calc(100%-2rem)] max-h-[90vh] p-0 bg-bg-light dark:bg-bg-dark text-brand-light dark:text-brand-dark border-2 border-gray-200 dark:border-neutral-800 rounded-lg shadow-xl overflow-hidden open:flex flex-col backdrop:bg-black/50",
        MAX_WIDTH_CLASSES[maxWidth],
        panelClassName,
      )}
    >
      {!hideHeader && (
        <div className="flex justify-between items-center p-4 border-b-2 border-gray-200 dark:border-neutral-800 shrink-0">
          {title && (
            <h1 id={titleId} className="text-lg font-semibold">
              {title}
            </h1>
          )}
          <button
            type="button"
            onClick={onClose}
            className="ml-auto text-brand-light dark:text-brand-dark hover:text-gray-500 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-gray-400 dark:focus-visible:ring-gray-600 rounded-full"
            aria-label="Close modal"
          >
            <X size={20} />
          </button>
        </div>
      )}

      <div className={cn("overflow-y-auto p-4 grow", contentClassName)}>
        {children}
      </div>

      {footer && (
        <div className="border-t-2 border-gray-200 dark:border-neutral-800 p-4 flex justify-end items-center shrink-0">
          {footer}
        </div>
      )}
    </dialog>
  );
};

export { Modal };
