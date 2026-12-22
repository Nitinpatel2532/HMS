import { useCallback } from 'react';
import { Button, Card, Col, Row } from 'react-bootstrap';
import { FaCalendarAlt, FaCalendarDay, FaCalendarPlus, FaHourglassHalf, FaUserMd, FaUsers } from 'react-icons/fa';
import { Link } from 'react-router-dom';
import { appointmentsApi, doctorsApi, patientsApi } from '../../api/endpoints';
import { ROLE_LABELS, ROLES } from '../../auth/roles';
import { useAuth } from '../../auth/useAuth';
import AppointmentsTable from '../../components/dashboard/AppointmentsTable';
import { EmptyState, ErrorState, PageHeader, StatCard } from '../../components/dashboard/common';
import PageLoader from '../../components/PageLoader';
import { todayISO } from '../../utils/format';
import useApi from '../../utils/useApi';
import useAppointmentActions from '../../utils/useAppointmentActions';
import usePageTitle from '../../utils/usePageTitle';
import { visitLinksFor } from '../../utils/visits';

const empty = Promise.resolve({ data: null });

// Overview for admin, receptionist and doctor. The API already limits doctors to their own visits.
export default function StaffOverviewPage() {
  const { user } = useAuth();
  usePageTitle(`${ROLE_LABELS[user.role]} dashboard`);
  const isDoctor = user.role === ROLES.DOCTOR;
  const isAdmin = user.role === ROLES.ADMIN;

  const request = useCallback(async () => {
    const [upcoming, patients, doctors] = await Promise.all([
      appointmentsApi.list({ scope: 'upcoming' }),
      isDoctor ? empty : patientsApi.list({ page: 1, page_size: 1 }),
      isAdmin ? doctorsApi.list() : empty,
    ]);
    return { data: { appointments: upcoming.data, patients: patients.data, doctors: doctors.data } };
  }, [isDoctor, isAdmin]);

  const { data, setData, loading, error, reload } = useApi(request);

  // Lets the status buttons update the appointment list inside `data`.
  const setAppointments = useCallback(
    (update) => setData((d) => ({ ...d, appointments: update(d.appointments) })),
    [setData],
  );
  const { changeStatus, busyId } = useAppointmentActions(setAppointments);

  const today = todayISO();
  const appointments = data?.appointments || [];
  const todays = appointments.filter((a) => a.date === today && a.status !== 'CANCELLED');
  const pending = appointments.filter((a) => a.status === 'BOOKED');
  const upcoming = appointments.filter((a) => a.date > today && a.status !== 'CANCELLED');

  return (
    <>
      <PageHeader
        title={`Good to see you, ${isDoctor ? 'Dr. ' : ''}${user.first_name || ROLE_LABELS[user.role]}`}
        subtitle={isDoctor ? 'Your patients for today.' : "Today's activity at Hopewell Hospital."}
        actions={
          !isDoctor && (
            <Button as={Link} to="/dashboard/book">
              <FaCalendarPlus className="me-2" />
              Book appointment
            </Button>
          )
        }
      />

      {loading ? (
        <PageLoader />
      ) : error ? (
        <ErrorState message={error} onRetry={reload} />
      ) : (
        <>
          <Row className="g-3 mb-4">
            <Col sm={6} xl={3}>
              <StatCard label="Today's appointments" value={todays.length} icon={FaCalendarDay} tone="success" />
            </Col>
            <Col sm={6} xl={3}>
              <StatCard label="Waiting for confirmation" value={pending.length} icon={FaHourglassHalf} tone="info" />
            </Col>
            <Col sm={6} xl={3}>
              <StatCard label="Upcoming (after today)" value={upcoming.length} icon={FaCalendarAlt} tone="secondary" />
            </Col>
            {!isDoctor && (
              <Col sm={6} xl={3}>
                {isAdmin ? (
                  <StatCard label="Active doctors" value={data.doctors.length} icon={FaUserMd} />
                ) : (
                  <StatCard label="Registered patients" value={data.patients.count} icon={FaUsers} />
                )}
              </Col>
            )}
          </Row>

          <Card className="panel mb-4">
            <Card.Header className="d-flex justify-content-between align-items-center">
              <span>Today's appointments</span>
              <Link to="/dashboard/appointments" className="small">
                View all
              </Link>
            </Card.Header>
            {todays.length ? (
              <AppointmentsTable
                appointments={todays}
                showPatient
                showDoctor={!isDoctor}
                onStatusChange={changeStatus}
                busyId={busyId}
                linkFor={(a) => visitLinksFor(user, a)}
              />
            ) : (
              <EmptyState icon={FaCalendarDay} title="No appointments today" />
            )}
          </Card>

          {pending.length > 0 && (
            <Card className="panel">
              <Card.Header>Waiting for confirmation</Card.Header>
              <AppointmentsTable
                appointments={pending}
                showPatient
                showDoctor={!isDoctor}
                onStatusChange={changeStatus}
                busyId={busyId}
                linkFor={(a) => visitLinksFor(user, a)}
              />
            </Card>
          )}
        </>
      )}
    </>
  );
}
