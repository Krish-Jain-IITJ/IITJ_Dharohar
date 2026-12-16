import { useEffect, useState } from "react";
import { MdMoreVert, MdOutlineOpenInNew } from "react-icons/md";
import { buildFallbackUpdates, getBannerStyle } from "../data/classes";
import useClubUpdates from "./useClubUpdates"; 

const MENU_ITEMS = [
  { id: "move", label: "Move" },
  { id: "copy", label: "Copy link" },
  { id: "edit", label: "Edit" },
  { id: "unenroll", label: "Unenroll" }
];

function ClassCard({
  classItem,
  isMenuOpen,
  onToggleMenu,
  onCloseMenu,
  onSelectClass,
  onEditClass,
  onCopyLink,
  onMoveClass,
  onRequestUnenroll
}) {
  const [bannerLoaded, setBannerLoaded] = useState(false);
  const [bannerError, setBannerError] = useState(false);
  const [avatarError, setAvatarError] = useState(false);

  const hasBannerPath = Boolean(classItem.banner && classItem.banner.trim());
  const showBannerImage = hasBannerPath && bannerLoaded && !bannerError;
  const avatarSrc = (classItem.logo || classItem.avatar || "").trim();
  const hasAvatarPath = Boolean(avatarSrc);
  const showAvatarImage = hasAvatarPath && !avatarError;
  const initial = (classItem.title || "?").trim().charAt(0).toUpperCase();

  const live = useClubUpdates(classItem.title);
  const updates =
    live ||
    (Array.isArray(classItem.updates) && classItem.updates.length > 0
      ? classItem.updates
      : buildFallbackUpdates(classItem.title));

  const canRoll = updates.length > 1;
  const rollingItems = canRoll ? [...updates, ...updates] : updates;
  const rollDurationSec = Math.max(updates.length * 6, 20);

  useEffect(() => {
    setBannerLoaded(false);
    setBannerError(false);
  }, [classItem.banner]);

  useEffect(() => {
    setAvatarError(false);
  }, [avatarSrc]);

  const bannerStyle = getBannerStyle(classItem, showBannerImage);

  const handleMenuAction = (actionId) => {
    onCloseMenu();
    if (actionId === "edit") {
      onEditClass(classItem);
    } else if (actionId === "copy") {
      onCopyLink(classItem);
    } else if (actionId === "move") {
      onMoveClass(classItem);
    } else if (actionId === "unenroll") {
      onRequestUnenroll(classItem);
    }
  };

  return (
    <article
      className="class-card class-card--interactive"
      onClick={() => onSelectClass(classItem)}
    >
      {hasBannerPath && !bannerError && (
        <img
          src={classItem.banner}
          alt=""
          className="class-card__preload"
          onLoad={() => setBannerLoaded(true)}
          onError={() => setBannerError(true)}
        />
      )}

      <div className="class-card__banner" style={bannerStyle}>
        <div className="class-card__banner-header">
          <div className="class-card__heading">
            {classItem.owner && (
              <div className="class-card__owner" title={classItem.owner}>
                {classItem.owner}
              </div>
            )}
          </div>

          <div
            className="class-card__menu-wrap"
            onClick={(e) => e.stopPropagation()}
          >
            <button
              type="button"
              className="class-card__menu-btn"
              onClick={onToggleMenu}
              aria-label={`More options for ${classItem.title}`}
              aria-haspopup="menu"
              aria-expanded={isMenuOpen}
            >
              <MdMoreVert size={20} />
            </button>

            {isMenuOpen && (
              <ul className="class-card__dropdown" role="menu">
                {MENU_ITEMS.map((item) => (
                  <li key={item.id} role="none">
                    <button
                      type="button"
                      className="class-card__dropdown-item"
                      role="menuitem"
                      onClick={() => handleMenuAction(item.id)}
                    >
                      {item.label}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>

      <div
        className="class-card__avatar"
        style={{ backgroundColor: showAvatarImage ? "#ffffff" : classItem.color }}
      >
        {showAvatarImage ? (
          <img
            src={avatarSrc}
            alt={classItem.title}
            className={`class-card__avatar-img ${
              classItem.avatarFit === "contain"
                ? "class-card__avatar-img--contain"
                : ""
            }`}
            onError={() => setAvatarError(true)}
          />
        ) : (
          <span className="class-card__avatar-letter" aria-hidden="true">
            {initial}
          </span>
        )}
      </div>

      <div className="class-card__body">
        <div className="class-card__updates-header">
          <span className="class-card__updates-heading">
            <span
              className="class-card__live-dot"
              style={{ backgroundColor: classItem.color }}
              aria-hidden="true"
            />
            LATEST UPDATES
          </span>
          <span className="class-card__updates-count">
            {updates.length} updates
          </span>
        </div>

        <div className="class-card__updates-viewport">
          <ul
            className={`class-card__updates-track ${
              canRoll ? "class-card__updates-track--rolling" : ""
            }`}
            style={
              canRoll
                ? { animationDuration: `${rollDurationSec}s` }
                : undefined
            }
          >
            {rollingItems.map((update, index) => (
              <li
                key={`${update.id}-${index}`}
                className="class-card__update-item"
              >
                <span
                  className="class-card__update-bullet"
                  style={{ backgroundColor: classItem.color }}
                  aria-hidden="true"
                />
                <div className="class-card__update-content">
                  <p className="class-card__update-text" title={update.text}>
                    {update.text}
                  </p>
                  {update.time && (
                    <span className="class-card__update-time">{update.time}</span>
                  )}
                </div>
              </li>
            ))}
          </ul>
        </div>
      </div>

      <footer className="class-card__footer">
        <div className="class-card__footer-info">
          <a
            href={`#class-${classItem.id}`}
            className="class-card__footer-title"
            onClick={(e) => {
              e.preventDefault();
              e.stopPropagation();
              onSelectClass(classItem);
            }}
            title={classItem.title}
          >
            {classItem.title}
          </a>
          {classItem.section && (
            <span className="class-card__footer-section" title={classItem.section}>
              {classItem.section}
            </span>
          )}
        </div>

        <button
          type="button"
          className="class-card__footer-btn"
          onClick={(e) => {
            e.stopPropagation();
            onSelectClass(classItem);
          }}
          aria-label={`View updates and details for ${classItem.title}`}
          title="View all updates"
        >
          <MdOutlineOpenInNew size={18} />
        </button>
      </footer>
    </article>
  );
}

export default ClassCard;
