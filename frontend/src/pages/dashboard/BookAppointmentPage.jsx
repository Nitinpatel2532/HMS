import { useState } from 'react';
import { Button, Card, Col, Form, Row, Spinner } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { useNavigate } from 'react-router-dom';
import { appointmentsApi } from '../../api/endpoints';
import { useAuth } from '../../auth/useAuth';
import { ErrorState, PageHeader } from '../../components/dashboard/common';
import PageLoader from '../../components/PageLoader';
import { getErrorMessage, getFieldErrors } from '../../utils/errors';
import { todayISO } from '../../utils/format';
import useApi from '../../utils/useApi';
import usePageTitle from '../../utils/usePageTitle';

const EMPTY = { date: '', department: '', blood_group: '', address: '' };

export default function BookAppointmentPage() {
  usePageTitle('Book appointment');
  const { user } = useAuth();
  const navigate = useNavigate();
  const { data: options, loading, error, reload } = useApi(appointmentsApi.options);

  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);

  const update = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    setErrors({ ...errors, [e.target.name]: undefined });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await appointmentsApi.create(form);
      toast.success('Appointment booked!');
      navigate('/dashboard/patient');
    } catch (err) {
      const fieldErrors = getFieldErrors(err);
      setErrors(fieldErrors);
      if (!Object.keys(fieldErrors).length) toast.error(getErrorMessage(err, 'Could not book the appointment.'));
      setSubmitting(false);
    }
  };

  return (
    <>
      <PageHeader title="Book an appointment" subtitle="Pick a department and a date that suits you." />

      {loading ? (
        <PageLoader />
      ) : error ? (
        <ErrorState message={error} onRetry={reload} />
      ) : (
        <Row className="g-4">
          <Col lg={8}>
            <Card className="panel">
              <Card.Body className="p-4">
                <Form onSubmit={handleSubmit}>
                  <Row>
                    <Col md={6}>
                      <Form.Group className="mb-3" controlId="department">
                        <Form.Label>Department</Form.Label>
                        <Form.Select
                          name="department"
                          value={form.department}
                          onChange={update}
                          isInvalid={Boolean(errors.department)}
                          required
                        >
                          <option value="">Choose a department</option>
                          {options.departments.map((d) => (
                            <option key={d.value} value={d.value}>
                              {d.label}
                            </option>
                          ))}
                        </Form.Select>
                        <Form.Control.Feedback type="invalid">{errors.department}</Form.Control.Feedback>
                      </Form.Group>
                    </Col>
                    <Col md={6}>
                      <Form.Group className="mb-3" controlId="date">
                        <Form.Label>Preferred date</Form.Label>
                        <Form.Control
                          type="date"
                          name="date"
                          min={todayISO()}
                          value={form.date}
                          onChange={update}
                          isInvalid={Boolean(errors.date)}
                          required
                        />
                        <Form.Control.Feedback type="invalid">{errors.date}</Form.Control.Feedback>
                      </Form.Group>
                    </Col>
                  </Row>

                  <Form.Group className="mb-3" controlId="blood_group">
                    <Form.Label>Blood group</Form.Label>
                    <Form.Select
                      name="blood_group"
                      value={form.blood_group}
                      onChange={update}
                      isInvalid={Boolean(errors.blood_group)}
                      required
                    >
                      <option value="">Choose your blood group</option>
                      {options.blood_groups.map((b) => (
                        <option key={b.value} value={b.value}>
                          {b.label}
                        </option>
                      ))}
                    </Form.Select>
                    <Form.Control.Feedback type="invalid">{errors.blood_group}</Form.Control.Feedback>
                  </Form.Group>

                  <Form.Group className="mb-4" controlId="address">
                    <Form.Label>Address</Form.Label>
                    <Form.Control
                      as="textarea"
                      rows={3}
                      name="address"
                      maxLength={255}
                      value={form.address}
                      onChange={update}
                      isInvalid={Boolean(errors.address)}
                      required
                    />
                    <Form.Control.Feedback type="invalid">{errors.address}</Form.Control.Feedback>
                  </Form.Group>

                  <div className="d-flex gap-2 justify-content-end">
                    <Button variant="outline-secondary" onClick={() => navigate(-1)} disabled={submitting}>
                      Cancel
                    </Button>
                    <Button type="submit" disabled={submitting}>
                      {submitting ? <Spinner size="sm" animation="border" /> : 'Confirm booking'}
                    </Button>
                  </div>
                </Form>
              </Card.Body>
            </Card>
          </Col>

          <Col lg={4}>
            <Card className="panel">
              <Card.Header>Booking for</Card.Header>
              <Card.Body>
                <dl className="detail-list mb-0">
                  <dt>Name</dt>
                  <dd>{user.full_name || '—'}</dd>
                  <dt>Email</dt>
                  <dd>{user.email}</dd>
                  <dt>Mobile</dt>
                  <dd>{user.phone || '—'}</dd>
                </dl>
              </Card.Body>
            </Card>
          </Col>
        </Row>
      )}
    </>
  );
}
