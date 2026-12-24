import { useEffect, useRef } from "react";

export function FormField({
  id,
  label,
  as: Element = "input",
  className = "",
  children,
  ...props
}) {
  return (
    <label className="ui-field" htmlFor={id}>
      <span className="ui-field__label">{label}</span>
      <Element
        id={id}
        className={`ui-field__control ${className}`.trim()}
        {...props}
      >
        {children}
      </Element>
    </label>
  );
}

export function ConfirmDialog({
  title,
  message,
  confirmLabel = "Confirm",
  onCancel,
  onConfirm,
}) {
  const cancelRef = useRef(null);
  const dialogRef = useRef(null);

  useEffect(() => {
    cancelRef.current?.focus();
    const handleKeyDown = (event) => {
      if (event.key === "Escape") {
        onCancel();
      } else if (event.key === "Tab") {
        const focusable = dialogRef.current?.querySelectorAll(
          'button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
        );
        if (!focusable?.length) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [onCancel]);

  return (
    <div className="ui-dialog-backdrop">
      <section
        ref={dialogRef}
        aria-labelledby="confirm-dialog-title"
        aria-describedby="confirm-dialog-message"
        aria-modal="true"
        className="ui-dialog"
        role="alertdialog"
      >
        <h2 id="confirm-dialog-title">{title}</h2>
        <p id="confirm-dialog-message">{message}</p>
        <div className="ui-dialog__actions">
          <button
            ref={cancelRef}
            className="ui-button ui-button--secondary"
            onClick={onCancel}
            type="button"
          >
            Cancel
          </button>
          <button
            className="ui-button ui-button--danger"
            onClick={onConfirm}
            type="button"
          >
            {confirmLabel}
          </button>
        </div>
      </section>
    </div>
  );
}
