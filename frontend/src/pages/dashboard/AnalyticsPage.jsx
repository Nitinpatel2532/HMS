import { useCallback, useMemo, useState } from 'react';
import { Button, ButtonGroup, Card, Col, Row, Table, ToggleButton } from 'react-bootstrap';
import {
  FaCalendarCheck,
  FaCalendarTimes,
  FaHourglassHalf,
  FaRupeeSign,
  FaTable,
  FaUserMd,
  FaUsers,
} from 'react-icons/fa';
import { analyticsApi } from '../../api/endpoints';
import { BarChart, BarList } from '../../components/dashboard/charts';
import { ErrorState, PageHeader, StatCard } from '../../components/dashboard/common';
import PageLoader from '../../components/PageLoader';
import { formatDate, formatMoney } from '../../utils/format';
import useApi from '../../utils/useApi';
import usePageTitle from '../../utils/usePageTitle';

const RANGES = [
  { days: 7, label: '7 days' },
  { days: 30, label: '30 days' },
  { days: 90, label: '90 days' },
  { days: 365, label: '1 year' },
];

const shortMoney = (v) => (v >= 100000 ? `₹${(v / 100000).toFixed(v >= 1000000 ? 0 : 1)}L` : v >= 1000 ? `₹${Math.round(v / 1000)}k` : `₹${v}`);

/** Daily rows -> chart buckets: days for 7/30, weeks for 90, months for a year. */
function bucketize(series, days) {
  const unit = days <= 30 ? 'day' : days <= 90 ? 'week' : 'month';
  const buckets = [];
  series.forEach((row, i) => {
    const date = new Date(`${row.date}T00:00:00`);
    let key;
    if (unit === 'day') key = row.date;
    else if (unit === 'week') key = `w${Math.floor(i / 7)}`;
    else key = `${date.getFullYear()}-${date.getMonth()}`;
    let bucket = buckets[buckets.length - 1];
    if (!bucket || bucket.key !== key) {
      bucket = { key, start: row.date, end: row.date, appointments: 0, completed: 0, revenue: 0 };
      buckets.push(bucket);
    }
    bucket.end = row.date;
    bucket.appointments += row.appointments;
    bucket.completed += row.completed;
    bucket.revenue += Number(row.revenue);
  });
  return buckets.map((b) => {
    const label =
      unit === 'month'
        ? formatDate(b.start, { month: 'short', year: '2-digit' })
        : formatDate(b.start, { day: 'numeric', month: 'short' });
    const title =
      unit === 'day'
        ? formatDate(b.start, { weekday: 'short', day: 'numeric', month: 'short' })
        : unit === 'week'
          ? `${formatDate(b.start, { day: 'numeric', month: 'short' })} – ${formatDate(b.end, { day: 'numeric', month: 'short' })}`
          : formatDate(b.start, { month: 'long', year: 'numeric' });
    return { ...b, label, title };
  });
}

function ChartCard({ title, subtitle, rows, valueKey, formatValue, formatTick }) {
  const [asTable, setAsTable] = useState(false);
  const data = rows.map((r) => ({ key: r.key, label: r.label, title: r.title, value: r[valueKey] }));
  return (
    <Card className="panel h-100">
      <Card.Header className="d-flex justify-content-between align-items-center">
        <span>
          {title}
          {subtitle && <span className="text-muted small fw-normal ms-2">{subtitle}</span>}
        </span>
        <Button
          size="sm"
          variant="link"
          className="p-0"
          onClick={() => setAsTable(!asTable)}
          aria-pressed={asTable}
        >
          <FaTable className="me-1" />
          {asTable ? 'Chart' : 'Table'}
        </Button>
      </Card.Header>
      <Card.Body>
        {asTable ? (
          <div className="chart-table">
            <Table size="sm" className="mb-0">
              <thead>
                <tr>
                  <th>Period</th>
                  <th className="text-end">{title}</th>
                </tr>
              </thead>
              <tbody>
                {data.map((d) => (
                  <tr key={d.key}>
                    <td>{d.title}</td>
                    <td className="text-end">{formatValue(d.value)}</td>
                  </tr>
                ))}
              </tbody>
            </Table>
          </div>
        ) : (
          <BarChart data={data} formatValue={formatValue} formatTick={formatTick} ariaLabel={title} />
        )}
      </Card.Body>
    </Card>
  );
}

export default function AnalyticsPage() {
  usePageTitle('Analytics');
  const [days, setDays] = useState(30);
  const request = useCallback(() => analyticsApi.summary(days), [days]);
  const { data, loading, error, reload } = useApi(request);
  const buckets = useMemo(() => (data ? bucketize(data.series, data.days) : []), [data]);

  const t = data?.totals;
  const methodRows = data
    ? [
        { key: 'CASH', name: 'Cash', value: Number(data.payment_methods.CASH) },
        { key: 'UPI', name: 'UPI', value: Number(data.payment_methods.UPI) },
        { key: 'CARD', name: 'Card', value: Number(data.payment_methods.CARD) },
      ]
    : [];
  const unit = days <= 30 ? 'per day' : days <= 90 ? 'per week' : 'per month';

  return (
    <>
      <PageHeader
        title="Analytics"
        subtitle={data ? `${formatDate(data.start)} – ${formatDate(data.end)}` : 'How the hospital is doing.'}
        actions={
          <ButtonGroup aria-label="Time range">
            {RANGES.map((r) => (
              <ToggleButton
                key={r.days}
                id={`range-${r.days}`}
                type="radio"
                variant="outline-primary"
                size="sm"
                name="range"
                value={r.days}
                checked={days === r.days}
                onChange={() => setDays(r.days)}
              >
                {r.label}
              </ToggleButton>
            ))}
          </ButtonGroup>
        }
      />

      {loading && !data ? (
        <PageLoader label="Crunching numbers..." />
      ) : error ? (
        <ErrorState message={error} onRetry={reload} />
      ) : (
        <div className={loading ? 'is-refreshing' : ''}>
          <Row className="g-3 mb-4">
            <Col sm={6} xl={3}>
              <StatCard label="Revenue collected" value={formatMoney(t.revenue)} icon={FaRupeeSign} tone="success" />
            </Col>
            <Col sm={6} xl={3}>
              <StatCard
                label={`Appointments · ${t.completed} completed`}
                value={t.appointments}
                icon={FaCalendarCheck}
              />
            </Col>
            <Col sm={6} xl={3}>
              <StatCard label={`Patients · ${t.new_patients} new`} value={t.patients} icon={FaUsers} tone="info" />
            </Col>
            <Col sm={6} xl={3}>
              <StatCard label="Unpaid bills (all time)" value={formatMoney(t.unpaid)} icon={FaHourglassHalf} tone="secondary" />
            </Col>
          </Row>

          <Row className="g-4 mb-4">
            <Col lg={6}>
              <ChartCard
                title="Appointments"
                subtitle={unit}
                rows={buckets}
                valueKey="appointments"
                formatValue={(v) => `${v} ${v === 1 ? 'appointment' : 'appointments'}`}
                formatTick={String}
              />
            </Col>
            <Col lg={6}>
              <ChartCard
                title="Revenue"
                subtitle={unit}
                rows={buckets}
                valueKey="revenue"
                formatValue={formatMoney}
                formatTick={shortMoney}
              />
            </Col>
          </Row>

          <Row className="g-4">
            <Col lg={5}>
              <Card className="panel h-100">
                <Card.Header>Busiest departments</Card.Header>
                <Card.Body>
                  <BarList
                    rows={data.departments.map((d) => ({
                      key: d.name,
                      name: d.name,
                      value: d.appointments,
                      detail: `${d.completed} done`,
                    }))}
                    formatValue={(v) => `${v} visits`}
                    empty="No appointments in this period."
                  />
                </Card.Body>
              </Card>
            </Col>
            <Col lg={4}>
              <Card className="panel h-100">
                <Card.Header>Top doctors</Card.Header>
                {data.top_doctors.length ? (
                  <Table className="data-table align-middle mb-0">
                    <thead>
                      <tr>
                        <th>Doctor</th>
                        <th className="text-end">Done</th>
                        <th className="text-end">Booked</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.top_doctors.map((d) => (
                        <tr key={d.id}>
                          <td>
                            <div className="fw-semibold">Dr. {d.name}</div>
                            <div className="text-muted small">{d.department}</div>
                          </td>
                          <td className="text-end fw-semibold">{d.completed}</td>
                          <td className="text-end">{d.appointments}</td>
                        </tr>
                      ))}
                    </tbody>
                  </Table>
                ) : (
                  <Card.Body className="text-muted small">
                    <FaUserMd className="me-1" /> No visits in this period.
                  </Card.Body>
                )}
              </Card>
            </Col>
            <Col lg={3}>
              <Card className="panel h-100">
                <Card.Header>Payments by method</Card.Header>
                <Card.Body>
                  <BarList rows={methodRows} formatValue={formatMoney} empty="No payments in this period." />
                  <hr />
                  <div className="small text-muted">
                    <FaCalendarTimes className="me-1" />
                    {t.cancelled} cancelled {t.cancelled === 1 ? 'appointment' : 'appointments'} · {t.active_doctors} active
                    doctors
                  </div>
                </Card.Body>
              </Card>
            </Col>
          </Row>
        </div>
      )}
    </>
  );
}
