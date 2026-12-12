// Text limits shared by forms. They must match backend/app/schemas.py.
// Lengths are counted after removing spaces at the start and end, exactly
// as the backend counts them, so the form and the server always agree.
export const SUPPORT_LIMITS = {
  subject: { min: 3, max: 150, label: "Subject" },
  message: { min: 10, max: 2000, label: "Message" },
};

export function cleanSupportText(field, value) {
  const text = value.trim();
  return field === "message" ? text.replace(/\n{3,}/g, "\n\n") : text;
}

// Returns an error sentence, or "" when the value is valid.
export function lengthError(field, value, limits = SUPPORT_LIMITS) {
  const { min, max, label } = limits[field];
  const length = cleanSupportText(field, value).length;
  if (length < min || length > max) {
    return `${label} must be ${min}–${max} characters (you entered ${length}).`;
  }
  return "";
}
