import { useEffect, useState } from "react";
import ClassCard from "./ClassCard";

function ClassGrid({
  classes,
  onSelectClass,
  onEditClass,
  onCopyLink,
  onMoveClass,
  onRequestUnenroll
}) {
  const [openMenuId, setOpenMenuId] = useState(null);

  useEffect(() => {
    const handleOutsidePointer = (event) => {
      if (
        openMenuId !== null &&
        !event.target.closest(".class-card__menu-wrap")
      ) {
        setOpenMenuId(null);
      }
    };

    const handleEscape = (event) => {
      if (event.key === "Escape") {
        setOpenMenuId(null);
      }
    };

    document.addEventListener("pointerdown", handleOutsidePointer);
    document.addEventListener("keydown", handleEscape);

    return () => {
      document.removeEventListener("pointerdown", handleOutsidePointer);
      document.removeEventListener("keydown", handleEscape);
    };
  }, [openMenuId]);

  if (classes.length === 0) {
    return (
      <section className="class-grid-empty" aria-label="Classes">
        <p className="class-grid-empty__text">
          No classes on your dashboard. Click the + button in the top bar to
          create a class.
        </p>
      </section>
    );
  }

  return (
    <section className="class-grid" aria-label="Classes">
      {classes.map((classItem) => (
        <ClassCard
          key={classItem.id}
          classItem={classItem}
          isMenuOpen={openMenuId === classItem.id}
          onToggleMenu={() =>
            setOpenMenuId((prev) =>
              prev === classItem.id ? null : classItem.id
            )
          }
          onCloseMenu={() => setOpenMenuId(null)}
          onSelectClass={onSelectClass}
          onEditClass={onEditClass}
          onCopyLink={onCopyLink}
          onMoveClass={onMoveClass}
          onRequestUnenroll={onRequestUnenroll}
        />
      ))}
    </section>
  );
}

export default ClassGrid;
