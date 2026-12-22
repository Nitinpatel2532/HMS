import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Button, Card, Col, Form, Row, Spinner } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { FaCalendarTimes, FaUserMd } from 'react-icons/fa';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { appointmentsApi, departmentsApi, doctorsApi, patientsApi } from '../../api/endpoints';
import { ROLES } from '../../auth/roles';
import { useAuth } from '../../auth/useAuth';
import { EmptyState, ErrorState, PageHeader } from '../../components/dashboard/common';
import PatientFormModal from '../../components/dashboard/PatientFormModal';
import PatientPicker from '../../components/dashboard/PatientPicker';
import PageLoader from '../../components/PageLoader';
import { getErrorMessage } from '../../utils/errors';
import { addDaysISO, formatDay, formatMoney, formatTime } from '../../utils/format';
import { summarizeDays } from '../../utils/schedule';
import useApi from '../../utils/useApi';
import usePageTitle from '../../utils/usePageTitle';

const DAYS_SHOWN = 21;

// JavaScript counts Sunday as 0; the backend counts Monday as 0.
const backendWeekday = (iso) => (new Date(`${iso}T00:00:00`).getDay() + 6) % 7;

const workingDays = (doctor) => summarizeDays(doctor.availability) || 'No schedule yet';

function Step({ number, title, children, muted }) {
  return (
    <Card className={`panel mb-4 ${muted ? 'step-muted' : ''}`}>
      <Card.Header className="d-flex align-items-center gap-2">
        <span className="step-dot">{number}</span> {title}
      </Card.Header>
      <Card.Body>{children}</Card.Body>
    </Card>
  );
}

export default function BookAppointmentPage() {
  usePageTitle('Book appointment');
  const navigate = useNavigate();
  const { user } = useAuth();
  const isStaff = user.role === ROLES.ADMIN || user.role === ROLES.RECEPTIONIST;
  const [searchParams] = useSearchParams();

  const { data: departments, loading, error, reload } = useApi(departmentsApi.list);

  const [patient, setPatient] = useState(null);
  const [addingPatient, setAddingPatient] = useState(false);

  const [departmentId, setDepartmentId] = useState('');
  const [doctors, setDoctors] = useState(null);
  const [doctor, setDoctor] = useState(null);
  const [date, setDate] = useState('');
  const [slots, setSlots] = useState(null);
  const [slotsError, setSlotsError] = useState('');
  const [time, setTime] = useState('');
  const [reason, setReason] = useState('');
  const [submitting, setSubmitting] = useState(false);

  // Opened from the Patients page with ?patient=<id>: pick that patient.
  const preselectId = searchParams.get('patient');
  useEffect(() => {
    if (!isStaff || !preselectId) return;
    patientsApi
      .get(preselectId)
      .then(({ data }) => setPatient((current) => current || data))
      .catch(() => toast.error('Could not find that patient. Search for them below.'));
  }, [isStaff, preselectId]);

  const handlePatientAdded = (created) => {
    setPatient(created);
    setAddingPatient(false);
  };

  // Opened from the doctors page with ?doctor=<id>: choose that doctor's department, then the doctor.
  const preselectDoctor = useRef(searchParams.get('doctor'));
  useEffect(() => {
    if (!preselectDoctor.current) return;
    doctorsApi
      .get(preselectDoctor.current)
      .then(({ data }) => setDepartmentId(String(data.department.id)))
      .catch(() => {
        preselectDoctor.current = null;
      });
  }, []);

  // Doctors for the chosen department.
  useEffect(() => {
    setDoctor(null);
    setDoctors(null);
    if (!departmentId) return;
    let ignore = false;
    doctorsApi
      .list({ department: departmentId })
      .then(({ data }) => {
        if (ignore) return;
        setDoctors(data);
        const wanted = data.find((d) => String(d.id) === preselectDoctor.current);
        preselectDoctor.current = null;
        if (wanted) setDoctor(wanted);
      })
      .catch((err) => !ignore && toast.error(getErrorMessage(err)));
    return () => {
      ignore = true;
    };
  }, [departmentId]);

  const loadSlots = useCallback(async (doctorId, day) => {
    setSlots(null);
    setSlotsError('');
    setTime('');
    try {
      const { data } = await doctorsApi.slots(doctorId, day);
      setSlots(data.slots);
    } catch (err) {
      setSlotsError(getErrorMessage(err, 'Could not load free slots.'));
    }
  }, []);

  useEffect(() => {
    if (doctor && date) loadSlots(doctor.id, date);
  }, [doctor, date, loadSlots]);

  // The next few weeks, only on days this doctor works.
  const dates = useMemo(() => {
    if (!doctor) return [];
    const days = new Set(doctor.availability.map((a) => a.weekday));
    return Array.from({ length: DAYS_SHOWN }, (_, i) => addDaysISO(i)).filter((d) => days.has(backendWeekday(d)));
  }, [doctor]);

  const chooseDoctor = (d) => {
    setDoctor(d);
    setDate('');
    setSlots(null);
    setTime('');
  };

  const handleBook = async () => {
    setSubmitting(true);
    try {
      await appointmentsApi.create({
        doctor: doctor.id,
        date,
        start_time: time,
        reason,
        ...(isStaff && { patient: patient.id }),
      });
      const who = isStaff ? `${patient.full_name} is booked` : 'Booked';
      toast.success(`${who} with Dr. ${doctor.name} on ${formatDay(date)} at ${formatTime(time)}.`);
      navigate(isStaff ? '/dashboard/appointments' : '/dashboard/patient');
    } catch (err) {
      toast.error(getErrorMessage(err, 'Could not book this slot.'));
      // The slot may have just been taken: refresh the list.
      loadSlots(doctor.id, date);
      setSubmitting(false);
    }
  };

  const offset = isStaff ? 1 : 0;

  if (loading) return <PageLoader />;
  if (error) return <ErrorState message={error} onRetry={reload} />;

  return (
    <>
      <PageHeader
        title="Book an appointment"
        subtitle={
          isStaff
            ? 'Choose the patient, then a doctor and a free time slot. Bookings made here are confirmed straight away.'
            : 'Choose a department, a doctor and a free time slot.'
        }
      />

      <Row className="g-4">
        <Col lg={8}>
          {isStaff && (
            <Step number={1} title="Patient">
              <PatientPicker
                selected={patient}
                onSelect={setPatient}
                onAdd={() => setAddingPatient(true)}
              />
            </Step>
          )}
          <Step number={offset + 1} title="Department">
            <Form.Select
              value={departmentId}
              onChange={(e) => setDepartmentId(e.target.value)}
              aria-label="Department"
            >
              <option value="">Choose a department</option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                  {d.doctor_count ? ` (${d.doctor_count} doctor${d.doctor_count > 1 ? 's' : ''})` : ''}
                </option>
              ))}
            </Form.Select>
          </Step>

          <Step number={offset + 2} title="Doctor" muted={!departmentId}>
            {!departmentId ? (
              <p className="text-muted mb-0">Pick a department first.</p>
            ) : doctors === null ? (
              <PageLoader label="Finding doctors..." />
            ) : doctors.length === 0 ? (
              <EmptyState icon={FaUserMd} title="No doctors available in this department yet" />
            ) : (
              <Row className="g-3">
                {doctors.map((d) => (
                  <Col md={6} key={d.id}>
                    <button
                      type="button"
                      className={`choice-card ${doctor?.id === d.id ? 'selected' : ''}`}
                      onClick={() => chooseDoctor(d)}
                    >
                      <div className="d-flex justify-content-between align-items-start gap-2">
                        <div>
                          <div className="fw-bold">Dr. {d.name}</div>
                          <div className="text-muted small">{d.qualification || d.department.name}</div>
                        </div>
                        <span className="fee">{formatMoney(d.consultation_fee)}</span>
                      </div>
                      <div className="small text-muted mt-2">
                        {d.experience_years} yrs experience · {d.slot_minutes}-min visits
                      </div>
                      <div className="small mt-1">{workingDays(d)}</div>
                    </button>
                  </Col>
                ))}
              </Row>
            )}
          </Step>

          <Step number={offset + 3} title="Date and time" muted={!doctor}>
            {!doctor ? (
              <p className="text-muted mb-0">Pick a doctor first.</p>
            ) : dates.length === 0 ? (
              <EmptyState icon={FaCalendarTimes} title="This doctor has no working hours set yet" />
            ) : (
              <>
                <div className="date-strip mb-3">
                  {dates.map((d) => (
                    <button
                      type="button"
                      key={d}
                      className={`date-chip ${date === d ? 'selected' : ''}`}
                      onClick={() => setDate(d)}
                    >
                      {formatDay(d)}
                    </button>
                  ))}
                </div>

                {!date ? (
                  <p className="text-muted mb-0">Choose a date to see free slots.</p>
                ) : slotsError ? (
                  <ErrorState message={slotsError} onRetry={() => loadSlots(doctor.id, date)} />
                ) : slots === null ? (
                  <PageLoader label="Checking free slots..." />
                ) : slots.length === 0 ? (
                  <EmptyState icon={FaCalendarTimes} title="No free slots on this day">
                    Try another date.
                  </EmptyState>
                ) : (
                  <div className="slot-grid">
                    {slots.map((s) => (
                      <button
                        type="button"
                        key={s}
                        className={`slot ${time === s ? 'selected' : ''}`}
                        onClick={() => setTime(s)}
                      >
                        {formatTime(s)}
                      </button>
                    ))}
                  </div>
                )}
              </>
            )}
          </Step>
        </Col>

        <Col lg={4}>
          <Card className="panel booking-summary">
            <Card.Header>{isStaff ? 'Booking' : 'Your booking'}</Card.Header>
            <Card.Body>
              <dl className="detail-list">
                {isStaff && (
                  <>
                    <dt>Patient</dt>
                    <dd>{patient ? patient.full_name || patient.email : '—'}</dd>
                  </>
                )}
                <dt>Doctor</dt>
                <dd>{doctor ? `Dr. ${doctor.name}` : '—'}</dd>
                <dt>Department</dt>
                <dd>{doctor?.department.name || departments.find((d) => String(d.id) === departmentId)?.name || '—'}</dd>
                <dt>When</dt>
                <dd>{date && time ? `${formatDay(date)}, ${formatTime(time)}` : '—'}</dd>
                <dt>Consultation fee</dt>
                <dd>{doctor ? formatMoney(doctor.consultation_fee) : '—'}</dd>
              </dl>
              <Form.Group className="mb-3" controlId="reason">
                <Form.Label>Reason for visit (optional)</Form.Label>
                <Form.Control
                  as="textarea"
                  rows={2}
                  maxLength={255}
                  placeholder="e.g. Chest pain for 2 days"
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                />
              </Form.Group>
              <Button
                className="w-100"
                size="lg"
                disabled={!time || submitting || (isStaff && !patient)}
                onClick={handleBook}
              >
                {submitting ? <Spinner size="sm" animation="border" /> : 'Confirm booking'}
              </Button>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {isStaff && (
        <PatientFormModal
          show={addingPatient}
          onHide={() => setAddingPatient(false)}
          onCreated={handlePatientAdded}
        />
      )}
    </>
  );
}
