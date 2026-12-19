export const FEATURES = ["rainfall_mm", "displacement_mm", "displacement_rate", "crack_width_mm", "crack_change_mm",
  "slope_angle_deg", "rock_strength_mpa", "fracture_density", "soil_moisture", "previous_incidents"];
export const FEATURES_ONLY = (r) => Object.fromEntries(FEATURES.map((k) => [k, r[k]]));
