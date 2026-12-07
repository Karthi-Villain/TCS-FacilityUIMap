export const CATEGORY_COLORS: Record<string, string> = {
  EDUCATION: "#1e3a8a",
  HEALTH: "#dc2626",
  WATER_RESOURCE: "#0284c7",
  AGRICULTURE: "#15803d",
  WELFARE: "#d97706",
  ROADS_AND_TRANSPORT: "#475569",
  STORM_WATER_DRAIN: "#0f766e",
  PUBLIC_SAFETY: "#7c3aed",
  ENERGY: "#ea580c",
  OTHER: "#64748b",
};

export function getCategoryColor(category?: string | null): string {
  if (!category) return CATEGORY_COLORS.OTHER;
  return CATEGORY_COLORS[category.toUpperCase()] ?? CATEGORY_COLORS.OTHER;
}
