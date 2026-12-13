import { useEffect, useRef, useState } from "react";
import { MdCheck, MdClose } from "react-icons/md";
import { CLASS_COLORS } from "../data/classes";

function ClassModal({ mode, initialData, onClose, onSubmit }) {
  const isEdit = mode === "edit";
  const [title, setTitle] = useState(initialData?.title || "");
  const [section, setSection] = useState(initialData?.section || "");
  const [owner, setOwner] = useState(initialData?.owner || "");
  const [color, setColor] = useState(initialData?.color || CLASS_COLORS[0]);
  const [logo, setLogo] = useState(
    initialData?.logo || initialData?.avatar || ""
  );
  const [updatesText, setUpdatesText] = useState(() =>
    Array.isArray(initialData?.updates)
      ? initialData.updates.map((u) => u.text).join("\n")
      : ""
  );
  const [error, setError] = useState("");
  const inputRef = useRef(null);

  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  useEffect(() => {
    const handleKeyDown = (event) => {
      if (event.key === "Escape") {
        onClose();
      }
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [onClose]);

  const handleSubmit = (event) => {
    event.preventDefault();
    const trimmedTitle = title.trim();
    if (!trimmedTitle) {
      setError("Class name is required.");
      inputRef.current?.focus();
      return;
    }

    const parsedUpdates = updatesText
      .split("\n")
      .map((line) => line.trim())
      .filter(Boolean)
      .map((text, index) => {
        const existing = initialData?.updates?.[index];
        return {
          id: existing?.id || `${Date.now()}-${index}`,
          text,
          time: existing?.time || "Latest"
        };
      });

    onSubmit({
      title: trimmedTitle,
      section: section.trim(),
      owner: owner.trim(),
      color,
      logo: logo.trim(),
      updates: parsedUpdates
    });
  };

  return (
    <div
      className="modal-backdrop"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-labelledby="class-modal-title"
    >
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal__header">
          <h2 id="class-modal-title" className="modal__title">
            {isEdit ? "Edit Class" : "Create a Class"}
          </h2>
          <button
            type="button"
            className="modal__close-btn"
            onClick={onClose}
            aria-label="Close modal"
          >
            <MdClose size={22} />
          </button>
        </div>

        <form className="modal__form" onSubmit={handleSubmit} noValidate>
          <div className="form-field">
            <label htmlFor="class-name-input" className="form-field__label">
              Class name <span className="form-field__required">*</span>
            </label>
            <input
              ref={inputRef}
              id="class-name-input"
              type="text"
              className={`form-field__input ${
                error ? "form-field__input--error" : ""
              }`}
              value={title}
              onChange={(e) => {
                setTitle(e.target.value);
                if (error) setError("");
              }}
              placeholder="Enter class name"
              required
            />
            {error && <p className="form-field__error">{error}</p>}
          </div>

          <div className="form-field">
            <label htmlFor="class-section-input" className="form-field__label">
              Section
            </label>
            <input
              id="class-section-input"
              type="text"
              className="form-field__input"
              value={section}
              onChange={(e) => setSection(e.target.value)}
              placeholder="Optional section"
            />
          </div>

          <div className="form-field">
            <label htmlFor="class-owner-input" className="form-field__label">
              Owner / instructor
            </label>
            <input
              id="class-owner-input"
              type="text"
              className="form-field__input"
              value={owner}
              onChange={(e) => setOwner(e.target.value)}
              placeholder="Optional owner or coordinator"
            />
          </div>

          <div className="form-field">
            <span className="form-field__label">Card colour</span>
            <div className="color-picker">
              {CLASS_COLORS.map((swatch) => {
                const isSelected =
                  color.toLowerCase() === swatch.toLowerCase();
                return (
                  <button
                    key={swatch}
                    type="button"
                    className={`color-swatch ${
                      isSelected ? "color-swatch--selected" : ""
                    }`}
                    style={{ backgroundColor: swatch }}
                    onClick={() => setColor(swatch)}
                    aria-label={`Select colour ${swatch}`}
                    aria-pressed={isSelected}
                  >
                    {isSelected && <MdCheck size={18} color="#ffffff" />}
                  </button>
                );
              })}

              <label
                className="color-custom"
                title="Custom colour"
                aria-label="Custom card colour"
              >
                <input
                  type="color"
                  value={color}
                  onChange={(e) => setColor(e.target.value)}
                  className="color-custom__input"
                />
                <span className="color-custom__text">{color}</span>
              </label>
            </div>
          </div>

          <div className="form-field">
            <label htmlFor="class-logo-input" className="form-field__label">
              Logo path
            </label>
            <input
              id="class-logo-input"
              type="text"
              className="form-field__input"
              value={logo}
              onChange={(e) => setLogo(e.target.value)}
              placeholder="/images/iitj-dharohar-logo-cropped.jpg"
            />
          </div>

          <div className="form-field">
            <label htmlFor="class-updates-input" className="form-field__label">
              Latest updates (one per line)
            </label>
            <textarea
              id="class-updates-input"
              rows={3}
              className="form-field__input form-field__textarea"
              value={updatesText}
              onChange={(e) => setUpdatesText(e.target.value)}
              placeholder="Enter event updates, one per line"
            />
          </div>

          <div className="modal__actions">
            <button
              type="button"
              className="btn btn--text"
              onClick={onClose}
            >
              Cancel
            </button>
            <button type="submit" className="btn btn--primary">
              {isEdit ? "Save changes" : "Create class"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default ClassModal;
