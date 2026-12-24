export const ORGANIZATION_TYPES = [
  {
    value: "INDIVIDUAL",
    label: "Individual / Personal Brand",
    description: "Solo creators, influencers, and independent publishers.",
  },
  {
    value: "MARKETING_AGENCY",
    label: "Marketing Agency",
    description: "Agencies and multi-member brand marketing teams.",
  },
  {
    value: "BUSINESS_COMPANY",
    label: "Business / Company",
    description: "Companies managing brand communications and approvals.",
  },
  {
    value: "OTHER",
    label: "Other",
    description: "Nonprofits, communities, or other organization structures.",
  },
];

export const ORGANIZATION_TYPE_VALUES = [
  "INDIVIDUAL",
  "MARKETING_AGENCY",
  "BUSINESS_COMPANY",
  "OTHER",
];

export const MEMBER_CLASSIFICATIONS = [
  { value: "", label: "No specific classification" },
  { value: "CONTENT_CREATOR", label: "Content Creator" },
  { value: "MARKETING_TEAM", label: "Marketing Team" },
  { value: "BUSINESS_USER", label: "Business User" },
];

export const ROLE_LABELS = {
  OWNER: "Owner",
  ADMIN: "Admin",
  MEMBER: "Member",
};

export const ORGANIZATION_TYPE_LABELS = {
  INDIVIDUAL: "Individual / Personal Brand",
  MARKETING_AGENCY: "Marketing Agency",
  BUSINESS_COMPANY: "Business / Company",
  OTHER: "Other",
};

export const MEMBER_CLASSIFICATION_LABELS = {
  CONTENT_CREATOR: "Content Creator",
  MARKETING_TEAM: "Marketing Team",
  BUSINESS_USER: "Business User",
};

const BASE_TIMEZONES = [
  "UTC",
  "America/New_York",
  "America/Chicago",
  "America/Denver",
  "America/Los_Angeles",
  "Europe/London",
  "Europe/Berlin",
  "Europe/Paris",
  "Asia/Kolkata",
  "Asia/Singapore",
  "Asia/Tokyo",
  "Australia/Sydney",
];

export function validateLogoFile(file) {
  if (!file) return null;
  const allowed = new Set(["image/png", "image/jpeg", "image/webp"]);
  if (!allowed.has(file.type)) {
    return "Unsupported file format. Please select a PNG, JPG, JPEG, or WebP image.";
  }
  if (file.size > 2 * 1024 * 1024) {
    return "Logo file size must not exceed 2 MB.";
  }
  return null;
}

export function getDefaultTimezone() {
  try {
    const detected = Intl.DateTimeFormat().resolvedOptions().timeZone;
    return detected || "UTC";
  } catch {
    return "UTC";
  }
}

export function getTimezoneOptions() {
  const detected = getDefaultTimezone();
  if (BASE_TIMEZONES.includes(detected)) {
    return BASE_TIMEZONES;
  }
  return [detected, ...BASE_TIMEZONES];
}
