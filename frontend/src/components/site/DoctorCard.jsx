import { Button } from 'react-bootstrap';
import { FaCalendarAlt } from 'react-icons/fa';
import { Link } from 'react-router-dom';
import { ROLES } from '../../auth/roles';
import { useAuth } from '../../auth/useAuth';
import { bookPathFor } from '../../utils/booking';
import { formatMoney } from '../../utils/format';
import { summarizeDays } from '../../utils/schedule';

const initials = (name) =>
  name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0])
    .join('')
    .toUpperCase();

export default function DoctorCard({ doctor }) {
  const { user } = useAuth();
  const days = summarizeDays(doctor.availability || []);
  const canBook = !user || [ROLES.PATIENT, ROLES.ADMIN, ROLES.RECEPTIONIST].includes(user.role);

  return (
    <article className="doctor-card">
      <div className="doctor-card-head">
        <div className="doctor-avatar" aria-hidden="true">
          {initials(doctor.name)}
        </div>
        <div className="min-w-0">
          <h3 className="h6 mb-0 text-truncate">Dr. {doctor.name}</h3>
          <div className="doctor-dept">{doctor.department?.name}</div>
        </div>
      </div>
      <dl className="doctor-facts">
        {doctor.qualification && (
          <>
            <dt>Qualification</dt>
            <dd>{doctor.qualification}</dd>
          </>
        )}
        <dt>Experience</dt>
        <dd>{doctor.experience_years ? `${doctor.experience_years} years` : '—'}</dd>
        <dt>Consultation</dt>
        <dd>{formatMoney(doctor.consultation_fee)}</dd>
        <dt>OPD days</dt>
        <dd>{days || 'Not set'}</dd>
      </dl>
      {canBook && (
        <Button as={Link} to={bookPathFor(user, doctor.id)} variant="outline-primary" size="sm" className="w-100 mt-auto">
          <FaCalendarAlt className="me-2" />
          Book with Dr. {doctor.last_name || doctor.name.split(' ').pop()}
        </Button>
      )}
    </article>
  );
}
