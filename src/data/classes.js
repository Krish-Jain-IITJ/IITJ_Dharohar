export const STORAGE_KEY = "iitj_dharohar_classes_v1";

export const CLASS_COLORS = [
  "#1967d2",
  "#e52592",
  "#1e8e3e",
  "#e8710a",
  "#129eaf",
  "#9334e6",
  "#5f6368",
  "#d93025"
];

const BANNER_DEFAULTS = {
  RAID: {
    banner: "/images/raid-banner.png",
    bannerPosition: "center",
    bannerOverlay: "none"
  },
  Gymkhana: {
    banner: "/images/gymkhana-concert.png",
    bannerPosition: "center 96%"
  },
  "Ignus Dharohar": {
    banner: "/images/ignus-2027-banner.jpg",
    bannerPosition: "center 30%",
    bannerOverlay:
      "linear-gradient(to bottom, rgba(0, 0, 0, 0.36) 0%, rgba(0, 0, 0, 0.06) 45%, rgba(0, 0, 0, 0.04) 100%)"
  },
  "Prometeo Dharohar": {
    banner: "/images/prometeo-2027-banner.jpg",
    bannerPosition: "center 36%",
    bannerOverlay: "none"
  },
  "TEDx Dharohar": {
    banner: "/images/tedx-iitj-banner.jpg",
    bannerPosition: "center 52%",
    bannerOverlay: "none"
  },
  "DevlUp Labs": {
    banner: "/images/devlup-banner.png",
    bannerPosition: "center",
    bannerOverlay: "none"
  },
  "SWC Dharohar": {
    banner: "/images/swc-banner.jpg",
    bannerPosition: "center",
    bannerOverlay: "none"
  },
  "Robotics Society":{
    banner:"/images/robotics-banner.jpg",
    bannerPosition: "center",
    bannerOverlay: "none"
  }
};

const LOGO_DEFAULTS = {
  "Ignus Dharohar": { logo: "/images/ignus-logo.jpg", avatarFit: "contain" },
  "Prometeo Dharohar": { logo: "/images/prometeo-logo.png", avatarFit: "contain" },
  "TEDx Dharohar": { logo: "/images/tedx-logo.png", avatarFit: "contain" },
  RAID: { logo: "/images/raid-logo.jpg", avatarFit: "cover" },
  "DevlUp Labs": { logo: "/images/devlup-logo.png", avatarFit: "cover" },
  "SWC Dharohar": { logo: "/images/swc-logo.jpg", avatarFit: "contain" },
  "Robotics Society": { logo: "/images/robotics-logo.png", avatarFit: "contain"}
};

export const UPDATE_DEFAULTS = {
  Gymkhana: [
    { id: "g1", text: "Inter-IIT Cultural contingent auditions open until Sunday", time: "2h ago" },
    { id: "g2", text: "Annual Gymkhana budget & club proposal window live", time: "5h ago" },
    { id: "g3", text: "Open-air amphitheatre soundcheck scheduled at 6:30 PM", time: "1d ago" },
    { id: "g4", text: "Student Senate general body meeting minutes published", time: "2d ago" }
  ],
  "Ignus Dharohar": [
    { id: "i1", text: "Pronite passes & early-bird registrations now open", time: "1h ago" },
    { id: "i2", text: "Aayaam & Nrityansh preliminary round rules released", time: "4h ago" },
    { id: "i3", text: "Isekai Shift theme merch pre-orders close Friday", time: "1d ago" },
    { id: "i4", text: "Hospitality & campus shuttle schedule updated", time: "3d ago" }
  ],
  "Prometeo Dharohar": [
    { id: "p1", text: "Robowars & Autonomous Drone arena specs published", time: "30m ago" },
    { id: "p2", text: "26–28 Feb keynote speaker lineup announced", time: "6h ago" },
    { id: "p3", text: "National Hackathon problem statements live on portal", time: "1d ago" },
    { id: "p4", text: "Hardware prototype submission deadline extended", time: "2d ago" }
  ],
  "TEDx Dharohar": [
    { id: "t1", text: "Speaker nominations & audition slots open for students", time: "3h ago" },
    { id: "t2", text: "Theme reveal & stage curation teaser released", time: "8h ago" },
    { id: "t3", text: "Volunteer core team interviews begin tomorrow", time: "1d ago" },
    { id: "t4", text: "Limited auditorium seating passes go live next week", time: "3d ago" }
  ],
  RAID: [
    { id: "r1", text: "AI & Cybersecurity CTF qualifier round starts Saturday", time: "1h ago" },
    { id: "r2", text: "LLM Safety & Red-Teaming workshop slides uploaded", time: "5h ago" },
    { id: "r3", text: "Weekly paper reading group: Friday 5 PM at LHB", time: "1d ago" },
    { id: "r4", text: "Project mentorship cohorts & GPU slots assigned", time: "2d ago" }
  ],
  "DevlUp Labs": [
    { id: "d1", text: "Winter of Code repo issues & mentor list published", time: "2h ago" },
    { id: "d2", text: "Full-Stack & Rust systems jam session this Thursday", time: "7h ago" },
    { id: "d3", text: "Campus ERP & Dharohar UI PR reviews in progress", time: "1d ago" },
    { id: "d4", text: "New contributor onboarding guide updated on GitHub", time: "3d ago" }
  ],
  "SWC Dharohar": [
    { id: "s1", text: "Hostel & mess feedback portal maintenance completed", time: "4h ago" },
    { id: "s2", text: "Peer wellness & academic support desk hours updated", time: "9h ago" },
    { id: "s3", text: "First-year orientation buddy sign-ups closing soon", time: "1d ago" },
    { id: "s4", text: "Campus grievance redressal tracker v2 deployed", time: "2d ago" }
  ],
  "Robotics Society": [
    { id: "rob1", text: "Robocon & autonomous rover build sprint kicks off this weekend", time: "1h ago" },
    { id: "rob2", text: "ROS 2 & Gazebo simulation bootcamp registration open", time: "4h ago" },
    { id: "rob3", text: "PCB fabrication & LiDAR module inventory restocked in lab", time: "1d ago" },
    { id: "rob4", text: "First-year line-follower bot mentorship slots announced", time: "2d ago" }
  ]
};

export function buildFallbackUpdates(title) {
  const name = (title || "Event").trim();
  return [
    { id: `${name}-1`, text: `${name} schedule and event timeline published`, time: "Just now" },
    { id: `${name}-2`, text: `Registrations & volunteer sign-ups open for ${name}`, time: "Today" },
    { id: `${name}-3`, text: `Check details for ${name} venue & coordinator contacts`, time: "Recent" }
  ];
}

export const classes = [
  {
    id: 1,
    title: "Gymkhana",
    section: "",
    owner: "",
    color: "#1967d2",
    ...BANNER_DEFAULTS.Gymkhana,
    updates: UPDATE_DEFAULTS.Gymkhana,
    logo: "",
    avatar: ""
  },
  {
    id: 2,
    title: "Ignus Dharohar",
    section: "",
    owner: "",
    color: "#e52592",
    ...BANNER_DEFAULTS["Ignus Dharohar"],
    updates: UPDATE_DEFAULTS["Ignus Dharohar"],
    logo: LOGO_DEFAULTS["Ignus Dharohar"].logo,
    avatar: LOGO_DEFAULTS["Ignus Dharohar"].logo,
    avatarFit: LOGO_DEFAULTS["Ignus Dharohar"].avatarFit
  },
  {
    id: 3,
    title: "Prometeo Dharohar",
    section: "",
    owner: "",
    color: "#1e8e3e",
    ...BANNER_DEFAULTS["Prometeo Dharohar"],
    updates: UPDATE_DEFAULTS["Prometeo Dharohar"],
    logo: LOGO_DEFAULTS["Prometeo Dharohar"].logo,
    avatar: LOGO_DEFAULTS["Prometeo Dharohar"].logo,
    avatarFit: LOGO_DEFAULTS["Prometeo Dharohar"].avatarFit
  },
  {
    id: 4,
    title: "TEDx Dharohar",
    section: "",
    owner: "",
    color: "#e8710a",
    ...BANNER_DEFAULTS["TEDx Dharohar"],
    updates: UPDATE_DEFAULTS["TEDx Dharohar"],
    logo: LOGO_DEFAULTS["TEDx Dharohar"].logo,
    avatar: LOGO_DEFAULTS["TEDx Dharohar"].logo,
    avatarFit: LOGO_DEFAULTS["TEDx Dharohar"].avatarFit
  },
  {
    id: 5,
    title: "RAID",
    section: "",
    owner: "",
    color: "#129eaf",
    ...BANNER_DEFAULTS.RAID,
    updates: UPDATE_DEFAULTS.RAID,
    logo: LOGO_DEFAULTS.RAID.logo,
    avatar: LOGO_DEFAULTS.RAID.logo,
    avatarFit: LOGO_DEFAULTS.RAID.avatarFit
  },
  {
    id: 6,
    title: "DevlUp Labs",
    section: "",
    owner: "",
    color: "#9334e6",
    ...BANNER_DEFAULTS["DevlUp Labs"],
    updates: UPDATE_DEFAULTS["DevlUp Labs"],
    logo: LOGO_DEFAULTS["DevlUp Labs"].logo,
    avatar: LOGO_DEFAULTS["DevlUp Labs"].logo,
    avatarFit: LOGO_DEFAULTS["DevlUp Labs"].avatarFit
  },
  {
    id: 7,
    title: "SWC Dharohar",
    section: "",
    owner: "",
    color: "#5f6368",
    ...BANNER_DEFAULTS["SWC Dharohar"],
    updates: UPDATE_DEFAULTS["SWC Dharohar"],
    logo: LOGO_DEFAULTS["SWC Dharohar"].logo,
    avatar: LOGO_DEFAULTS["SWC Dharohar"].logo,
    avatarFit: LOGO_DEFAULTS["SWC Dharohar"].avatarFit
  },
  {
    id: 8,
    title: "Robotics Society",
    section: "",
    owner: "",
    color: "#d93025",
    ...BANNER_DEFAULTS["Robotics Society"],
    updates: UPDATE_DEFAULTS["Robotics Society"],
    logo: LOGO_DEFAULTS["Robotics Society"].logo,
    avatar: LOGO_DEFAULTS["Robotics Society"].logo,
    avatarFit: LOGO_DEFAULTS["Robotics Society"].avatarFit
  }
];

function normalizeClassItem(item) {
  const rawTitle = typeof item.title === "string" ? item.title.trim() : "";
  const isLegacyAdmin = rawTitle === "Admin Dharohar";
  const title = isLegacyAdmin ? "Gymkhana" : item.title || "";
  const trimmedTitle = title.trim();
  const defaults = BANNER_DEFAULTS[trimmedTitle];

  let banner = item.banner || "";
  let bannerPosition = item.bannerPosition || "";
  let bannerOverlay = item.bannerOverlay;
  let itemMigrated = isLegacyAdmin;

  if (trimmedTitle === "Gymkhana" && banner === "/images/gymkhana-campus-banner.jpg") {
    banner = defaults.banner;
    bannerPosition = defaults.bannerPosition;
    itemMigrated = true;
  }

  if (defaults) {
    if (!banner) {
      banner = defaults.banner;
      itemMigrated = true;
    }
    if (banner === defaults.banner) {
      if (!bannerPosition && defaults.bannerPosition) {
        bannerPosition = defaults.bannerPosition;
        itemMigrated = true;
      }
      if (trimmedTitle === "Ignus Dharohar" && bannerPosition === "center 46%") {
        bannerPosition = defaults.bannerPosition;
        itemMigrated = true;
      }
      if (trimmedTitle === "TEDx Dharohar" && bannerPosition === "center 20%") {
        bannerPosition = defaults.bannerPosition;
        itemMigrated = true;
      }
      if (bannerOverlay === undefined && defaults.bannerOverlay !== undefined) {
        bannerOverlay = defaults.bannerOverlay;
        itemMigrated = true;
      }
    }
  }

  const logoDefault = LOGO_DEFAULTS[trimmedTitle];
  let logo = (item.logo ?? item.avatar ?? "").trim();
  let avatar = (item.avatar ?? item.logo ?? "").trim();
  let avatarFit = item.avatarFit || "";

  if (!logo && logoDefault) {
    logo = logoDefault.logo;
    avatar = logoDefault.logo;
    avatarFit = logoDefault.avatarFit;
    itemMigrated = true;
  } else if (!avatarFit && logoDefault && logo === logoDefault.logo) {
    avatarFit = logoDefault.avatarFit;
    itemMigrated = true;
  }

  let updates = Array.isArray(item.updates)
    ? item.updates
        .filter((u) => u && (typeof u === "string" || typeof u.text === "string"))
        .map((u, idx) =>
          typeof u === "string"
            ? { id: `${item.id}-u-${idx}`, text: u.trim(), time: "Update" }
            : {
                id: u.id || `${item.id}-u-${idx}`,
                text: String(u.text || "").trim(),
                time: u.time || "Update"
              }
        )
        .filter((u) => u.text.length > 0)
    : [];

  if (updates.length === 0) {
    updates = UPDATE_DEFAULTS[trimmedTitle] || buildFallbackUpdates(trimmedTitle);
    itemMigrated = true;
  }

  return {
    itemMigrated,
    item: {
      id: item.id,
      title,
      section: item.section || "",
      owner: item.owner || "",
      color: item.color || "#1967d2",
      banner,
      bannerPosition: bannerPosition || "center",
      ...(bannerOverlay !== undefined ? { bannerOverlay } : {}),
      updates,
      logo,
      avatar,
      ...(avatarFit ? { avatarFit } : {})
    }
  };
}

export function loadClasses() {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (raw === null) {
      saveClasses(classes);
      return classes;
    }

    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) {
      saveClasses(classes);
      return classes;
    }

    const seenIds = new Set();
    let seenGymkhana = false;
    let migrated = false;

    const normalized = [];
    for (const entry of parsed) {
      if (!entry || typeof entry !== "object") {
        migrated = true;
        continue;
      }

      const { item, itemMigrated } = normalizeClassItem(entry);
      if (itemMigrated) {
        migrated = true;
      }

      if (seenIds.has(item.id)) {
        migrated = true;
        continue;
      }

      if (item.title.trim() === "Gymkhana") {
        if (seenGymkhana) {
          migrated = true;
          continue;
        }
        seenGymkhana = true;
      }

      seenIds.add(item.id);
      normalized.push(item);
    }

    const roboticsSeedKey = "iitj_dharohar_seeded_robotics_v1";
    const hasRobotics = normalized.some(
      (entry) => entry.title.trim().toLowerCase() === "robotics society"
    );
    if (!hasRobotics && !window.localStorage.getItem(roboticsSeedKey)) {
      const roboticsDefault = classes.find(
        (entry) => entry.title === "Robotics Society"
      );
      if (roboticsDefault) {
        const nextId = seenIds.has(roboticsDefault.id)
          ? Date.now()
          : roboticsDefault.id;
        normalized.push({ ...roboticsDefault, id: nextId });
        seenIds.add(nextId);
        migrated = true;
      }
    }
    window.localStorage.setItem(roboticsSeedKey, "1");

    if (migrated) {
      saveClasses(normalized);
    }

    return normalized;
  } catch {
    return classes;
  }
}

const DEFAULT_BANNER_OVERLAY =
  "linear-gradient(to bottom, rgba(0, 0, 0, 0.45) 0%, rgba(0, 0, 0, 0.18) 55%, rgba(0, 0, 0, 0.36) 100%)";

export function getBannerStyle(classItem, showBannerImage = true) {
  if (!showBannerImage || !classItem.banner) {
    return { backgroundColor: classItem.color };
  }

  const overlay = classItem.bannerOverlay;
  const backgroundImage =
    overlay === "none"
      ? `url("${classItem.banner}")`
      : `${overlay || DEFAULT_BANNER_OVERLAY}, url("${classItem.banner}")`;

  const isRaidArtwork = classItem.banner === BANNER_DEFAULTS.RAID.banner;
  const isDevlupArtwork =
    classItem.banner === BANNER_DEFAULTS["DevlUp Labs"].banner;
  return {
    backgroundColor: isRaidArtwork
      ? "#020913"
      : isDevlupArtwork
      ? "#ffffff"
      : classItem.color,
    backgroundImage,
    backgroundSize: isRaidArtwork ? "auto 125%" : "cover",
    backgroundRepeat: "no-repeat",
    backgroundPosition: classItem.bannerPosition || "center"
  };
}

export function saveClasses(items) {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
  } catch {
    // Ignore storage quota or private-browsing write failures
  }
}
