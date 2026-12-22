import { useMemo, useState } from 'react';
import { Col, Container, Form, Row } from 'react-bootstrap';
import { FaUserMd } from 'react-icons/fa';
import { useSearchParams } from 'react-router-dom';
import { departmentsApi, doctorsApi } from '../api/endpoints';
import { EmptyState, ErrorState } from '../components/dashboard/common';
import PageLoader from '../components/PageLoader';
import DoctorCard from '../components/site/DoctorCard';
import useApi from '../utils/useApi';
import usePageTitle from '../utils/usePageTitle';

export default function DoctorsPage() {
  usePageTitle('Doctors');
  const [params, setParams] = useSearchParams();
  const department = params.get('department') || '';
  const [search, setSearch] = useState('');
  const { data: doctors, loading, error, reload } = useApi(doctorsApi.list);
  const { data: departments } = useApi(departmentsApi.list);

  const withDoctors = (departments || []).filter((d) => d.doctor_count > 0);
  const shown = useMemo(() => {
    const term = search.trim().toLowerCase();
    return (doctors || []).filter(
      (d) =>
        (!department || String(d.department?.id) === department) &&
        (!term || [d.name, d.department?.name, d.qualification].some((v) => v?.toLowerCase().includes(term))),
    );
  }, [doctors, department, search]);

  return (
    <section className="section">
      <Container>
        <div className="home-section-head">
          <div>
            <h1 className="h2">Doctors</h1>
            <p>Choose a doctor to see their OPD days and book a free slot.</p>
          </div>
        </div>
        <div className="d-flex flex-wrap gap-2 mb-4">
          <Form.Select
            value={department}
            onChange={(e) => setParams(e.target.value ? { department: e.target.value } : {})}
            aria-label="Department"
            className="w-auto"
          >
            <option value="">All specialities</option>
            {withDoctors.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name}
              </option>
            ))}
          </Form.Select>
          <Form.Control
            type="search"
            placeholder="Search by name or speciality"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="filter-input"
          />
        </div>
        {loading ? (
          <PageLoader />
        ) : error ? (
          <ErrorState message={error} onRetry={reload} />
        ) : shown.length ? (
          <Row className="g-3">
            {shown.map((doctor) => (
              <Col sm={6} lg={4} key={doctor.id}>
                <DoctorCard doctor={doctor} />
              </Col>
            ))}
          </Row>
        ) : (
          <EmptyState icon={FaUserMd} title="No doctors match" />
        )}
      </Container>
    </section>
  );
}
