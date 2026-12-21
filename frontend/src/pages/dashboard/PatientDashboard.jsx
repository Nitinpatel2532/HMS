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
import usePageTitle from '../../utils/usePageTitle';

export default function PatientDashboard() {
  usePageTitle('My dashboard');
  const { user } = useAuth();
  const { data, loading, error, reload } = useApi(appointmentsApi.list);

  const appointments = data || [];
  const today = todayISO();
  const upcoming = appointments.filter((a) => a.date >= today).sort((a, b) => a.date.localeCompare(b.date));
  const past = appointments.filter((a) => a.date < today);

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
              <StatCard label="Past visits" value={past.length} icon={FaHistory} tone="secondary" />
            </Col>
            <Col sm={4}>
              <StatCard label="Total booked" value={appointments.length} icon={FaCalendarCheck} tone="success" />
            </Col>
          </Row>

          <Card className="panel mb-4">
            <Card.Header>Upcoming appointments</Card.Header>
            {upcoming.length ? (
              <AppointmentsTable appointments={upcoming} />
            ) : (
              <EmptyState icon={FaCalendarAlt} title="No upcoming appointments">
                <Link to="/dashboard/patient/book">Book your first appointment</Link>
              </EmptyState>
            )}
          </Card>

          {past.length > 0 && (
            <Card className="panel">
              <Card.Header>Past appointments</Card.Header>
              <AppointmentsTable appointments={past} />
            </Card>
          )}
        </>
      )}
    </>
  );
}
