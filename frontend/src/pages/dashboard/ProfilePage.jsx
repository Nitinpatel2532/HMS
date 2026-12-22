import { useState } from 'react';
import { Button, Card, Col, Form, Row, Spinner } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { authApi } from '../../api/endpoints';
import { ROLE_LABELS } from '../../auth/roles';
import { useAuth } from '../../auth/useAuth';
import { PageHeader } from '../../components/dashboard/common';
import { BLOOD_GROUPS, GENDERS } from '../../utils/constants';
import { getErrorMessage, getFieldErrors } from '../../utils/errors';
import { formatDate, todayISO } from '../../utils/format';
import usePageTitle from '../../utils/usePageTitle';

export default function ProfilePage() {
  usePageTitle('My profile');
  const { user, updateUser } = useAuth();
  const [form, setForm] = useState({
    first_name: user.first_name,
    last_name: user.last_name,
    phone: user.phone,
    blood_group: user.blood_group || '',
    address: user.address || '',
    gender: user.gender || '',
    date_of_birth: user.date_of_birth || '',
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
      const { data } = await authApi.updateMe({ ...form, date_of_birth: form.date_of_birth || null });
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
                <Form.Group className="mb-3" controlId="phone">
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
                <Row>
                  <Col sm={6}>
                    <Form.Group className="mb-3" controlId="gender">
                      <Form.Label>Gender</Form.Label>
                      <Form.Select name="gender" value={form.gender} onChange={update} isInvalid={Boolean(errors.gender)}>
                        <option value="">Not set</option>
                        {GENDERS.map((g) => (
                          <option key={g.value} value={g.value}>
                            {g.label}
                          </option>
                        ))}
                      </Form.Select>
                      <Form.Control.Feedback type="invalid">{errors.gender}</Form.Control.Feedback>
                    </Form.Group>
                  </Col>
                  <Col sm={6}>
                    <Form.Group className="mb-3" controlId="date_of_birth">
                      <Form.Label>Date of birth</Form.Label>
                      <Form.Control
                        type="date"
                        name="date_of_birth"
                        value={form.date_of_birth}
                        max={todayISO()}
                        onChange={update}
                        isInvalid={Boolean(errors.date_of_birth)}
                      />
                      <Form.Control.Feedback type="invalid">{errors.date_of_birth}</Form.Control.Feedback>
                    </Form.Group>
                  </Col>
                </Row>
                <Row>
                  <Col sm={4}>
                    <Form.Group className="mb-3" controlId="blood_group">
                      <Form.Label>Blood group</Form.Label>
                      <Form.Select name="blood_group" value={form.blood_group} onChange={update} isInvalid={Boolean(errors.blood_group)}>
                        <option value="">Not set</option>
                        {BLOOD_GROUPS.map((b) => (
                          <option key={b}>{b}</option>
                        ))}
                      </Form.Select>
                      <Form.Control.Feedback type="invalid">{errors.blood_group}</Form.Control.Feedback>
                    </Form.Group>
                  </Col>
                  <Col sm={8}>
                    <Form.Group className="mb-4" controlId="address">
                      <Form.Label>Address</Form.Label>
                      <Form.Control name="address" value={form.address} maxLength={255} onChange={update} isInvalid={Boolean(errors.address)} />
                      <Form.Control.Feedback type="invalid">{errors.address}</Form.Control.Feedback>
                    </Form.Group>
                  </Col>
                </Row>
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
