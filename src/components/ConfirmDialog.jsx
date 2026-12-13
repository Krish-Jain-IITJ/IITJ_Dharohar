import { useEffect } from "react";
import { MdClose } from "react-icons/md";

function ConfirmDialog({ title, message, confirmLabel, onConfirm, onCancel }) {
  useEffect(() => {
    const handleKeyDown = (event) => {
      if (event.key === "Escape") {
        onCancel();
      }
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [onCancel]);

  return (
    <div
      className="modal-backdrop"
      onClick={onCancel}
      role="alertdialog"
      aria-modal="true"
      aria-labelledby="confirm-dialog-title"
    >
      <div className="modal modal--compact" onClick={(e) => e.stopPropagation()}>
        <div className="modal__header">
          <h2 id="confirm-dialog-title" className="modal__title">
            {title}
          </h2>
          <button
            type="button"
            className="modal__close-btn"
            onClick={onCancel}
            aria-label="Close dialog"
          >
            <MdClose size={22} />
          </button>
        </div>

        <p className="confirm-dialog__message">{message}</p>

        <div className="modal__actions">
          <button type="button" className="btn btn--text" onClick={onCancel}>
            Cancel
          </button>
          <button
            type="button"
            className="btn btn--danger"
            onClick={onConfirm}
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}

export default ConfirmDialog;
