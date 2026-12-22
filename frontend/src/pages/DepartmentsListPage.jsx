import { Col, Container, Row } from 'react-bootstrap';
import { departmentsApi } from '../api/endpoints';
import { ErrorState } from '../components/dashboard/common';
import PageLoader from '../components/PageLoader';
import DepartmentCard from '../components/site/DepartmentCard';
import useApi from '../utils/useApi';
import usePageTitle from '../utils/usePageTitle';

export default function DepartmentsListPage() {
  usePageTitle('Departments');
  const { data, loading, error, reload } = useApi(departmentsApi.list);
  // Departments with doctors first, then the rest.
  const departments = [...(data || [])].sort(
    (a, b) => Number(b.doctor_count > 0) - Number(a.doctor_count > 0) || a.name.localeCompare(b.name),
  );

  return (
    <section className="section">
      <Container>
        <div className="home-section-head">
          <div>
            <h1 className="h2">Departments</h1>
            <p>Open a department to see its doctors and book.</p>
          </div>
        </div>
        {loading ? (
          <PageLoader />
        ) : error ? (
          <ErrorState message={error} onRetry={reload} />
        ) : (
          <Row className="g-3">
            {departments.map((d) => (
              <Col sm={6} lg={4} key={d.id}>
                <DepartmentCard department={d} />
              </Col>
            ))}
          </Row>
        )}
      </Container>
    </section>
  );
}
