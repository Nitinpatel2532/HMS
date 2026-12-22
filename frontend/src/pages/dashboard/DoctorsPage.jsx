import { useState } from 'react';
import { Badge, Button, Card, Col, Form, Modal, Row, Spinner, Table } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { FaCalendarAlt, FaEdit, FaUserMd, FaUserPlus } from 'react-icons/fa';
import { departmentsApi, doctorsApi } from '../../api/endpoints';
import { EmptyState, ErrorState, PageHeader } from '../../components/dashboard/common';
import ScheduleEditor from '../../components/dashboard/ScheduleEditor';
import PageLoader from '../../components/PageLoader';
import { SLOT_LENGTHS } from '../../utils/constants';
import { getErrorMessage, getFieldErrors } from '../../utils/errors';
import { formatMoney } from '../../utils/format';
import { summarizeDays, toScheduleValue } from '../../utils/schedule';
import useApi from '../../utils/useApi';
import usePageTitle from '../../utils/usePageTitle';

const EMPTY_DOCTOR = {
  first_name: '',
  last_name: '',
  email: '',
  phone: '',
  password: '',
  department: '',
  qualification: '',
  experience_years: 0,
  consultation_fee: '500',
  slot_minutes: 15,
  bio: '',
};

const workingDays = (doctor) => summarizeDays(doctor.availability);

function DoctorFormModal({ doctor, departments, onClose, onSaved }) {
  const editing = Boolean(doctor?.id);
  const [form, setForm] = useState(() =>
    editing
      ? {
          ...EMPTY_DOCTOR,
          first_name: doctor.first_name,
          last_name: doctor.last_name,
          email: doctor.email,
          phone: doctor.phone || '',
          department: doctor.department.id,
          qualification: doctor.qualification,
          experience_years: doctor.experience_years,
          consultation_fee: doctor.consultation_fee,
          slot_minutes: doctor.slot_minutes,
          bio: doctor.bio,
        }
      : EMPTY_DOCTOR,
  );
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);

  const update = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    setErrors({ ...errors, [e.target.name]: undefined });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    const payload = { ...form };
    if (!payload.password) delete payload.password;
    try {
      const { data } = editing ? await doctorsApi.update(doctor.id, payload) : await doctorsApi.create(payload);
      toast.success(editing ? 'Doctor updated.' : `Dr. ${data.name} added. Now set their working hours.`);
      onSaved(data, !editing);
    } catch (err) {
      const fieldErrors = getFieldErrors(err);
      setErrors(fieldErrors);
      if (!Object.keys(fieldErrors).length) toast.error(getErrorMessage(err));
      setSaving(false);
    }
  };

  const field = (name, label, props = {}, col = 6) => (
    <Col md={col}>
      <Form.Group className="mb-3" controlId={`doctor-${name}`}>
        <Form.Label>{label}</Form.Label>
        <Form.Control name={name} value={form[name]} onChange={update} isInvalid={Boolean(errors[name])} {...props} />
        <Form.Control.Feedback type="invalid">{errors[name]}</Form.Control.Feedback>
      </Form.Group>
    </Col>
  );

  return (
    <Modal show onHide={onClose} size="lg" centered backdrop="static">
      <Form onSubmit={handleSubmit}>
        <Modal.Header closeButton>
          <Modal.Title>{editing ? `Edit Dr. ${doctor.name}` : 'Add a doctor'}</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <Row>
            {field('first_name', 'First name', { required: true, autoFocus: true })}
            {field('last_name', 'Last name')}
            {field('email', 'Email (used to sign in)', { type: 'email', required: true })}
            {field('phone', 'Mobile number', { type: 'tel' })}
            <Col md={6}>
              <Form.Group className="mb-3" controlId="doctor-department">
                <Form.Label>Department</Form.Label>
                <Form.Select
                  name="department"
                  value={form.department}
                  onChange={update}
                  isInvalid={Boolean(errors.department)}
                  required
                >
                  <option value="">Choose a department</option>
                  {departments.map((d) => (
                    <option key={d.id} value={d.id} disabled={!d.is_active}>
                      {d.name}
                      {d.is_active ? '' : ' (inactive)'}
                    </option>
                  ))}
                </Form.Select>
                <Form.Control.Feedback type="invalid">{errors.department}</Form.Control.Feedback>
              </Form.Group>
            </Col>
            {field('qualification', 'Qualification', { placeholder: 'e.g. MBBS, MD (Cardiology)' })}
            {field('experience_years', 'Experience (years)', { type: 'number', min: 0, max: 60 }, 4)}
            {field('consultation_fee', 'Consultation fee (₹)', { type: 'number', min: 0, step: 50 }, 4)}
            <Col md={4}>
              <Form.Group className="mb-3" controlId="doctor-slot">
                <Form.Label>Visit length</Form.Label>
                <Form.Select name="slot_minutes" value={form.slot_minutes} onChange={update}>
                  {SLOT_LENGTHS.map((m) => (
                    <option key={m} value={m}>
                      {m} minutes
                    </option>
                  ))}
                </Form.Select>
              </Form.Group>
            </Col>
            {field('bio', 'Short bio', { as: 'textarea', rows: 2 }, 12)}
            {field(
              'password',
              editing ? 'New password (leave empty to keep)' : 'Password (optional)',
              { type: 'password', autoComplete: 'new-password' },
              12,
            )}
          </Row>
          {!editing && (
            <p className="text-muted small mb-0">
              Leave the password empty and the doctor can set their own with &ldquo;Forgot password&rdquo; on the
              login page.
            </p>
          )}
        </Modal.Body>
        <Modal.Footer>
          <Button variant="outline-secondary" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button type="submit" disabled={saving}>
            {saving ? <Spinner size="sm" animation="border" /> : editing ? 'Save changes' : 'Add doctor'}
          </Button>
        </Modal.Footer>
      </Form>
    </Modal>
  );
}

function ScheduleModal({ doctor, onClose, onSaved }) {
  const [value, setValue] = useState(() => toScheduleValue(doctor));
  const [saving, setSaving] = useState(false);

  const save = async () => {
    setSaving(true);
    try {
      const { data } = await doctorsApi.saveSchedule(doctor.id, value);
      toast.success(`Working hours saved for Dr. ${doctor.name}.`);
      onSaved(data);
    } catch (err) {
      toast.error(getErrorMessage(err, 'Could not save the schedule.'));
      setSaving(false);
    }
  };

  return (
    <Modal show onHide={onClose} size="lg" centered backdrop="static">
      <Modal.Header closeButton>
        <Modal.Title>Working hours: Dr. {doctor.name}</Modal.Title>
      </Modal.Header>
      <Modal.Body>
        <ScheduleEditor value={value} onChange={setValue} />
      </Modal.Body>
      <Modal.Footer>
        <Button variant="outline-secondary" onClick={onClose} disabled={saving}>
          Cancel
        </Button>
        <Button onClick={save} disabled={saving}>
          {saving ? <Spinner size="sm" animation="border" /> : 'Save hours'}
        </Button>
      </Modal.Footer>
    </Modal>
  );
}

export default function DoctorsPage() {
  usePageTitle('Doctors');
  const { data: doctors, setData, loading, error, reload } = useApi(doctorsApi.listAll);
  const { data: departments } = useApi(departmentsApi.list);
  const [editing, setEditing] = useState(null);
  const [scheduling, setScheduling] = useState(null);
  const [togglingId, setTogglingId] = useState(null);

  const upsert = (doctor) =>
    setData((list) => (list.some((d) => d.id === doctor.id) ? list.map((d) => (d.id === doctor.id ? doctor : d)) : [...list, doctor]));

  const toggleActive = async (doctor) => {
    setTogglingId(doctor.id);
    try {
      const { data } = await doctorsApi.update(doctor.id, { is_active: !doctor.is_active });
      upsert(data);
      toast.success(data.is_active ? `Dr. ${data.name} is active again.` : `Dr. ${data.name} was deactivated.`);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setTogglingId(null);
    }
  };

  return (
    <>
      <PageHeader
        title="Doctors"
        subtitle="Add doctors, set their working hours and fees."
        actions={
          <Button onClick={() => setEditing({})} disabled={!departments}>
            <FaUserPlus className="me-2" />
            Add doctor
          </Button>
        }
      />

      <Card className="panel">
        {loading ? (
          <PageLoader />
        ) : error ? (
          <div className="p-3">
            <ErrorState message={error} onRetry={reload} />
          </div>
        ) : doctors.length === 0 ? (
          <EmptyState icon={FaUserMd} title="No doctors yet">
            Add your first doctor to start taking appointments.
          </EmptyState>
        ) : (
          <div className="table-responsive">
            <Table hover className="data-table align-middle mb-0">
              <thead>
                <tr>
                  <th>Doctor</th>
                  <th>Department</th>
                  <th className="d-none d-lg-table-cell">Fee</th>
                  <th className="d-none d-md-table-cell">Working days</th>
                  <th>Status</th>
                  <th className="text-end">Actions</th>
                </tr>
              </thead>
              <tbody>
                {doctors.map((d) => (
                  <tr key={d.id} className={d.is_active ? '' : 'row-inactive'}>
                    <td>
                      <div className="fw-semibold">Dr. {d.name}</div>
                      <div className="text-muted small">{d.email}</div>
                    </td>
                    <td>
                      {d.department.name}
                      <div className="text-muted small">{d.qualification}</div>
                    </td>
                    <td className="d-none d-lg-table-cell text-nowrap">
                      {formatMoney(d.consultation_fee)}
                      <div className="text-muted small">{d.slot_minutes} min</div>
                    </td>
                    <td className="d-none d-md-table-cell">
                      {workingDays(d) || <span className="text-warning small fw-semibold">Hours not set</span>}
                    </td>
                    <td>{d.is_active ? <Badge bg="success">Active</Badge> : <Badge bg="secondary">Inactive</Badge>}</td>
                    <td className="text-end text-nowrap">
                      <Button size="sm" variant="outline-primary" className="me-1" onClick={() => setScheduling(d)}>
                        <FaCalendarAlt className="me-1" />
                        Hours
                      </Button>
                      <Button size="sm" variant="outline-secondary" className="me-1" onClick={() => setEditing(d)} aria-label={`Edit Dr. ${d.name}`}>
                        <FaEdit />
                      </Button>
                      <Button
                        size="sm"
                        variant={d.is_active ? 'outline-danger' : 'outline-success'}
                        onClick={() => toggleActive(d)}
                        disabled={togglingId === d.id}
                      >
                        {d.is_active ? 'Deactivate' : 'Activate'}
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          </div>
        )}
      </Card>

      {editing && departments && (
        <DoctorFormModal
          doctor={editing}
          departments={departments}
          onClose={() => setEditing(null)}
          onSaved={(doctor, isNew) => {
            upsert(doctor);
            setEditing(null);
            if (isNew) setScheduling(doctor);
          }}
        />
      )}
      {scheduling && (
        <ScheduleModal
          doctor={scheduling}
          onClose={() => setScheduling(null)}
          onSaved={(doctor) => {
            upsert(doctor);
            setScheduling(null);
          }}
        />
      )}
    </>
  );
}
