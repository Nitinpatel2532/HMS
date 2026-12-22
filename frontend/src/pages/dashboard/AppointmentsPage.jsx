import { useCallback, useMemo, useState } from 'react';
import { ButtonGroup, Card, Form, ToggleButton } from 'react-bootstrap';
import { FaCalendarTimes } from 'react-icons/fa';
import { appointmentsApi, departmentsApi, doctorsApi } from '../../api/endpoints';
import { ROLES } from '../../auth/roles';
import { useAuth } from '../../auth/useAuth';
import AppointmentsTable from '../../components/dashboard/AppointmentsTable';
import { EmptyState, ErrorState, PageHeader } from '../../components/dashboard/common';
import Pager from '../../components/dashboard/Pager';
import PageLoader from '../../components/PageLoader';
import { STATUS } from '../../utils/constants';
import useApi from '../../utils/useApi';
import useDebounced from '../../utils/useDebounced';
import usePagedApi from '../../utils/usePagedApi';
import useAppointmentActions from '../../utils/useAppointmentActions';
import usePageTitle from '../../utils/usePageTitle';
import { visitLinksFor } from '../../utils/visits';

const WHEN = [
  { value: 'upcoming', label: 'Upcoming' },
  { value: 'today', label: 'Today' },
  { value: 'past', label: 'Past' },
  { value: 'all', label: 'All' },
];

const noFilterLists = () => Promise.resolve({ data: { departments: [], doctors: [] } });

export default function AppointmentsPage() {
  usePageTitle('Appointments');
  const { user } = useAuth();
  const isDoctor = user.role === ROLES.DOCTOR;
  const [when, setWhen] = useState('upcoming');
  const [status, setStatus] = useState('');
  const [department, setDepartment] = useState('');
  const [doctor, setDoctor] = useState('');
  const [search, setSearch] = useState('');
  const term = useDebounced(search.trim());

  // Department and doctor dropdowns (not needed for a doctor's own list).
  const loadFilterLists = useCallback(async () => {
    const [departments, doctors] = await Promise.all([departmentsApi.list(), doctorsApi.listAll()]);
    return { data: { departments: departments.data, doctors: doctors.data } };
  }, []);
  const { data: lists } = useApi(isDoctor ? noFilterLists : loadFilterLists);

  const params = useMemo(
    () => ({
      scope: when === 'all' ? undefined : when,
      status: status || undefined,
      department: department || undefined,
      doctor: doctor || undefined,
      search: term || undefined,
    }),
    [when, status, department, doctor, term],
  );
  const { rows, count, page, pageSize, setPage, setRows, loading, error, reload } = usePagedApi(
    appointmentsApi.list,
    params,
  );
  const { changeStatus, busyId } = useAppointmentActions(setRows);

  const doctorsShown = (lists?.doctors || []).filter((d) => !department || String(d.department?.id) === department);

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
                <Form.Select
                  size="sm"
                  value={department}
                  onChange={(e) => {
                    setDepartment(e.target.value);
                    setDoctor('');
                  }}
                  aria-label="Department"
                  className="filter-input"
                >
                  <option value="">All departments</option>
                  {(lists?.departments || []).map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.name}
                    </option>
                  ))}
                </Form.Select>
                <Form.Select size="sm" value={doctor} onChange={(e) => setDoctor(e.target.value)} aria-label="Doctor" className="filter-input">
                  <option value="">All doctors</option>
                  {doctorsShown.map((d) => (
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

        {loading && !rows ? (
          <PageLoader />
        ) : error ? (
          <div className="p-3">
            <ErrorState message={error} onRetry={reload} />
          </div>
        ) : rows.length ? (
          <AppointmentsTable
            className={loading ? 'is-refreshing' : ''}
            appointments={rows}
            showPatient
            showDoctor={!isDoctor}
            onStatusChange={changeStatus}
            busyId={busyId}
            linkFor={(a) => visitLinksFor(user, a)}
          />
        ) : (
          <EmptyState icon={FaCalendarTimes} title="No appointments match these filters" />
        )}
        <Pager page={page} pageSize={pageSize} count={count} onPage={setPage} disabled={loading} noun="appointments" />
      </Card>
    </>
  );
}
