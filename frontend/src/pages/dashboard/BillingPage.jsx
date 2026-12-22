import { useCallback, useMemo, useState } from 'react';
import { Button, ButtonGroup, Card, Col, Form, Row, Table, ToggleButton } from 'react-bootstrap';
import { FaFileDownload, FaFileInvoice, FaHourglassHalf, FaPlus, FaRupeeSign } from 'react-icons/fa';
import { Link } from 'react-router-dom';
import { invoicesApi } from '../../api/endpoints';
import { EmptyState, ErrorState, PageHeader, StatCard } from '../../components/dashboard/common';
import InvoiceStatusBadge from '../../components/dashboard/InvoiceStatusBadge';
import Pager from '../../components/dashboard/Pager';
import PageLoader from '../../components/PageLoader';
import { downloadFile } from '../../utils/download';
import { addDaysISO, formatDate, formatMoney, todayISO } from '../../utils/format';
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

const STATUSES = [
  { value: '', label: 'All' },
  { value: 'UNPAID', label: 'Unpaid' },
  { value: 'PAID', label: 'Paid' },
  { value: 'CANCELLED', label: 'Cancelled' },
];

export default function BillingPage() {
  usePageTitle('Billing');
  const [period, setPeriod] = useState('0');
  const [status, setStatus] = useState('');
  const [search, setSearch] = useState('');

  const term = useDebounced(search.trim());

  const dates = useMemo(
    () => (period === 'all' ? {} : { date_from: addDaysISO(-Number(period)), date_to: todayISO() }),
    [period],
  );
  const summaryRequest = useCallback(() => invoicesApi.summary({ ...dates, search: term || undefined }), [dates, term]);
  const { data: summary, loading: summaryLoading, error: summaryError, reload: reloadSummary } = useApi(summaryRequest);

  const params = useMemo(
    () => ({ ...dates, status: status || undefined, search: term || undefined }),
    [dates, status, term],
  );
  const { rows, count, page, pageSize, setPage, loading, error, reload } = usePagedApi(invoicesApi.list, params);

  const periodLabel = PERIODS.find((p) => p.value === period).label.toLowerCase();

  return (
    <>
      <PageHeader
        title="Billing"
        subtitle="Bills for visits and other charges. Payments are recorded here."
        actions={
          <Button as={Link} to="/dashboard/billing/new">
            <FaPlus className="me-2" />
            New bill
          </Button>
        }
      />

      <div className="d-flex flex-wrap gap-2 mb-3">
        <ButtonGroup aria-label="Period">
          {PERIODS.map((p) => (
            <ToggleButton
              key={p.value}
              id={`period-${p.value}`}
              type="radio"
              variant="outline-primary"
              size="sm"
              name="period"
              value={p.value}
              checked={period === p.value}
              onChange={(e) => setPeriod(e.currentTarget.value)}
            >
              {p.label}
            </ToggleButton>
          ))}
        </ButtonGroup>
      </div>

      {(summaryLoading && !summary) || (loading && !rows) ? (
        <PageLoader />
      ) : summaryError || error ? (
        <ErrorState
          message={summaryError || error}
          onRetry={() => {
            reloadSummary();
            reload();
          }}
        />
      ) : (
        <>
          <Row className="g-3 mb-4">
            <Col sm={4}>
              <StatCard
                label={`Collected (${periodLabel})`}
                value={formatMoney(summary.collected)}
                icon={FaRupeeSign}
                tone="success"
              />
            </Col>
            <Col sm={4}>
              <StatCard
                label={`${summary.unpaid_count} unpaid ${summary.unpaid_count === 1 ? 'bill' : 'bills'}`}
                value={formatMoney(summary.outstanding)}
                icon={FaHourglassHalf}
                tone="info"
              />
            </Col>
            <Col sm={4}>
              <StatCard label={`Bills (${periodLabel})`} value={summary.count} icon={FaFileInvoice} tone="secondary" />
            </Col>
          </Row>

          <Card className="panel">
            <Card.Header className="d-flex flex-wrap gap-2 justify-content-between align-items-center">
              <Form.Select
                size="sm"
                value={status}
                onChange={(e) => setStatus(e.target.value)}
                aria-label="Status"
                className="w-auto"
              >
                {STATUSES.map((s) => (
                  <option key={s.value} value={s.value}>
                    {s.label}
                  </option>
                ))}
              </Form.Select>
              <Form.Control
                size="sm"
                type="search"
                placeholder="Search bill no., patient or mobile"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="filter-input"
              />
            </Card.Header>
            {rows.length ? (
              <div className={`table-responsive ${loading ? 'is-refreshing' : ''}`}>
                <Table hover className="data-table align-middle mb-0">
                  <thead>
                    <tr>
                      <th>Bill</th>
                      <th>Patient</th>
                      <th className="d-none d-md-table-cell">Visit</th>
                      <th className="text-end">Total</th>
                      <th>Status</th>
                      <th className="text-end">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((i) => (
                      <tr key={i.id}>
                        <td className="text-nowrap">
                          <div className="fw-semibold">{i.number}</div>
                          <div className="text-muted small">{formatDate(i.created_at)}</div>
                        </td>
                        <td>
                          <div className="fw-semibold">{i.patient_name}</div>
                          <div className="text-muted small">{i.patient_phone}</div>
                        </td>
                        <td className="d-none d-md-table-cell">
                          {i.visit ? (
                            <>
                              Dr. {i.visit.doctor_name}
                              <div className="text-muted small">{i.visit.department_name}</div>
                            </>
                          ) : (
                            <span className="text-muted">—</span>
                          )}
                        </td>
                        <td className="text-end fw-semibold text-nowrap">{formatMoney(i.total)}</td>
                        <td>
                          <InvoiceStatusBadge status={i.status} />
                        </td>
                        <td className="text-end text-nowrap">
                          <Button as={Link} to={`/dashboard/billing/${i.id}`} size="sm" variant="outline-primary" className="me-1">
                            {i.status === 'UNPAID' ? 'Open' : 'View'}
                          </Button>
                          <Button
                            size="sm"
                            variant="outline-secondary"
                            aria-label={`Download ${i.number}`}
                            onClick={() => downloadFile(() => invoicesApi.pdf(i.id), `${i.number}.pdf`)}
                          >
                            <FaFileDownload />
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </Table>
              </div>
            ) : (
              <EmptyState icon={FaFileInvoice} title="No bills match">
                Bills are created from a visit (Appointments → Create bill) or with New bill.
              </EmptyState>
            )}
            <Pager page={page} pageSize={pageSize} count={count} onPage={setPage} disabled={loading} noun="bills" />
          </Card>
        </>
      )}
    </>
  );
}
