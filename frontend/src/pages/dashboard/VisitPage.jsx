import { useCallback, useEffect, useState } from 'react';
import { Badge, Button, Card, Col, Form, InputGroup, Row, Spinner } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { FaArrowLeft, FaFileDownload, FaNotesMedical, FaPlus, FaTimes } from 'react-icons/fa';
import { Link, useParams } from 'react-router-dom';
import { appointmentsApi, consultationsApi } from '../../api/endpoints';
import { ROLES } from '../../auth/roles';
import { useAuth } from '../../auth/useAuth';
import { EmptyState, ErrorState, PageHeader } from '../../components/dashboard/common';
import LabReportsPanel from '../../components/dashboard/LabReportsPanel';
import StatusBadge from '../../components/dashboard/StatusBadge';
import PageLoader from '../../components/PageLoader';
import { DOSAGE_SUGGESTIONS, DURATION_SUGGESTIONS, INSTRUCTION_SUGGESTIONS } from '../../utils/constants';
import { getErrorMessage, getFieldErrors } from '../../utils/errors';
import { addDaysISO, formatDate, formatDay, formatTime } from '../../utils/format';
import usePageTitle from '../../utils/usePageTitle';
import { downloadPrescription } from '../../utils/visits';

const EMPTY_MEDICINE = { medicine: '', dosage: '', duration: '', instructions: '' };

const EMPTY_NOTES = {
  blood_pressure: '',
  pulse: '',
  temperature: '',
  weight: '',
  spo2: '',
  symptoms: '',
  diagnosis: '',
  advice: '',
  follow_up_date: '',
  medicines: [],
};

const VITALS = [
  { name: 'blood_pressure', label: 'BP', unit: 'mmHg', placeholder: '120/80', inputMode: 'text' },
  { name: 'pulse', label: 'Pulse', unit: '/min', placeholder: '72', inputMode: 'numeric' },
  { name: 'temperature', label: 'Temp', unit: '°F', placeholder: '98.6', inputMode: 'decimal' },
  { name: 'weight', label: 'Weight', unit: 'kg', placeholder: '65', inputMode: 'decimal' },
  { name: 'spo2', label: 'SpO2', unit: '%', placeholder: '98', inputMode: 'numeric' },
];

const FOLLOW_UPS = [
  { label: '1 week', days: 7 },
  { label: '2 weeks', days: 14 },
  { label: '1 month', days: 30 },
];

// API values (numbers / null) -> form strings.
function toForm(consultation) {
  if (!consultation) return { ...EMPTY_NOTES, medicines: [{ ...EMPTY_MEDICINE }] };
  const form = { ...EMPTY_NOTES };
  Object.keys(EMPTY_NOTES).forEach((key) => {
    if (key !== 'medicines') form[key] = consultation[key] ?? '';
  });
  form.medicines = consultation.medicines.length ? consultation.medicines : [{ ...EMPTY_MEDICINE }];
  return form;
}

// Form strings -> API values: blanks become null, empty medicine rows are dropped.
function toPayload(form, complete) {
  const numberOrNull = (v) => (v === '' || v === null ? null : v);
  return {
    ...form,
    pulse: numberOrNull(form.pulse),
    temperature: numberOrNull(form.temperature),
    weight: numberOrNull(form.weight),
    spo2: numberOrNull(form.spo2),
    follow_up_date: form.follow_up_date || null,
    medicines: form.medicines.filter((m) => Object.values(m).some((v) => v.trim())),
    complete,
  };
}

function PatientCard({ appointment }) {
  const facts = [
    appointment.patient_age != null && `${appointment.patient_age} yrs`,
    appointment.patient_gender,
    appointment.patient_blood_group && `Blood ${appointment.patient_blood_group}`,
  ].filter(Boolean);

  return (
    <Card className="panel mb-4">
      <Card.Header>Patient</Card.Header>
      <Card.Body>
        <div className="fw-bold fs-5">{appointment.patient_name || appointment.patient_email}</div>
        {facts.length > 0 && <div className="text-muted">{facts.join(' · ')}</div>}
        <dl className="detail-list mt-3 mb-0">
          <dt>Mobile</dt>
          <dd>{appointment.patient_phone || '—'}</dd>
          <dt>Reason for visit</dt>
          <dd>{appointment.reason || '—'}</dd>
        </dl>
      </Card.Body>
    </Card>
  );
}

function HistoryCard({ appointmentId }) {
  const [visits, setVisits] = useState(null);

  useEffect(() => {
    let ignore = false;
    consultationsApi
      .history(appointmentId)
      .then(({ data }) => !ignore && setVisits(data))
      .catch(() => !ignore && setVisits([]));
    return () => {
      ignore = true;
    };
  }, [appointmentId]);

  return (
    <Card className="panel">
      <Card.Header>Previous visits</Card.Header>
      {visits === null ? (
        <PageLoader />
      ) : visits.length === 0 ? (
        <Card.Body className="text-muted small">No earlier visits with notes.</Card.Body>
      ) : (
        <ul className="history-list">
          {visits.map((v) => (
            <li key={v.id}>
              <div className="d-flex justify-content-between gap-2">
                <span className="fw-semibold">{formatDate(v.date)}</span>
                <span className="text-muted small text-end">
                  Dr. {v.doctor_name} · {v.department_name}
                </span>
              </div>
              {v.diagnosis && <div className="mt-1">{v.diagnosis}</div>}
              {v.medicines.length > 0 && (
                <div className="text-muted small mt-1">{v.medicines.map((m) => m.medicine).join(', ')}</div>
              )}
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

function ReadOnlyNotes({ consultation }) {
  const vitals = VITALS.filter((v) => consultation[v.name] !== null && consultation[v.name] !== '');
  return (
    <Card className="panel">
      <Card.Body className="p-4">
        {vitals.length > 0 && (
          <div className="vitals-strip mb-4">
            {vitals.map((v) => (
              <div key={v.name} className="vital">
                <div className="vital-label">{v.label}</div>
                <div className="vital-value">
                  {consultation[v.name]} <small>{v.unit}</small>
                </div>
              </div>
            ))}
          </div>
        )}
        {[
          ['Symptoms', consultation.symptoms],
          ['Diagnosis', consultation.diagnosis],
        ].map(
          ([label, value]) =>
            value && (
              <section key={label} className="mb-3">
                <h2 className="notes-heading">{label}</h2>
                <p className="mb-0 pre-line">{value}</p>
              </section>
            ),
        )}

        <h2 className="notes-heading">Medicines</h2>
        {consultation.medicines.length ? (
          <div className="table-responsive mb-3">
            <table className="table data-table align-middle mb-0">
              <thead>
                <tr>
                  <th>Medicine</th>
                  <th>Dosage</th>
                  <th>Duration</th>
                  <th>Instructions</th>
                </tr>
              </thead>
              <tbody>
                {consultation.medicines.map((m, i) => (
                  <tr key={i}>
                    <td className="fw-semibold">{m.medicine}</td>
                    <td>{m.dosage || '—'}</td>
                    <td>{m.duration || '—'}</td>
                    <td>{m.instructions || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-muted">No medicines prescribed.</p>
        )}

        {consultation.advice && (
          <section className="mb-3">
            <h2 className="notes-heading">Advice</h2>
            <p className="mb-0 pre-line">{consultation.advice}</p>
          </section>
        )}
        {consultation.follow_up_date && (
          <section>
            <h2 className="notes-heading">Follow-up</h2>
            <p className="mb-0">{formatDate(consultation.follow_up_date, { weekday: 'long', day: 'numeric', month: 'short', year: 'numeric' })}</p>
          </section>
        )}
      </Card.Body>
    </Card>
  );
}

function NotesForm({ appointment, initial, onSaved }) {
  const [form, setForm] = useState(() => toForm(initial));
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(null); // 'save' | 'complete' | null
  const completed = appointment.status === 'COMPLETED';

  const update = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    setErrors({ ...errors, [e.target.name]: undefined });
  };

  const updateMedicine = (index, key, value) => {
    setForm({ ...form, medicines: form.medicines.map((m, i) => (i === index ? { ...m, [key]: value } : m)) });
    setErrors({ ...errors, medicines: undefined });
  };

  const addMedicine = () => setForm({ ...form, medicines: [...form.medicines, { ...EMPTY_MEDICINE }] });
  const removeMedicine = (index) =>
    setForm({ ...form, medicines: form.medicines.filter((_, i) => i !== index) });

  const save = async (complete) => {
    setSaving(complete ? 'complete' : 'save');
    try {
      const { data } = await consultationsApi.save(appointment.id, toPayload(form, complete));
      setErrors({});
      setForm(toForm(data.consultation));
      onSaved(data);
      toast.success(complete ? 'Visit completed. The prescription is ready.' : 'Notes saved.');
    } catch (err) {
      const fieldErrors = getFieldErrors(err);
      setErrors(fieldErrors);
      toast.error(getErrorMessage(err, 'Could not save the notes.'));
    } finally {
      setSaving(null);
    }
  };

  const followUpMin = addDaysISO(1, new Date(`${appointment.date}T00:00:00`));
  // DRF sends a string for list-level errors and an object per row for row errors.
  const medicineError =
    typeof errors.medicines === 'string'
      ? errors.medicines
      : errors.medicines && 'Every medicine row needs a medicine name.';

  return (
    <Form
      onSubmit={(e) => {
        e.preventDefault();
        save(!completed);
      }}
    >
      <Card className="panel mb-4">
        <Card.Header>Vitals</Card.Header>
        <Card.Body>
          <Row className="g-3">
            {VITALS.map((v) => (
              <Col xs={6} md={v.name === 'blood_pressure' ? 3 : true} key={v.name}>
                <Form.Label htmlFor={v.name} className="small fw-semibold mb-1">
                  {v.label}
                </Form.Label>
                <InputGroup size="sm" hasValidation>
                  <Form.Control
                    id={v.name}
                    name={v.name}
                    value={form[v.name]}
                    onChange={update}
                    placeholder={v.placeholder}
                    inputMode={v.inputMode}
                    isInvalid={Boolean(errors[v.name])}
                  />
                  <InputGroup.Text>{v.unit}</InputGroup.Text>
                  <Form.Control.Feedback type="invalid">{errors[v.name]}</Form.Control.Feedback>
                </InputGroup>
              </Col>
            ))}
          </Row>
        </Card.Body>
      </Card>

      <Card className="panel mb-4">
        <Card.Header>Examination</Card.Header>
        <Card.Body>
          <Form.Group className="mb-3" controlId="symptoms">
            <Form.Label>Symptoms / complaints</Form.Label>
            <Form.Control
              as="textarea"
              rows={2}
              name="symptoms"
              value={form.symptoms}
              onChange={update}
              placeholder="e.g. Fever and cough for 3 days"
            />
          </Form.Group>
          <Form.Group controlId="diagnosis">
            <Form.Label>Diagnosis</Form.Label>
            <Form.Control
              as="textarea"
              rows={2}
              name="diagnosis"
              value={form.diagnosis}
              onChange={update}
              isInvalid={Boolean(errors.diagnosis)}
              placeholder="e.g. Acute bronchitis"
            />
            <Form.Control.Feedback type="invalid">{errors.diagnosis}</Form.Control.Feedback>
          </Form.Group>
        </Card.Body>
      </Card>

      <Card className="panel mb-4">
        <Card.Header className="d-flex justify-content-between align-items-center">
          <span>Medicines</span>
          <Button size="sm" variant="outline-primary" onClick={addMedicine}>
            <FaPlus className="me-1" /> Add medicine
          </Button>
        </Card.Header>
        <Card.Body>
          {form.medicines.length === 0 && <p className="text-muted small mb-0">No medicines added.</p>}
          {form.medicines.map((m, i) => (
            <div key={i} className="medicine-row">
              <span className="medicine-index">{i + 1}</span>
              <Form.Control
                aria-label={`Medicine ${i + 1}`}
                placeholder="Medicine and strength, e.g. Paracetamol 500 mg"
                value={m.medicine}
                onChange={(e) => updateMedicine(i, 'medicine', e.target.value)}
                className="medicine-name"
              />
              <Form.Control
                aria-label="Dosage"
                placeholder="Dosage"
                list="dosage-options"
                value={m.dosage}
                onChange={(e) => updateMedicine(i, 'dosage', e.target.value)}
                className="medicine-dosage"
              />
              <Form.Control
                aria-label="Duration"
                placeholder="Duration"
                list="duration-options"
                value={m.duration}
                onChange={(e) => updateMedicine(i, 'duration', e.target.value)}
                className="medicine-duration"
              />
              <Form.Control
                aria-label="Instructions"
                placeholder="Instructions"
                list="instruction-options"
                value={m.instructions}
                onChange={(e) => updateMedicine(i, 'instructions', e.target.value)}
                className="medicine-notes"
              />
              <Button
                variant="link"
                className="text-danger p-1 medicine-remove"
                onClick={() => removeMedicine(i)}
                aria-label={`Remove medicine ${i + 1}`}
              >
                <FaTimes />
              </Button>
            </div>
          ))}
          {medicineError && <div className="text-danger small mt-2">{medicineError}</div>}
          <datalist id="dosage-options">
            {DOSAGE_SUGGESTIONS.map((v) => (
              <option key={v} value={v} />
            ))}
          </datalist>
          <datalist id="duration-options">
            {DURATION_SUGGESTIONS.map((v) => (
              <option key={v} value={v} />
            ))}
          </datalist>
          <datalist id="instruction-options">
            {INSTRUCTION_SUGGESTIONS.map((v) => (
              <option key={v} value={v} />
            ))}
          </datalist>
          <div className="form-text mt-2">Dosage as morning-afternoon-night, e.g. 1-0-1.</div>
        </Card.Body>
      </Card>

      <Card className="panel mb-4">
        <Card.Header>Advice and follow-up</Card.Header>
        <Card.Body>
          <Form.Group className="mb-3" controlId="advice">
            <Form.Label>Advice</Form.Label>
            <Form.Control
              as="textarea"
              rows={3}
              name="advice"
              value={form.advice}
              onChange={update}
              placeholder="Diet, rest, tests to get done..."
            />
          </Form.Group>
          <Form.Group controlId="follow_up_date">
            <Form.Label>Follow-up date</Form.Label>
            <div className="d-flex flex-wrap gap-2 align-items-start">
              <div>
                <Form.Control
                  type="date"
                  name="follow_up_date"
                  value={form.follow_up_date}
                  min={followUpMin}
                  onChange={update}
                  isInvalid={Boolean(errors.follow_up_date)}
                  className="follow-up-input"
                />
                <Form.Control.Feedback type="invalid">{errors.follow_up_date}</Form.Control.Feedback>
              </div>
              {FOLLOW_UPS.map((f) => (
                <Button
                  key={f.days}
                  size="sm"
                  variant="outline-secondary"
                  className="mt-1"
                  onClick={() =>
                    update({
                      target: {
                        name: 'follow_up_date',
                        value: addDaysISO(f.days, new Date(`${appointment.date}T00:00:00`)),
                      },
                    })
                  }
                >
                  {f.label}
                </Button>
              ))}
              {form.follow_up_date && (
                <Button
                  size="sm"
                  variant="link"
                  className="mt-1"
                  onClick={() => update({ target: { name: 'follow_up_date', value: '' } })}
                >
                  Clear
                </Button>
              )}
            </div>
          </Form.Group>
        </Card.Body>
      </Card>

      <div className="visit-actions">
        {completed ? (
          <Button type="submit" disabled={Boolean(saving)}>
            {saving ? <Spinner size="sm" animation="border" /> : 'Save changes'}
          </Button>
        ) : (
          <>
            <Button variant="outline-primary" onClick={() => save(false)} disabled={Boolean(saving)}>
              {saving === 'save' ? <Spinner size="sm" animation="border" /> : 'Save draft'}
            </Button>
            <Button type="submit" disabled={Boolean(saving)}>
              {saving === 'complete' ? <Spinner size="sm" animation="border" /> : 'Save & complete visit'}
            </Button>
          </>
        )}
      </div>
    </Form>
  );
}

export default function VisitPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const [appointment, setAppointment] = useState(null);
  const [notes, setNotes] = useState(null); // { consultation, can_edit }
  const [error, setError] = useState('');
  usePageTitle(appointment ? `Visit · ${appointment.patient_name}` : 'Visit');

  const load = useCallback(async () => {
    setError('');
    setAppointment(null);
    try {
      const [{ data: appt }, { data: consult }] = await Promise.all([
        appointmentsApi.get(id),
        consultationsApi.get(id),
      ]);
      setAppointment(appt);
      setNotes(consult);
    } catch (err) {
      setError(getErrorMessage(err, 'Could not open this visit.'));
    }
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  const isPatient = user.role === ROLES.PATIENT;
  const backTo = isPatient ? '/dashboard/patient' : '/dashboard/appointments';

  if (error) {
    return (
      <>
        <PageHeader title="Visit" />
        <ErrorState message={error} onRetry={load} />
        <Link to={backTo}>Back</Link>
      </>
    );
  }
  if (!appointment) return <PageLoader label="Opening visit..." />;

  const { consultation, can_edit: canEdit } = notes;
  const canDownload = appointment.status === 'COMPLETED' && consultation;

  return (
    <>
      <PageHeader
        title={isPatient ? `Visit with Dr. ${appointment.doctor_name}` : appointment.patient_name || appointment.patient_email}
        subtitle={
          <>
            {formatDay(appointment.date)}, {formatTime(appointment.start_time)} ·{' '}
            {isPatient ? appointment.department_name : `Dr. ${appointment.doctor_name} · ${appointment.department_name}`}{' '}
            <StatusBadge status={appointment.status} />
          </>
        }
        actions={
          <>
            <Button as={Link} to={backTo} variant="outline-secondary">
              <FaArrowLeft className="me-2" />
              Back
            </Button>
            {canDownload && (
              <Button onClick={() => downloadPrescription(appointment)}>
                <FaFileDownload className="me-2" />
                Download prescription
              </Button>
            )}
          </>
        }
      />

      <Row className="g-4">
        <Col lg={isPatient ? 12 : 8}>
          {canEdit ? (
            <>
              {appointment.status === 'COMPLETED' && (
                <Badge bg="success" className="mb-3">
                  Completed — you can still correct the notes
                </Badge>
              )}
              <NotesForm
                appointment={appointment}
                initial={consultation}
                onSaved={(data) => {
                  setAppointment(data.appointment);
                  setNotes({ consultation: data.consultation, can_edit: data.can_edit });
                }}
              />
            </>
          ) : consultation ? (
            <ReadOnlyNotes consultation={consultation} />
          ) : (
            <Card className="panel">
              <EmptyState icon={FaNotesMedical} title="No notes for this visit yet">
                {user.role === ROLES.DOCTOR
                  ? 'You can write notes on the day of the visit.'
                  : 'The doctor has not written notes for this visit.'}
              </EmptyState>
            </Card>
          )}
        </Col>
        {!isPatient && (
          <Col lg={4}>
            <div className="visit-side">
              <PatientCard appointment={appointment} />
              <div className="mb-4">
                <LabReportsPanel patientId={appointment.patient} appointmentId={appointment.id} />
              </div>
              <HistoryCard appointmentId={appointment.id} />
            </div>
          </Col>
        )}
      </Row>
    </>
  );
}
