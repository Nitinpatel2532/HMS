import { Button, Card, Table } from 'react-bootstrap';
import { FaFileDownload, FaFileInvoice } from 'react-icons/fa';
import { invoicesApi } from '../../api/endpoints';
import { EmptyState, ErrorState, PageHeader } from '../../components/dashboard/common';
import InvoiceStatusBadge from '../../components/dashboard/InvoiceStatusBadge';
import PageLoader from '../../components/PageLoader';
import { downloadFile } from '../../utils/download';
import { formatDate, formatMoney } from '../../utils/format';
import useApi from '../../utils/useApi';
import usePageTitle from '../../utils/usePageTitle';

export default function MyBillsPage() {
  usePageTitle('My bills');
  const { data, loading, error, reload } = useApi(invoicesApi.list);

  return (
    <>
      <PageHeader title="My bills" subtitle="Bills from your visits. Pay at the hospital reception." />
      <Card className="panel">
        {loading ? (
          <PageLoader />
        ) : error ? (
          <div className="p-3">
            <ErrorState message={error} onRetry={reload} />
          </div>
        ) : data.length ? (
          <div className="table-responsive">
            <Table hover className="data-table align-middle mb-0">
              <thead>
                <tr>
                  <th>Bill</th>
                  <th>For</th>
                  <th className="text-end">Total</th>
                  <th>Status</th>
                  <th className="text-end">Download</th>
                </tr>
              </thead>
              <tbody>
                {data.map((i) => (
                  <tr key={i.id}>
                    <td className="text-nowrap">
                      <div className="fw-semibold">{i.number}</div>
                      <div className="text-muted small">{formatDate(i.created_at)}</div>
                    </td>
                    <td>
                      {i.visit ? `Dr. ${i.visit.doctor_name} · ${i.visit.department_name}` : i.items[0]?.description}
                      <div className="text-muted small">
                        {i.items.length} {i.items.length === 1 ? 'charge' : 'charges'}
                      </div>
                    </td>
                    <td className="text-end fw-semibold text-nowrap">{formatMoney(i.total)}</td>
                    <td>
                      <InvoiceStatusBadge status={i.status} />
                    </td>
                    <td className="text-end">
                      {i.status !== 'CANCELLED' && (
                        <Button
                          size="sm"
                          variant="outline-primary"
                          onClick={() => downloadFile(() => invoicesApi.pdf(i.id), `${i.number}.pdf`)}
                        >
                          <FaFileDownload className="me-1" />
                          {i.status === 'PAID' ? 'Receipt' : 'Bill'}
                        </Button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          </div>
        ) : (
          <EmptyState icon={FaFileInvoice} title="No bills yet" />
        )}
      </Card>
    </>
  );
}
