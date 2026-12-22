import { useState } from 'react';
import { Badge, Button, Card, Form, Modal, Spinner, Table } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { FaEdit, FaPlus, FaSitemap, FaTrashAlt } from 'react-icons/fa';
import { departmentsApi } from '../../api/endpoints';
import { EmptyState, ErrorState, PageHeader } from '../../components/dashboard/common';
import PageLoader from '../../components/PageLoader';
import { getErrorMessage, getFieldErrors } from '../../utils/errors';
import useApi from '../../utils/useApi';
import usePageTitle from '../../utils/usePageTitle';

function DepartmentModal({ department, onClose, onSaved }) {
  const editing = Boolean(department?.id);
  const [form, setForm] = useState({
    name: department?.name || '',
    description: department?.description || '',
  });
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const { data } = editing
        ? await departmentsApi.update(department.id, form)
        : await departmentsApi.create(form);
      toast.success(editing ? 'Department updated.' : `${data.name} added.`);
      onSaved({ doctor_count: department?.doctor_count ?? 0, ...data });
    } catch (err) {
      const fieldErrors = getFieldErrors(err);
      setErrors(fieldErrors);
      if (!Object.keys(fieldErrors).length) toast.error(getErrorMessage(err));
      setSaving(false);
    }
  };

  return (
    <Modal show onHide={onClose} centered>
      <Form onSubmit={handleSubmit}>
        <Modal.Header closeButton>
          <Modal.Title>{editing ? 'Edit department' : 'Add a department'}</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <Form.Group className="mb-3" controlId="dept-name">
            <Form.Label>Name</Form.Label>
            <Form.Control
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              isInvalid={Boolean(errors.name)}
              required
              autoFocus
            />
            <Form.Control.Feedback type="invalid">{errors.name}</Form.Control.Feedback>
          </Form.Group>
          <Form.Group controlId="dept-description">
            <Form.Label>Short description</Form.Label>
            <Form.Control
              value={form.description}
              maxLength={255}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
          </Form.Group>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="outline-secondary" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button type="submit" disabled={saving}>
            {saving ? <Spinner size="sm" animation="border" /> : 'Save'}
          </Button>
        </Modal.Footer>
      </Form>
    </Modal>
  );
}

export default function DepartmentsPage() {
  usePageTitle('Departments');
  const { data, setData, loading, error, reload } = useApi(departmentsApi.list);
  const [editing, setEditing] = useState(null);
  const [busyId, setBusyId] = useState(null);
  const [search, setSearch] = useState('');

  const upsert = (dept) =>
    setData((list) =>
      (list.some((d) => d.id === dept.id) ? list.map((d) => (d.id === dept.id ? dept : d)) : [...list, dept]).sort(
        (a, b) => a.name.localeCompare(b.name),
      ),
    );

  const toggle = async (dept) => {
    setBusyId(dept.id);
    try {
      const { data: updated } = await departmentsApi.update(dept.id, { is_active: !dept.is_active });
      upsert({ ...dept, ...updated });
      toast.success(updated.is_active ? `${updated.name} is active again.` : `${updated.name} is now hidden from patients.`);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusyId(null);
    }
  };

  const remove = async (dept) => {
    setBusyId(dept.id);
    try {
      await departmentsApi.remove(dept.id);
      setData((list) => list.filter((d) => d.id !== dept.id));
      toast.success(`${dept.name} deleted.`);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusyId(null);
    }
  };

  const term = search.trim().toLowerCase();
  const filtered = (data || []).filter((d) => !term || d.name.toLowerCase().includes(term));

  return (
    <>
      <PageHeader
        title="Departments"
        subtitle="Inactive departments are hidden from patients and from booking."
        actions={
          <Button onClick={() => setEditing({})}>
            <FaPlus className="me-2" />
            Add department
          </Button>
        }
      />

      <Card className="panel">
        <Card.Header className="d-flex justify-content-between align-items-center gap-2 flex-wrap">
          <span>{data ? `${data.length} departments` : 'Departments'}</span>
          <Form.Control
            size="sm"
            type="search"
            placeholder="Search departments"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="filter-input"
          />
        </Card.Header>
        {loading ? (
          <PageLoader />
        ) : error ? (
          <div className="p-3">
            <ErrorState message={error} onRetry={reload} />
          </div>
        ) : filtered.length === 0 ? (
          <EmptyState icon={FaSitemap} title="No departments found" />
        ) : (
          <div className="table-responsive">
            <Table hover className="data-table align-middle mb-0">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Doctors</th>
                  <th>Status</th>
                  <th className="text-end">Actions</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((d) => (
                  <tr key={d.id} className={d.is_active ? '' : 'row-inactive'}>
                    <td>
                      <div className="fw-semibold">{d.name}</div>
                      <div className="text-muted small">{d.description}</div>
                    </td>
                    <td>{d.doctor_count}</td>
                    <td>{d.is_active ? <Badge bg="success">Active</Badge> : <Badge bg="secondary">Inactive</Badge>}</td>
                    <td className="text-end text-nowrap">
                      <Button size="sm" variant="outline-secondary" className="me-1" onClick={() => setEditing(d)} aria-label={`Edit ${d.name}`}>
                        <FaEdit />
                      </Button>
                      <Button
                        size="sm"
                        variant={d.is_active ? 'outline-warning' : 'outline-success'}
                        className="me-1"
                        disabled={busyId === d.id}
                        onClick={() => toggle(d)}
                      >
                        {d.is_active ? 'Deactivate' : 'Activate'}
                      </Button>
                      {d.doctor_count === 0 && (
                        <Button
                          size="sm"
                          variant="outline-danger"
                          disabled={busyId === d.id}
                          onClick={() => remove(d)}
                          aria-label={`Delete ${d.name}`}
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
        )}
      </Card>

      {editing && (
        <DepartmentModal
          department={editing}
          onClose={() => setEditing(null)}
          onSaved={(dept) => {
            upsert(dept);
            setEditing(null);
          }}
        />
      )}
    </>
  );
}
