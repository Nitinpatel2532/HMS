import { consultationsApi } from '../api/endpoints';
import { ROLES } from '../auth/roles';
import { downloadFile } from './download';
import { todayISO } from './format';

/**
 * The link buttons for an appointment row: the visit page and, for reception/admin, the bill.
 */
export function visitLinksFor(user, appointment) {
  return [visitLinkFor(user, appointment), billLinkFor(user, appointment)].filter(Boolean);
}

/** Reception and admin bill confirmed or completed visits. */
export function billLinkFor(user, appointment) {
  if (user.role !== ROLES.ADMIN && user.role !== ROLES.RECEPTIONIST) return null;
  if (appointment.invoice) {
    const paid = appointment.invoice.status === 'PAID';
    return {
      to: `/dashboard/billing/${appointment.invoice.id}`,
      label: paid ? 'Paid bill' : 'Bill (unpaid)',
      variant: paid ? 'outline-success' : 'outline-warning',
    };
  }
  if (appointment.status !== 'CONFIRMED' && appointment.status !== 'COMPLETED') return null;
  return { to: `/dashboard/billing/new?appointment=${appointment.id}`, label: 'Create bill', variant: 'outline-dark' };
}

/**
 * The visit-page button to show for an appointment row, or null.
 * Doctors open today's and past visits to write notes; admins read notes;
 * patients see their prescription once the visit is completed.
 */
export function visitLinkFor(user, appointment) {
  const to = `/dashboard/visits/${appointment.id}`;
  const { status, has_consultation: hasNotes } = appointment;

  if (user.role === ROLES.DOCTOR) {
    if (status === 'CANCELLED' || appointment.date > todayISO()) return null;
    if (status === 'COMPLETED' || hasNotes) return { to, label: 'Open visit', variant: 'outline-primary' };
    return { to, label: 'Start visit', variant: 'primary' };
  }
  if (user.role === ROLES.ADMIN && hasNotes) return { to, label: 'View notes', variant: 'outline-secondary' };
  if (user.role === ROLES.PATIENT && status === 'COMPLETED' && hasNotes) {
    return { to, label: 'Prescription', variant: 'outline-primary' };
  }
  return null;
}

export function downloadPrescription(appointment) {
  return downloadFile(
    () => consultationsApi.prescriptionPdf(appointment.id),
    `prescription-${appointment.date}-${appointment.id}.pdf`,
    'Could not download the prescription.',
  );
}
