import { useState } from 'react';
import toast from 'react-hot-toast';
import { appointmentsApi } from '../api/endpoints';
import { STATUS } from './constants';
import { getErrorMessage } from './errors';

const DONE_MESSAGES = {
  CONFIRMED: 'Appointment confirmed.',
  COMPLETED: 'Visit marked as completed.',
  CANCELLED: 'Appointment cancelled.',
};

// Changes an appointment's status and swaps the updated row into a list held by useApi.
export default function useAppointmentActions(setList) {
  const [busyId, setBusyId] = useState(null);

  const changeStatus = async (appointment, status) => {
    setBusyId(appointment.id);
    try {
      const { data } = await appointmentsApi.setStatus(appointment.id, status);
      setList((list) => list.map((a) => (a.id === data.id ? data : a)));
      toast.success(DONE_MESSAGES[status] || `Marked as ${STATUS[status]?.label}.`);
    } catch (err) {
      toast.error(getErrorMessage(err, 'Could not update the appointment.'));
    } finally {
      setBusyId(null);
    }
  };

  return { changeStatus, busyId };
}
