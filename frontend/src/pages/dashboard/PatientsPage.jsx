import { useMemo, useState } from 'react';
import { Badge, Button, Card, Form, Modal, Spinner, Table } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { FaCalendarPlus, FaFileMedical, FaTrashAlt, FaUserPlus, FaUserSlash } from 'react-icons/fa';
import { Link } from 'react-router-dom';
import { patientsApi } from '../../api/endpoints';
import { ROLES } from '../../auth/roles';
import { useAuth } from '../../auth/useAuth';
import { EmptyState, ErrorState, PageHeader } from '../../components/dashboard/common';
import LabReportsPanel from '../../components/dashboard/LabReportsPanel';
import Pager from '../../components/dashboard/Pager';
import PatientFormModal from '../../components/dashboard/PatientFormModal';
import PageLoader from '../../components/PageLoader';
import { GENDERS } from '../../utils/constants';
import { getErrorMessage } from '../../utils/errors';
import { formatDate } from '../../utils/format';
import useDebounced from '../../utils/useDebounced';
import usePagedApi from '../../utils/usePagedApi';
import usePageTitle from '../../utils/usePageTitle';

const GENDER_LABELS = Object.fromEntries(GENDERS.map((g) => [g.value, g.label]));

export default function PatientsPage() {
  usePageTitle('Patients');
  const { user } = useAuth();
  const canDelete = user.role === ROLES.ADMIN;
  const [search, setSearch] = useState('');
  const term = useDebounced(search.trim());
  const params = useMemo(() => ({ search: term }), [term]);
  const { rows, count, page, pageSize, setPage, loading, error, reload } = usePagedApi(patientsApi.list, params);

  const [toDelete, setToDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);
  const [adding, setAdding] = useState(false);
  const [reportsFor, setReportsFor] = useState(null);

  const confirmDelete = async () => {
    setDeleting(true);
    try {
      await patientsApi.remove(toDelete.id);
      reload();
      toast.success(`${toDelete.full_name || toDelete.email} was removed.`);
      setToDelete(null);
    } catch (err) {
      toast.error(getErrorMessage(err, 'Could not delete this patient.'));
    } finally {
      setDeleting(false);
    }
  };

  return (
    <>
      <PageHeader
        title="Patients"
        subtitle="Everyone registered as a patient, online or at the desk."
        actions={
          <Button onClick={() => setAdding(true)}>
            <FaUserPlus className="me-2" />
            Add patient
          </Button>
        }
      />

      <Card className="panel">
        <Card.Header className="d-flex justify-content-between align-items-center gap-2 flex-wrap">
          <span>
            {rows ? `${count.toLocaleString('en-IN')} ${count === 1 ? 'patient' : 'patients'}${term ? ' found' : ''}` : 'Patients'}
          </span>
          <Form.Control
            size="sm"
            type="search"
            placeholder="Search name, email or phone"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="filter-input"
          />
        </Card.Header>

        {loading && !rows ? (
          <PageLoader />
        ) : error ? (
          <div className="p-3">
            <ErrorState message={error} onRetry={reload} />
          </div>
        ) : rows.length ? (
          <div className={`table-responsive ${loading ? 'is-refreshing' : ''}`}>
            <Table hover className="data-table align-middle mb-0">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Mobile</th>
                  <th className="d-none d-lg-table-cell">Age / Gender</th>
                  <th className="d-none d-md-table-cell">Registered</th>
                  <th className="d-none d-md-table-cell">Portal</th>
                  <th className="text-end">Actions</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((p) => (
                  <tr key={p.id}>
                    <td className="fw-semibold">{p.full_name || '—'}</td>
                    <td>{p.email}</td>
                    <td>{p.phone || '—'}</td>
                    <td className="d-none d-lg-table-cell">
                      {[p.age != null && `${p.age} yrs`, GENDER_LABELS[p.gender]].filter(Boolean).join(', ') || '—'}
                    </td>
                    <td className="d-none d-md-table-cell">{formatDate(p.date_joined)}</td>
                    <td className="d-none d-md-table-cell">
                      {p.is_email_verified ? (
                        <Badge bg="success">Active</Badge>
                      ) : (
                        <Badge bg="light" text="dark" title="Has not signed in yet">
                          Not signed in
                        </Badge>
                      )}
                    </td>
                    <td className="text-end text-nowrap">
                      <Button
                        as={Link}
                        to={`/dashboard/book?patient=${p.id}`}
                        variant="outline-primary"
                        size="sm"
                        className="me-1"
                      >
                        <FaCalendarPlus className="me-1" /> Book
                      </Button>
                      <Button
                        variant="outline-secondary"
                        size="sm"
                        className="me-1"
                        onClick={() => setReportsFor(p)}
                        aria-label={`Lab reports for ${p.full_name || p.email}`}
                        title="Lab reports"
                      >
                        <FaFileMedical />
                      </Button>
                      {canDelete && (
                        <Button
                          variant="outline-danger"
                          size="sm"
                          onClick={() => setToDelete(p)}
                          aria-label={`Delete ${p.email}`}
                        >
                          <FaTrashAlt />
                        </Button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          </div>
        ) : (
          <EmptyState icon={FaUserSlash} title={term ? 'No patients match your search' : 'No patients yet'} />
        )}
        <Pager page={page} pageSize={pageSize} count={count} onPage={setPage} disabled={loading} noun="patients" />
      </Card>

      <PatientFormModal
        show={adding}
        onHide={() => setAdding(false)}
        onCreated={() => {
          setAdding(false);
          if (page === 1) reload();
          else setPage(1);
        }}
      />

      <Modal show={Boolean(reportsFor)} onHide={() => setReportsFor(null)} centered size="lg">
        <Modal.Header closeButton>
          <Modal.Title>Lab reports · {reportsFor?.full_name || reportsFor?.email}</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {reportsFor && <LabReportsPanel patientId={reportsFor.id} bare />}
          {user.role === ROLES.RECEPTIONIST && (
            <p className="text-muted small mt-2 mb-0">Reception can add reports; doctors and the patient can open them.</p>
          )}
        </Modal.Body>
      </Modal>

      <Modal show={Boolean(toDelete)} onHide={() => !deleting && setToDelete(null)} centered>
        <Modal.Header closeButton>
          <Modal.Title>Delete patient?</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          This permanently removes <strong>{toDelete?.full_name || toDelete?.email}</strong> and all of their
          appointments.
        </Modal.Body>
        <Modal.Footer>
          <Button variant="outline-secondary" onClick={() => setToDelete(null)} disabled={deleting}>
            Cancel
          </Button>
          <Button variant="danger" onClick={confirmDelete} disabled={deleting}>
            {deleting ? <Spinner size="sm" animation="border" /> : 'Delete'}
          </Button>
        </Modal.Footer>
      </Modal>
    </>
  );
}
