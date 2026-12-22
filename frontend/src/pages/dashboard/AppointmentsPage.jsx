import { useMemo, useState } from 'react';
import { ButtonGroup, Card, Form, ToggleButton } from 'react-bootstrap';
import { FaCalendarTimes } from 'react-icons/fa';
import { appointmentsApi } from '../../api/endpoints';
import { ROLES } from '../../auth/roles';
import { useAuth } from '../../auth/useAuth';
import AppointmentsTable from '../../components/dashboard/AppointmentsTable';
import { EmptyState, ErrorState, PageHeader } from '../../components/dashboard/common';
import PageLoader from '../../components/PageLoader';
import { STATUS } from '../../utils/constants';
import { todayISO } from '../../utils/format';
import useApi from '../../utils/useApi';
import useAppointmentActions from '../../utils/useAppointmentActions';
import usePageTitle from '../../utils/usePageTitle';
import { visitLinksFor } from '../../utils/visits';

const WHEN = [
  { value: 'upcoming', label: 'Upcoming' },
  { value: 'today', label: 'Today' },
  { value: 'past', label: 'Past' },
  { value: 'all', label: 'All' },
];

const unique = (items) => [...new Map(items.map((i) => [i.id, i])).values()].sort((a, b) => a.name.localeCompare(b.name));

export default function AppointmentsPage() {
  usePageTitle('Appointments');
  const { user } = useAuth();
  const isDoctor = user.role === ROLES.DOCTOR;
  const { data, setData, loading, error, reload } = useApi(appointmentsApi.list);
  const { changeStatus, busyId } = useAppointmentActions(setData);

  const [when, setWhen] = useState('upcoming');
  const [status, setStatus] = useState('');
  const [department, setDepartment] = useState('');
  const [doctor, setDoctor] = useState('');
  const [search, setSearch] = useState('');

  const departments = useMemo(
    () => unique((data || []).map((a) => ({ id: String(a.department), name: a.department_name }))),
    [data],
  );
  const doctors = useMemo(
    () => unique((data || []).map((a) => ({ id: String(a.doctor), name: a.doctor_name }))),
    [data],
  );

  const filtered = useMemo(() => {
    const today = todayISO();
    const term = search.trim().toLowerCase();
    const list = (data || []).filter((a) => {
      if (when === 'upcoming' && a.date < today) return false;
      if (when === 'today' && a.date !== today) return false;
      if (when === 'past' && a.date >= today) return false;
      if (status && a.status !== status) return false;
      if (department && String(a.department) !== department) return false;
      if (doctor && String(a.doctor) !== doctor) return false;
      if (term && ![a.patient_name, a.patient_email, a.patient_phone].some((v) => v?.toLowerCase().includes(term))) {
        return false;
      }
      return true;
    });
    const key = (a) => `${a.date} ${a.start_time}`;
    return list.sort((a, b) => (when === 'past' ? key(b).localeCompare(key(a)) : key(a).localeCompare(key(b))));
  }, [data, when, status, department, doctor, search]);

  return (
    <>
      <PageHeader
        title="Appointments"
        subtitle={isDoctor ? 'Everyone booked with you.' : 'All appointments booked at the hospital.'}
      />

      <Card className="panel">
        <Card.Header className="d-flex flex-wrap gap-2 align-items-center justify-content-between">
          <ButtonGroup size="sm">
            {WHEN.map((f) => (
              <ToggleButton
                key={f.value}
                id={`when-${f.value}`}
                type="radio"
                variant="outline-primary"
                name="when"
                value={f.value}
                checked={when === f.value}
                onChange={(e) => setWhen(e.currentTarget.value)}
              >
                {f.label}
              </ToggleButton>
            ))}
          </ButtonGroup>
          <div className="d-flex gap-2 flex-wrap">
            <Form.Select size="sm" value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Status" className="filter-input">
              <option value="">All statuses</option>
              {Object.entries(STATUS).map(([value, meta]) => (
                <option key={value} value={value}>
                  {meta.label}
                </option>
              ))}
            </Form.Select>
            {!isDoctor && (
              <>
                <Form.Select size="sm" value={department} onChange={(e) => setDepartment(e.target.value)} aria-label="Department" className="filter-input">
                  <option value="">All departments</option>
                  {departments.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.name}
                    </option>
                  ))}
                </Form.Select>
                <Form.Select size="sm" value={doctor} onChange={(e) => setDoctor(e.target.value)} aria-label="Doctor" className="filter-input">
                  <option value="">All doctors</option>
                  {doctors.map((d) => (
                    <option key={d.id} value={d.id}>
                      Dr. {d.name}
                    </option>
                  ))}
                </Form.Select>
              </>
            )}
            <Form.Control
              size="sm"
              type="search"
              placeholder="Search patient"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="filter-input"
            />
          </div>
        </Card.Header>

        {loading ? (
          <PageLoader />
        ) : error ? (
          <div className="p-3">
            <ErrorState message={error} onRetry={reload} />
          </div>
        ) : filtered.length ? (
          <AppointmentsTable
            appointments={filtered}
            showPatient
            showDoctor={!isDoctor}
            onStatusChange={changeStatus}
            busyId={busyId}
            linkFor={(a) => visitLinksFor(user, a)}
          />
        ) : (
          <EmptyState icon={FaCalendarTimes} title="No appointments match these filters" />
        )}
      </Card>
    </>
  );
}
