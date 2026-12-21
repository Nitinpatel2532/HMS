import { Badge, Table } from 'react-bootstrap';
import { formatDate, todayISO } from '../../utils/format';

function WhenBadge({ date }) {
  const today = todayISO();
  if (date === today) return <Badge bg="success">Today</Badge>;
  if (date > today) return <Badge bg="info">Upcoming</Badge>;
  return <Badge bg="secondary">Past</Badge>;
}

export default function AppointmentsTable({ appointments, showPatient = false }) {
  return (
    <div className="table-responsive">
      <Table hover className="data-table align-middle mb-0">
        <thead>
          <tr>
            <th>Date</th>
            {showPatient && <th>Patient</th>}
            <th>Department</th>
            <th>Blood group</th>
            <th className="d-none d-md-table-cell">Address</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {appointments.map((a) => (
            <tr key={a.id}>
              <td className="text-nowrap fw-semibold">{formatDate(a.date)}</td>
              {showPatient && (
                <td>
                  <div className="fw-semibold">{a.patient_name || '—'}</div>
                  <div className="text-muted small">{a.patient_email}</div>
                </td>
              )}
              <td>{a.department}</td>
              <td>{a.blood_group}</td>
              <td className="d-none d-md-table-cell text-muted small">{a.address}</td>
              <td>
                <WhenBadge date={a.date} />
              </td>
            </tr>
          ))}
        </tbody>
      </Table>
    </div>
  );
}
