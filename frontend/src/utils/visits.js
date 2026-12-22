import toast from 'react-hot-toast';
import { consultationsApi } from '../api/endpoints';
import { ROLES } from '../auth/roles';
import { getErrorMessage } from './errors';
import { todayISO } from './format';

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

export async function downloadPrescription(appointment) {
  try {
    const { data } = await consultationsApi.prescriptionPdf(appointment.id);
    const url = URL.createObjectURL(new Blob([data], { type: 'application/pdf' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = `prescription-${appointment.date}-${appointment.id}.pdf`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  } catch (err) {
    // Blob error bodies need decoding before we can show the server's message.
    let message = getErrorMessage(err, 'Could not download the prescription.');
    if (err?.response?.data instanceof Blob) {
      try {
        message = JSON.parse(await err.response.data.text()).detail || message;
      } catch {
        // keep the generic message
      }
    }
    toast.error(message);
  }
}
