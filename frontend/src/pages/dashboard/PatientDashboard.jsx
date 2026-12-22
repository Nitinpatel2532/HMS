import { Button, Card, Col, Row } from 'react-bootstrap';
import { FaCalendarAlt, FaCalendarCheck, FaCalendarPlus, FaHistory } from 'react-icons/fa';
import { Link } from 'react-router-dom';
import { appointmentsApi } from '../../api/endpoints';
import { useAuth } from '../../auth/useAuth';
import AppointmentsTable from '../../components/dashboard/AppointmentsTable';
import { EmptyState, ErrorState, PageHeader, StatCard } from '../../components/dashboard/common';
import PageLoader from '../../components/PageLoader';
import { todayISO } from '../../utils/format';
import useApi from '../../utils/useApi';
import useAppointmentActions from '../../utils/useAppointmentActions';
import usePageTitle from '../../utils/usePageTitle';
import { visitLinksFor } from '../../utils/visits';

const ACTIVE = ['BOOKED', 'CONFIRMED'];

export default function PatientDashboard() {
  usePageTitle('My dashboard');
  const { user } = useAuth();
  const { data, setData, loading, error, reload } = useApi(appointmentsApi.list);
  const { changeStatus, busyId } = useAppointmentActions(setData);

  const appointments = data || [];
  const today = todayISO();
  const upcoming = appointments.filter((a) => ACTIVE.includes(a.status) && a.date >= today);
  const history = appointments
    .filter((a) => !upcoming.includes(a))
    .sort((a, b) => b.date.localeCompare(a.date) || b.start_time.localeCompare(a.start_time));
  const completed = appointments.filter((a) => a.status === 'COMPLETED').length;

  return (
    <>
      <PageHeader
        title={`Hello, ${user.first_name || 'there'}`}
        subtitle="Here is a summary of your appointments."
        actions={
          <Button as={Link} to="/dashboard/patient/book">
            <FaCalendarPlus className="me-2" />
            Book appointment
          </Button>
        }
      />

      {loading ? (
        <PageLoader label="Loading your appointments..." />
      ) : error ? (
        <ErrorState message={error} onRetry={reload} />
      ) : (
        <>
          <Row className="g-3 mb-4">
            <Col sm={4}>
              <StatCard label="Upcoming" value={upcoming.length} icon={FaCalendarAlt} />
            </Col>
            <Col sm={4}>
              <StatCard label="Completed visits" value={completed} icon={FaCalendarCheck} tone="success" />
            </Col>
            <Col sm={4}>
              <StatCard label="Total booked" value={appointments.length} icon={FaHistory} tone="secondary" />
            </Col>
          </Row>

          <Card className="panel mb-4">
            <Card.Header>Upcoming appointments</Card.Header>
            {upcoming.length ? (
              <AppointmentsTable appointments={upcoming} onStatusChange={changeStatus} busyId={busyId} />
            ) : (
              <EmptyState icon={FaCalendarAlt} title="No upcoming appointments">
                <Link to="/dashboard/patient/book">Book an appointment</Link>
              </EmptyState>
            )}
          </Card>

          {history.length > 0 && (
            <Card className="panel">
              <Card.Header>History</Card.Header>
              <AppointmentsTable appointments={history} linkFor={(a) => visitLinksFor(user, a)} />
            </Card>
          )}
        </>
      )}
    </>
  );
}
