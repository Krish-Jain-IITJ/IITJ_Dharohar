import { MdOutlineHome, MdOutlineSettings } from "react-icons/md";

function Sidebar({ isOpen, activeNav, onSelectNav, onCloseMobile }) {
  const handleItemClick = (navId) => {
    onSelectNav(navId);
    onCloseMobile();
  };

  return (
    <>
      {isOpen && (
        <div
          className="sidebar-backdrop"
          onClick={onCloseMobile}
          aria-hidden="true"
        />
      )}

      <aside
        className={`sidebar ${isOpen ? "sidebar--open" : "sidebar--collapsed"}`}
        aria-label="Main navigation"
      >
        <nav className="sidebar__nav">
          <button
            type="button"
            className={`sidebar__item ${
              activeNav === "home" ? "sidebar__item--active" : ""
            }`}
            onClick={() => handleItemClick("home")}
          >
            <MdOutlineHome className="sidebar__icon" size={20} />
            <span className="sidebar__label">Home</span>
          </button>

          <button
            type="button"
            className={`sidebar__item ${
              activeNav === "settings" ? "sidebar__item--active" : ""
            }`}
            onClick={() => handleItemClick("settings")}
          >
            <MdOutlineSettings className="sidebar__icon" size={20} />
            <span className="sidebar__label">Settings</span>
          </button>
        </nav>
      </aside>
    </>
  );
}

export default Sidebar;
