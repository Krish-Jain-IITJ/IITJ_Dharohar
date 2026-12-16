import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Login from "./pages/Login";
import { useCallback, useEffect, useRef, useState } from "react";
import Header from "./components/Header";
import ClassGrid from "./components/ClassGrid";
import ClassModal from "./components/ClassModal";
import ClassDetailsModal from "./components/ClassDetailsModal";
import ConfirmDialog from "./components/ConfirmDialog";
import { buildFallbackUpdates, loadClasses, saveClasses } from "./data/classes";
import MainUpdates from "./components/MainUpdates";
import FoundX from "./components/FoundX";
function Dashboard() {
  const [classList, setClassList] = useState(() => loadClasses());
  const [showWelcome, setShowWelcome] = useState(() => {
    try {
      return sessionStorage.getItem("dharohar.showWelcome") === "1";
    }
    catch {
      return false;
    }
  })
  const closeWelcome = useCallback(() => {
    try {
      sessionStorage.removeItem("dharohar.showWelcome");
    }
    catch {

    }
     setShowWelcome(false);
  }, []);
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [foundOpen, setFoundOpen] = useState(false);
  const [editingClass, setEditingClass] = useState(null);
  const [selectedClass, setSelectedClass] = useState(null);
  const [unenrollTarget, setUnenrollTarget] = useState(null);
  const [toastMessage, setToastMessage] = useState("");
  const toastTimerRef = useRef(null);

  const showToast = useCallback((message) => {
    setToastMessage(message);
    if (toastTimerRef.current) {
      window.clearTimeout(toastTimerRef.current);
    }
    toastTimerRef.current = window.setTimeout(() => {
      setToastMessage("");
    }, 3200);
  }, []);

  useEffect(() => {
    return () => {
      if (toastTimerRef.current) {
        window.clearTimeout(toastTimerRef.current);
      }
    };
  }, []);

  const updateAndPersistClasses = (updater) => {
    setClassList((prev) => {
      const next = typeof updater === "function" ? updater(prev) : updater;
      saveClasses(next);
      return next;
    });
  };

  const handleCreateClass = (formValues) => {
    const updates =
      formValues.updates && formValues.updates.length > 0
        ? formValues.updates
        : buildFallbackUpdates(formValues.title);

    const newClass = {
      id: Date.now(),
      title: formValues.title,
      section: formValues.section,
      owner: formValues.owner,
      color: formValues.color,
      banner: "",
      bannerPosition: "center",
      updates,
      logo: formValues.logo,
      avatar: formValues.logo
    };

    updateAndPersistClasses((prev) => [...prev, newClass]);
    setIsCreateModalOpen(false);
    showToast(`Created "${newClass.title}"`);
  };

  const handleEditClass = (formValues) => {
    if (!editingClass) return;

    updateAndPersistClasses((prev) =>
      prev.map((item) =>
        item.id === editingClass.id
          ? {
              ...item,
              title: formValues.title,
              section: formValues.section,
              owner: formValues.owner,
              color: formValues.color,
              updates:
                formValues.updates && formValues.updates.length > 0
                  ? formValues.updates
                  : item.updates || buildFallbackUpdates(formValues.title),
              logo: formValues.logo,
              avatar: formValues.logo
            }
          : item
      )
    );
    setEditingClass(null);
    showToast(`Updated "${formValues.title}"`);
  };

  const handleCopyLink = async (classItem) => {
    const url = `${window.location.origin}${window.location.pathname}#class-${classItem.id}`;

    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(url);
      } else {
        const tempInput = document.createElement("input");
        tempInput.value = url;
        document.body.appendChild(tempInput);
        tempInput.select();
        document.execCommand("copy");
        document.body.removeChild(tempInput);
      }
      showToast(`Link copied for "${classItem.title}"`);
    } catch {
      showToast(`Class link: ${url}`);
    }
  };

  const handleMoveClass = () => {
    showToast("Move is not available in this frontend-only version.");
  };

  const handleConfirmUnenroll = () => {
    if (!unenrollTarget) return;
    const removedTitle = unenrollTarget.title;
    updateAndPersistClasses((prev) =>
      prev.filter((item) => item.id !== unenrollTarget.id)
    );
    if (selectedClass && selectedClass.id === unenrollTarget.id) {
      setSelectedClass(null);
    }
    setUnenrollTarget(null);
    showToast(`Unenrolled from "${removedTitle}"`);
  };

  return (
    <div className="app-shell">
     <Header onOpenFoundX={() => setFoundOpen(true)} />

      <div className="app-body">
        <main className="main-content">
          <ClassGrid
            classes={classList}
            onSelectClass={setSelectedClass}
            onEditClass={setEditingClass}
            onCopyLink={handleCopyLink}
            onMoveClass={handleMoveClass}
            onRequestUnenroll={setUnenrollTarget}
          />
        </main>
      </div>
      {showWelcome && <MainUpdates onClose={closeWelcome} />}
      {foundOpen && <FoundX onClose={() => setFoundOpen(false)} />}
      {isCreateModalOpen && (
        <ClassModal
          mode="create"
          onClose={() => setIsCreateModalOpen(false)}
          onSubmit={handleCreateClass}
        />
      )}

      {editingClass && (
        <ClassModal
          mode="edit"
          initialData={editingClass}
          onClose={() => setEditingClass(null)}
          onSubmit={handleEditClass}
        />
      )}

      {selectedClass && (
        <ClassDetailsModal
          classItem={selectedClass}
          onClose={() => setSelectedClass(null)}
        />
      )}

      {unenrollTarget && (
        <ConfirmDialog
          title={`Unenroll from "${unenrollTarget.title}"?`}
          message="This will remove the class from your IITJ Dharohar dashboard."
          confirmLabel="Unenroll"
          onConfirm={handleConfirmUnenroll}
          onCancel={() => setUnenrollTarget(null)}
        />
      )}

      {toastMessage && (
        <div className="toast" role="status" aria-live="polite">
          {toastMessage}
        </div>
      )}
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Login />} />
        <Route path="/classes" element={<Dashboard />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
