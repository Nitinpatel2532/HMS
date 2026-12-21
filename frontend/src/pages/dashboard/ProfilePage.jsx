import { useState } from 'react';
import { Button, Card, Col, Form, Row, Spinner } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { authApi } from '../../api/endpoints';
import { ROLE_LABELS } from '../../auth/roles';
import { useAuth } from '../../auth/useAuth';
import { PageHeader } from '../../components/dashboard/common';
import { getErrorMessage, getFieldErrors } from '../../utils/errors';
import { formatDate } from '../../utils/format';
import usePageTitle from '../../utils/usePageTitle';

export default function ProfilePage() {
  usePageTitle('My profile');
  const { user, updateUser } = useAuth();
  const [form, setForm] = useState({
    first_name: user.first_name,
    last_name: user.last_name,
    phone: user.phone,
  });
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);

  const update = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    setErrors({ ...errors, [e.target.name]: undefined });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const { data } = await authApi.updateMe(form);
      updateUser(data);
      toast.success('Profile saved.');
    } catch (err) {
      const fieldErrors = getFieldErrors(err);
      setErrors(fieldErrors);
      if (!Object.keys(fieldErrors).length) toast.error(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <>
      <PageHeader title="My profile" subtitle="Keep your contact details up to date." />
      <Row className="g-4">
        <Col lg={8}>
          <Card className="panel">
            <Card.Body className="p-4">
              <Form onSubmit={handleSubmit}>
                <Row>
                  <Col sm={6}>
                    <Form.Group className="mb-3" controlId="first_name">
                      <Form.Label>First name</Form.Label>
                      <Form.Control
                        name="first_name"
                        value={form.first_name}
                        onChange={update}
                        isInvalid={Boolean(errors.first_name)}
                        required
                      />
                      <Form.Control.Feedback type="invalid">{errors.first_name}</Form.Control.Feedback>
                    </Form.Group>
                  </Col>
                  <Col sm={6}>
                    <Form.Group className="mb-3" controlId="last_name">
                      <Form.Label>Last name</Form.Label>
                      <Form.Control
                        name="last_name"
                        value={form.last_name}
                        onChange={update}
                        isInvalid={Boolean(errors.last_name)}
                      />
                      <Form.Control.Feedback type="invalid">{errors.last_name}</Form.Control.Feedback>
                    </Form.Group>
                  </Col>
                </Row>
                <Form.Group className="mb-3" controlId="email">
                  <Form.Label>Email address</Form.Label>
                  <Form.Control value={user.email} disabled readOnly />
                  <Form.Text>Email cannot be changed.</Form.Text>
                </Form.Group>
                <Form.Group className="mb-4" controlId="phone">
                  <Form.Label>Mobile number</Form.Label>
                  <Form.Control
                    type="tel"
                    name="phone"
                    value={form.phone}
                    onChange={update}
                    isInvalid={Boolean(errors.phone)}
                  />
                  <Form.Control.Feedback type="invalid">{errors.phone}</Form.Control.Feedback>
                </Form.Group>
                <div className="text-end">
                  <Button type="submit" disabled={saving}>
                    {saving ? <Spinner size="sm" animation="border" /> : 'Save changes'}
                  </Button>
                </div>
              </Form>
            </Card.Body>
          </Card>
        </Col>
        <Col lg={4}>
          <Card className="panel">
            <Card.Header>Account</Card.Header>
            <Card.Body>
              <dl className="detail-list mb-0">
                <dt>Role</dt>
                <dd>{ROLE_LABELS[user.role]}</dd>
                <dt>Member since</dt>
                <dd>{formatDate(user.date_joined)}</dd>
                <dt>Email verified</dt>
                <dd>{user.is_email_verified ? 'Yes' : 'No'}</dd>
              </dl>
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </>
  );
}
