import { useState } from 'react';
import { Button, Modal, Spinner, Table } from 'react-bootstrap';
import { Link } from 'react-router-dom';
import { STATUS } from '../../utils/constants';
import { formatDay, formatTime } from '../../utils/format';
import StatusBadge from './StatusBadge';

const ACTION_VARIANTS = {
  CONFIRMED: 'outline-primary',
  COMPLETED: 'success',
  CANCELLED: 'outline-danger',
};

/**
 * Appointments with status actions. `onStatusChange(appointment, status)` is called for the
 * buttons the backend allows (appointment.allowed_statuses). Cancelling asks for confirmation.
 * `linkFor(appointment)` returns link buttons ({ to, label, variant }, a list of them, or null),
 * e.g. the visit page and the bill.
 */
export default function AppointmentsTable({
  appointments,
  showPatient = false,
  showDoctor = true,
  onStatusChange,
  busyId,
  linkFor,
  className = '',
}) {
  const [toCancel, setToCancel] = useState(null);
  const statusesFor = (a) => (onStatusChange ? a.allowed_statuses || [] : []);
  const linksFor = (a) => [].concat(linkFor?.(a) || []);
  const hasActions = appointments.some((a) => statusesFor(a).length || linksFor(a).length);

  const handleAction = (appointment, status) => {
    if (status === 'CANCELLED') setToCancel(appointment);
    else onStatusChange(appointment, status);
  };

  return (
    <>
      <div className={`table-responsive ${className}`}>
        <Table hover className="data-table align-middle mb-0">
          <thead>
            <tr>
              <th>When</th>
              {showPatient && <th>Patient</th>}
              {showDoctor && <th>Doctor</th>}
              <th className="d-none d-md-table-cell">Department</th>
              <th>Status</th>
              {hasActions && <th className="text-end">Actions</th>}
            </tr>
          </thead>
          <tbody>
            {appointments.map((a) => {
              const links = linksFor(a);
              return (
                <tr key={a.id}>
                  <td className="text-nowrap">
                    <div className="fw-semibold">{formatDay(a.date)}</div>
                    <div className="text-muted small">
                      {formatTime(a.start_time)} – {formatTime(a.end_time)}
                    </div>
                  </td>
                  {showPatient && (
                    <td>
                      <div className="fw-semibold">{a.patient_name || a.patient_email}</div>
                      <div className="text-muted small">{a.patient_phone || a.patient_email}</div>
                    </td>
                  )}
                  {showDoctor && (
                    <td>
                      <div className="fw-semibold">Dr. {a.doctor_name}</div>
                      <div className="text-muted small d-md-none">{a.department_name}</div>
                    </td>
                  )}
                  <td className="d-none d-md-table-cell">
                    {a.department_name}
                    {a.reason && <div className="text-muted small text-truncate reason">{a.reason}</div>}
                  </td>
                  <td>
                    <StatusBadge status={a.status} />
                  </td>
                  {hasActions && (
                    <td className="text-end text-nowrap">
                      {busyId === a.id ? (
                        <Spinner size="sm" animation="border" />
                      ) : (
                        <div className="d-inline-flex gap-1 flex-wrap justify-content-end">
                          {links.map((link) => (
                            <Button key={link.to} as={Link} to={link.to} size="sm" variant={link.variant}>
                              {link.label}
                            </Button>
                          ))}
                          {statusesFor(a).map((status) => (
                            <Button
                              key={status}
                              size="sm"
                              variant={ACTION_VARIANTS[status]}
                              onClick={() => handleAction(a, status)}
                            >
                              {STATUS[status].action}
                            </Button>
                          ))}
                        </div>
                      )}
                    </td>
                  )}
                </tr>
              );
            })}
          </tbody>
        </Table>
      </div>

      <Modal show={Boolean(toCancel)} onHide={() => setToCancel(null)} centered>
        <Modal.Header closeButton>
          <Modal.Title>Cancel appointment?</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {toCancel && (
            <>
              {showPatient ? `${toCancel.patient_name}'s` : 'Your'} visit with{' '}
              <strong>Dr. {toCancel.doctor_name}</strong> on <strong>{formatDay(toCancel.date)}</strong> at{' '}
              <strong>{formatTime(toCancel.start_time)}</strong> will be cancelled and the slot freed.
            </>
          )}
        </Modal.Body>
        <Modal.Footer>
          <Button variant="outline-secondary" onClick={() => setToCancel(null)}>
            Keep it
          </Button>
          <Button
            variant="danger"
            onClick={() => {
              onStatusChange(toCancel, 'CANCELLED');
              setToCancel(null);
            }}
          >
            Cancel appointment
          </Button>
        </Modal.Footer>
      </Modal>
    </>
  );
}
