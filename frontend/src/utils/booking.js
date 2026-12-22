import { ROLES } from '../auth/roles';

// Where "Book" goes for this user (optionally with a doctor chosen).
export function bookPathFor(user, doctorId) {
  const query = doctorId ? `?doctor=${doctorId}` : '';
  if (user && (user.role === ROLES.ADMIN || user.role === ROLES.RECEPTIONIST)) return `/dashboard/book${query}`;
  return `/dashboard/patient/book${query}`;
}
