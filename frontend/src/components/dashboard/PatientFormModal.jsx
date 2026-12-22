import { useState } from 'react';
import { Button, Col, Form, Modal, Row, Spinner } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { patientsApi } from '../../api/endpoints';
import { BLOOD_GROUPS, GENDERS } from '../../utils/constants';
import { getErrorMessage, getFieldErrors } from '../../utils/errors';
import { todayISO } from '../../utils/format';

const EMPTY = {
  first_name: '',
  last_name: '',
  email: '',
  phone: '',
  gender: '',
  date_of_birth: '',
  blood_group: '',
  address: '',
};

/** Register a walk-in patient (reception / admin). Calls onCreated(patient). */
export default function PatientFormModal({ show, onHide, onCreated }) {
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);

  const update = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    setErrors({ ...errors, [e.target.name]: undefined });
  };

  const close = () => {
    if (saving) return;
    setForm(EMPTY);
    setErrors({});
    onHide();
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = { ...form, date_of_birth: form.date_of_birth || null };
      const { data } = await patientsApi.create(payload);
      toast.success(`${data.full_name} was added.`);
      setForm(EMPTY);
      setErrors({});
      onCreated(data);
    } catch (err) {
      const fieldErrors = getFieldErrors(err);
      setErrors(fieldErrors);
      if (!Object.keys(fieldErrors).length) toast.error(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const field = (name, label, props = {}) => (
    <Form.Group className="mb-3" controlId={`patient-${name}`}>
      <Form.Label>{label}</Form.Label>
      <Form.Control name={name} value={form[name]} onChange={update} isInvalid={Boolean(errors[name])} {...props} />
      <Form.Control.Feedback type="invalid">{errors[name]}</Form.Control.Feedback>
    </Form.Group>
  );

  return (
    <Modal show={show} onHide={close} centered size="lg">
      <Form onSubmit={handleSubmit} noValidate>
        <Modal.Header closeButton>
          <Modal.Title>Add patient</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <Row>
            <Col sm={6}>{field('first_name', 'First name', { required: true, autoFocus: true })}</Col>
            <Col sm={6}>{field('last_name', 'Last name', { required: true })}</Col>
            <Col sm={6}>{field('phone', 'Mobile number', { type: 'tel', required: true, placeholder: '98765 43210' })}</Col>
            <Col sm={6}>{field('email', 'Email', { type: 'email', required: true })}</Col>
            <Col sm={4}>
              <Form.Group className="mb-3" controlId="patient-gender">
                <Form.Label>Gender</Form.Label>
                <Form.Select name="gender" value={form.gender} onChange={update} isInvalid={Boolean(errors.gender)}>
                  <option value="">Not set</option>
                  {GENDERS.map((g) => (
                    <option key={g.value} value={g.value}>
                      {g.label}
                    </option>
                  ))}
                </Form.Select>
              </Form.Group>
            </Col>
            <Col sm={4}>{field('date_of_birth', 'Date of birth', { type: 'date', max: todayISO() })}</Col>
            <Col sm={4}>
              <Form.Group className="mb-3" controlId="patient-blood">
                <Form.Label>Blood group</Form.Label>
                <Form.Select name="blood_group" value={form.blood_group} onChange={update}>
                  <option value="">Not set</option>
                  {BLOOD_GROUPS.map((b) => (
                    <option key={b}>{b}</option>
                  ))}
                </Form.Select>
              </Form.Group>
            </Col>
            <Col xs={12}>{field('address', 'Address', { maxLength: 255 })}</Col>
          </Row>
          <p className="text-muted small mb-0">
            No password is needed. If the patient wants to use the online portal later, they can set one with
            &ldquo;Forgot password&rdquo; on the login page.
          </p>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="outline-secondary" onClick={close} disabled={saving}>
            Cancel
          </Button>
          <Button type="submit" disabled={saving}>
            {saving ? <Spinner size="sm" animation="border" /> : 'Add patient'}
          </Button>
        </Modal.Footer>
      </Form>
    </Modal>
  );
}
