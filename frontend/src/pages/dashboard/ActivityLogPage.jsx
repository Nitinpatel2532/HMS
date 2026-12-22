import { useMemo, useState } from 'react';
import { Badge, ButtonGroup, Card, Form, Table, ToggleButton } from 'react-bootstrap';
import { FaHistory } from 'react-icons/fa';
import { auditApi } from '../../api/endpoints';
import { ROLE_LABELS } from '../../auth/roles';
import { EmptyState, ErrorState, PageHeader } from '../../components/dashboard/common';
import Pager from '../../components/dashboard/Pager';
import PageLoader from '../../components/PageLoader';
import { addDaysISO, todayISO } from '../../utils/format';
import useApi from '../../utils/useApi';
import useDebounced from '../../utils/useDebounced';
import usePagedApi from '../../utils/usePagedApi';
import usePageTitle from '../../utils/usePageTitle';

const PERIODS = [
  { value: '0', label: 'Today' },
  { value: '6', label: '7 days' },
  { value: '29', label: '30 days' },
  { value: 'all', label: 'All' },
];

// Actions worth noticing at a glance.
const WARNING_ACTIONS = new Set(['auth.login_failed', 'patient.deleted', 'report.deleted', 'department.deleted', 'invoice.cancelled']);

function formatWhen(value) {
  const date = new Date(value);
  const day = date.toDateString() === new Date().toDateString()
    ? 'Today'
    : date.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
  const time = date.toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit' });
  return { day, time };
}

export default function ActivityLogPage() {
  usePageTitle('Activity log');
  const [period, setPeriod] = useState('6');
  const [group, setGroup] = useState('');
  const [search, setSearch] = useState('');
  const term = useDebounced(search.trim());
  const { data: groups } = useApi(auditApi.groups);

  const params = useMemo(
    () => ({
      group: group || undefined,
      search: term || undefined,
      ...(period === 'all' ? {} : { date_from: addDaysISO(-Number(period)), date_to: todayISO() }),
    }),
    [group, term, period],
  );
  const { rows, count, page, pageSize, setPage, loading, error, reload } = usePagedApi(auditApi.list, params, 25);

  return (
    <>
      <PageHeader title="Activity log" subtitle="Who did what in the system: sign-ins, bookings, bills, reports and settings." />

      <Card className="panel">
        <Card.Header className="d-flex flex-wrap gap-2 align-items-center justify-content-between">
          <ButtonGroup size="sm" aria-label="Period">
            {PERIODS.map((p) => (
              <ToggleButton
                key={p.value}
                id={`activity-period-${p.value}`}
                type="radio"
                variant="outline-primary"
                name="activity-period"
                value={p.value}
                checked={period === p.value}
                onChange={(e) => setPeriod(e.currentTarget.value)}
              >
                {p.label}
              </ToggleButton>
            ))}
          </ButtonGroup>
          <div className="d-flex gap-2 flex-wrap">
            <Form.Select size="sm" value={group} onChange={(e) => setGroup(e.target.value)} aria-label="Area" className="filter-input">
              <option value="">Everything</option>
              {(groups || []).map((g) => (
                <option key={g.value} value={g.value}>
                  {g.label}
                </option>
              ))}
            </Form.Select>
            <Form.Control
              size="sm"
              type="search"
              placeholder="Search person or details"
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
          <div className={`table-responsive ${loading ? 'is-refreshing' : ''}`}>
            <Table hover className="data-table activity-table align-middle mb-0">
              <thead>
                <tr>
                  <th>When</th>
                  <th>Who</th>
                  <th>What</th>
                  <th>Details</th>
                  <th className="d-none d-xl-table-cell">IP</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((entry) => {
                  const when = formatWhen(entry.created_at);
                  return (
                    <tr key={entry.id}>
                      {/* Phones: one stacked cell per entry. */}
                      <td className="d-md-none">
                        <div className="d-flex justify-content-between gap-2">
                          <span className={`activity-action ${WARNING_ACTIONS.has(entry.action) ? 'is-warning' : ''}`}>
                            {entry.action_label}
                          </span>
                          <span className="text-muted small activity-when">
                            {when.day}, {when.time}
                          </span>
                        </div>
                        <div className="mt-1">{entry.summary}</div>
                        <div className="text-muted small">
                          {entry.actor_name || entry.actor_email || 'System'}
                          {entry.actor_role && ` · ${ROLE_LABELS[entry.actor_role] || entry.actor_role}`}
                        </div>
                      </td>
                      <td className="activity-when d-none d-md-table-cell">
                        <div className="fw-semibold">{when.time}</div>
                        <div className="text-muted small">{when.day}</div>
                      </td>
                      <td className="d-none d-md-table-cell">
                        <div className="fw-semibold">{entry.actor_name || entry.actor_email || 'System'}</div>
                        <div className="text-muted small">
                          {entry.actor_role ? (
                            <Badge bg="light" text="dark">
                              {ROLE_LABELS[entry.actor_role] || entry.actor_role}
                            </Badge>
                          ) : entry.actor_email ? (
                            'Not signed in'
                          ) : (
                            'Automatic'
                          )}
                        </div>
                      </td>
                      <td className="d-none d-md-table-cell">
                        <span className={`activity-action ${WARNING_ACTIONS.has(entry.action) ? 'is-warning' : ''}`}>
                          {entry.action_label}
                        </span>
                      </td>
                      <td className="d-none d-md-table-cell">{entry.summary}</td>
                      <td className="d-none d-xl-table-cell text-muted small">{entry.ip_address || '—'}</td>
                    </tr>
                  );
                })}
              </tbody>
            </Table>
          </div>
        ) : (
          <EmptyState icon={FaHistory} title="Nothing recorded for these filters">
            Activity is recorded from Phase 3 onwards.
          </EmptyState>
        )}
        <Pager page={page} pageSize={pageSize} count={count} onPage={setPage} disabled={loading} noun="entries" />
      </Card>
    </>
  );
}
