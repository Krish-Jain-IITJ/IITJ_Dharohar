import { MdAdd, MdApps } from "react-icons/md";

function Header({ onOpenCreateModal }) {
  return (
    <header className="header">
      <div className="header__left">
        <a
          href="#home"
          className="header__brand"
          onClick={(e) => e.preventDefault()}
        >
          <img
            src="/images/iitj-dharohar-logo-v2.jpg"
            alt="IITJ Dharohar"
            className="header__logo-img"
          />
          <span className="header__title">IITJ Dharohar</span>
        </a>
      </div>

      <div className="header__right">
        <button
          type="button"
          className="icon-btn"
          onClick={onOpenCreateModal}
          aria-label="Create a Class"
          title="Create a Class"
        >
          <MdAdd size={24} />
        </button>

        <button
          type="button"
          className="icon-btn"
          aria-label="Applications"
          title="Applications"
        >
          <MdApps size={24} />
        </button>

        <button
          type="button"
          className="header__avatar-btn"
          aria-label="Account"
          title="Account"
        >
          <span className="header__avatar" aria-hidden="true">
            D
          </span>
        </button>
      </div>
    </header>
  );
}

export default Header;
