import { useCallback } from 'react';
import { Card, Col, Row } from 'react-bootstrap';
import { FaCalendarAlt, FaCalendarCheck, FaCalendarDay, FaUsers } from 'react-icons/fa';
import { Link } from 'react-router-dom';
import { appointmentsApi, patientsApi } from '../../api/endpoints';
import { ROLE_LABELS, ROLES } from '../../auth/roles';
import { useAuth } from '../../auth/useAuth';
import AppointmentsTable from '../../components/dashboard/AppointmentsTable';
import { EmptyState, ErrorState, PageHeader, StatCard } from '../../components/dashboard/common';
import PageLoader from '../../components/PageLoader';
import { todayISO } from '../../utils/format';
import useApi from '../../utils/useApi';
import usePageTitle from '../../utils/usePageTitle';

// Overview for admin, receptionist and doctor.
export default function StaffOverviewPage() {
  const { user } = useAuth();
  usePageTitle(`${ROLE_LABELS[user.role]} dashboard`);
  const canSeePatients = user.role === ROLES.ADMIN || user.role === ROLES.RECEPTIONIST;

  const request = useCallback(async () => {
    const [appointments, patients] = await Promise.all([
      appointmentsApi.list(),
      canSeePatients ? patientsApi.list() : Promise.resolve({ data: null }),
    ]);
    return { data: { appointments: appointments.data, patients: patients.data } };
  }, [canSeePatients]);

  const { data, loading, error, reload } = useApi(request);

  const today = todayISO();
  const appointments = data?.appointments || [];
  const todays = appointments.filter((a) => a.date === today);
  const upcoming = appointments.filter((a) => a.date > today);

  return (
    <>
      <PageHeader
        title={`Good to see you, ${user.first_name || ROLE_LABELS[user.role]}`}
        subtitle="Today's activity at Hopewell Hospital."
      />

      {loading ? (
        <PageLoader />
      ) : error ? (
        <ErrorState message={error} onRetry={reload} />
      ) : (
        <>
          <Row className="g-3 mb-4">
            {canSeePatients && (
              <Col sm={6} xl={3}>
                <StatCard label="Registered patients" value={data.patients.length} icon={FaUsers} />
              </Col>
            )}
            <Col sm={6} xl={3}>
              <StatCard label="Today's appointments" value={todays.length} icon={FaCalendarDay} tone="success" />
            </Col>
            <Col sm={6} xl={3}>
              <StatCard label="Upcoming" value={upcoming.length} icon={FaCalendarAlt} tone="info" />
            </Col>
            <Col sm={6} xl={3}>
              <StatCard label="All appointments" value={appointments.length} icon={FaCalendarCheck} tone="secondary" />
            </Col>
          </Row>

          <Card className="panel">
            <Card.Header className="d-flex justify-content-between align-items-center">
              <span>Today's appointments</span>
              <Link to="/dashboard/appointments" className="small">
                View all
              </Link>
            </Card.Header>
            {todays.length ? (
              <AppointmentsTable appointments={todays} showPatient />
            ) : (
              <EmptyState icon={FaCalendarDay} title="No appointments today" />
            )}
          </Card>

          {user.role === ROLES.DOCTOR && (
            <p className="text-muted small mt-3">
              Appointments are not assigned to individual doctors yet. Doctor schedules and slot booking are
              coming in the next phase.
            </p>
          )}
        </>
      )}
    </>
  );
}
