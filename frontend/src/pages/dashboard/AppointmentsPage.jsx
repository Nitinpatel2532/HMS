import { useMemo, useState } from 'react';
import { ButtonGroup, Card, Form, ToggleButton } from 'react-bootstrap';
import { FaCalendarTimes } from 'react-icons/fa';
import { appointmentsApi } from '../../api/endpoints';
import AppointmentsTable from '../../components/dashboard/AppointmentsTable';
import { EmptyState, ErrorState, PageHeader } from '../../components/dashboard/common';
import PageLoader from '../../components/PageLoader';
import { todayISO } from '../../utils/format';
import useApi from '../../utils/useApi';
import usePageTitle from '../../utils/usePageTitle';

const FILTERS = [
  { value: 'upcoming', label: 'Upcoming' },
  { value: 'today', label: 'Today' },
  { value: 'past', label: 'Past' },
  { value: 'all', label: 'All' },
];

export default function AppointmentsPage() {
  usePageTitle('Appointments');
  const { data, loading, error, reload } = useApi(appointmentsApi.list);
  const [when, setWhen] = useState('upcoming');
  const [department, setDepartment] = useState('');
  const [search, setSearch] = useState('');

  const departments = useMemo(() => [...new Set((data || []).map((a) => a.department))].sort(), [data]);

  const filtered = useMemo(() => {
    const today = todayISO();
    const term = search.trim().toLowerCase();
    return (data || [])
      .filter((a) => {
        if (when === 'upcoming') return a.date >= today;
        if (when === 'today') return a.date === today;
        if (when === 'past') return a.date < today;
        return true;
      })
      .filter((a) => !department || a.department === department)
      .filter(
        (a) =>
          !term ||
          a.patient_name?.toLowerCase().includes(term) ||
          a.patient_email?.toLowerCase().includes(term),
      )
      .sort((a, b) => (when === 'past' ? b.date.localeCompare(a.date) : a.date.localeCompare(b.date)));
  }, [data, when, department, search]);

  return (
    <>
      <PageHeader title="Appointments" subtitle="All appointments booked at the hospital." />

      <Card className="panel">
        <Card.Header className="d-flex flex-wrap gap-2 align-items-center justify-content-between">
          <ButtonGroup size="sm">
            {FILTERS.map((f) => (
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
            <Form.Select
              size="sm"
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              aria-label="Filter by department"
              className="filter-input"
            >
              <option value="">All departments</option>
              {departments.map((d) => (
                <option key={d}>{d}</option>
              ))}
            </Form.Select>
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
          <AppointmentsTable appointments={filtered} showPatient />
        ) : (
          <EmptyState icon={FaCalendarTimes} title="No appointments match these filters" />
        )}
      </Card>
    </>
  );
}
