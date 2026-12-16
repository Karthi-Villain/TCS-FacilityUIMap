export const CATEGORY_COLORS: Record<string, string> = {
  AGRICULTURE: "#15803d",
  "CHECK DAM": "#0369a1",
  COMMUNITY: "#9333ea",
  EDUCATION: "#1e3a8a",
  ELECTRICITY: "#ea580c",
  FOOD_SECURITY: "#ca8a04",
  GOVERNANCE: "#0b2545",
  HEALTH: "#dc2626",
  HOSTEL: "#7c3aed",
  MDR: "#64748b",
  ODR: "#475569",
  "OVER HEAD TANK": "#0891b2",
  POLICE_STATION: "#be123c",
  RECREATION: "#16a34a",
  RELIGIOUS: "#d97706",
  SEWERAGE: "#52525b",
  STORM_WATER_DRAIN: "#0f766e",
  "SURFACE SOURCE": "#2563eb",
  VR: "#334155",
  WATER_INFRASTRUCTURE: "#0284c7",
  WATER_RESOURCE: "#0284c7",
  WATER_SUPPLY: "#0ea5e9",
  WELFARE: "#d97706",
  OTHER: "#64748b",
};

export function getCategoryColor(category?: string | null): string {
  if (!category) return CATEGORY_COLORS.OTHER;
  return CATEGORY_COLORS[category.toUpperCase()] ?? CATEGORY_COLORS[category] ?? CATEGORY_COLORS.OTHER;
}
