import { useState } from 'react';
import { Button, Col, Form, Row, Spinner } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { authApi } from '../../api/endpoints';
import { homePathFor } from '../../auth/roles';
import { useAuth } from '../../auth/useAuth';
import AuthCard from '../../components/auth/AuthCard';
import OtpStep from '../../components/auth/OtpStep';
import usePageTitle from '../../utils/usePageTitle';
import { getErrorMessage, getFieldErrors } from '../../utils/errors';

const EMPTY_FORM = { first_name: '', last_name: '', email: '', phone: '', password: '' };

export default function RegisterPage() {
  usePageTitle('Create account');
  const { user, completeLogin } = useAuth();
  const navigate = useNavigate();

  const [step, setStep] = useState('details');
  const [form, setForm] = useState(EMPTY_FORM);
  const [confirm, setConfirm] = useState('');
  const [fieldErrors, setFieldErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);

  if (user && step === 'details') {
    return <Navigate to={homePathFor(user.role)} replace />;
  }

  const update = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    setFieldErrors({ ...fieldErrors, [e.target.name]: undefined });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (form.password !== confirm) {
      setFieldErrors({ confirm: 'Passwords do not match.' });
      return;
    }
    setSubmitting(true);
    try {
      await authApi.register(form);
      setStep('otp');
    } catch (err) {
      const errors = getFieldErrors(err);
      setFieldErrors(errors);
      if (err.response?.status === 503) {
        toast.error(getErrorMessage(err));
        navigate('/login');
      } else if (!Object.keys(errors).length) {
        toast.error(getErrorMessage(err, 'Could not create your account.'));
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleVerify = async (otp) => {
    const signedIn = await completeLogin(form.email, otp);
    toast.success('Your account is ready!');
    navigate(homePathFor(signedIn.role), { replace: true });
  };

  if (step === 'otp') {
    return (
      <AuthCard title="Verify your email" subtitle="One last step to activate your account">
        <OtpStep
          email={form.email}
          onVerify={handleVerify}
          onResend={() => authApi.login(form.email, form.password)}
          onBack={() => setStep('details')}
        />
      </AuthCard>
    );
  }

  const field = (name, label, props = {}) => (
    <Form.Group className="mb-3" controlId={name}>
      <Form.Label>{label}</Form.Label>
      <Form.Control
        name={name}
        value={form[name]}
        onChange={update}
        isInvalid={Boolean(fieldErrors[name])}
        required
        {...props}
      />
      <Form.Control.Feedback type="invalid">{fieldErrors[name]}</Form.Control.Feedback>
    </Form.Group>
  );

  return (
    <AuthCard
      title="Create your account"
      subtitle="Register as a patient to book and track appointments"
      footer={
        <>
          Already registered? <Link to="/login">Sign in</Link>
        </>
      }
    >
      <Form onSubmit={handleSubmit} noValidate={false}>
        <Row>
          <Col sm={6}>{field('first_name', 'First name', { autoComplete: 'given-name', autoFocus: true })}</Col>
          <Col sm={6}>{field('last_name', 'Last name', { autoComplete: 'family-name' })}</Col>
        </Row>
        {field('email', 'Email address', { type: 'email', autoComplete: 'email' })}
        {field('phone', 'Mobile number', { type: 'tel', autoComplete: 'tel', placeholder: '10-digit mobile number' })}
        {field('password', 'Password', {
          type: 'password',
          autoComplete: 'new-password',
          placeholder: 'At least 8 characters',
        })}

        <Form.Group className="mb-4" controlId="confirm">
          <Form.Label>Confirm password</Form.Label>
          <Form.Control
            type="password"
            autoComplete="new-password"
            value={confirm}
            onChange={(e) => {
              setConfirm(e.target.value);
              setFieldErrors({ ...fieldErrors, confirm: undefined });
            }}
            isInvalid={Boolean(fieldErrors.confirm)}
            required
          />
          <Form.Control.Feedback type="invalid">{fieldErrors.confirm}</Form.Control.Feedback>
        </Form.Group>

        <Button type="submit" className="w-100" size="lg" disabled={submitting}>
          {submitting ? <Spinner size="sm" animation="border" /> : 'Create account'}
        </Button>
      </Form>
    </AuthCard>
  );
}
