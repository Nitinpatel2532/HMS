import { useState } from 'react';
import { Button, Card, Col, Row, Spinner } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { doctorsApi } from '../../api/endpoints';
import { ErrorState, PageHeader } from '../../components/dashboard/common';
import ScheduleEditor from '../../components/dashboard/ScheduleEditor';
import PageLoader from '../../components/PageLoader';
import { getErrorMessage } from '../../utils/errors';
import { formatMoney } from '../../utils/format';
import { toScheduleValue } from '../../utils/schedule';
import useApi from '../../utils/useApi';
import usePageTitle from '../../utils/usePageTitle';

function Editor({ doctor, onSaved }) {
  const [value, setValue] = useState(() => toScheduleValue(doctor));
  const [saving, setSaving] = useState(false);

  const save = async () => {
    setSaving(true);
    try {
      const { data } = await doctorsApi.saveSchedule(doctor.id, value);
      onSaved(data);
      toast.success('Working hours saved. Patients can book the new slots right away.');
    } catch (err) {
      toast.error(getErrorMessage(err, 'Could not save your hours.'));
    } finally {
      setSaving(false);
    }
  };

  return (
    <>
      <ScheduleEditor value={value} onChange={setValue} />
      <div className="text-end mt-3">
        <Button onClick={save} disabled={saving}>
          {saving ? <Spinner size="sm" animation="border" /> : 'Save hours'}
        </Button>
      </div>
    </>
  );
}

export default function MySchedulePage() {
  usePageTitle('My schedule');
  const { data: doctor, setData, loading, error, reload } = useApi(doctorsApi.me);

  return (
    <>
      <PageHeader
        title="My schedule"
        subtitle="Set the hours you see patients. Booked appointments are not affected by changes."
      />
      {loading ? (
        <PageLoader />
      ) : error ? (
        <ErrorState message={error} onRetry={reload} />
      ) : (
        <Row className="g-4">
          <Col lg={8}>
            <Card className="panel">
              <Card.Body className="p-4">
                <Editor doctor={doctor} onSaved={setData} />
              </Card.Body>
            </Card>
          </Col>
          <Col lg={4}>
            <Card className="panel">
              <Card.Header>My profile</Card.Header>
              <Card.Body>
                <dl className="detail-list mb-0">
                  <dt>Department</dt>
                  <dd>{doctor.department.name}</dd>
                  <dt>Qualification</dt>
                  <dd>{doctor.qualification || '—'}</dd>
                  <dt>Experience</dt>
                  <dd>{doctor.experience_years} years</dd>
                  <dt>Consultation fee</dt>
                  <dd>{formatMoney(doctor.consultation_fee)}</dd>
                </dl>
                <p className="text-muted small mt-3 mb-0">To change these details, contact the hospital admin.</p>
              </Card.Body>
            </Card>
          </Col>
        </Row>
      )}
    </>
  );
}
