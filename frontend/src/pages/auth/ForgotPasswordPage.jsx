import { useState } from 'react';
import { Button, Form, Spinner } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { Link, useNavigate } from 'react-router-dom';
import { authApi } from '../../api/endpoints';
import AuthCard from '../../components/auth/AuthCard';
import usePageTitle from '../../utils/usePageTitle';
import { getErrorMessage, getFieldErrors } from '../../utils/errors';

export default function ForgotPasswordPage() {
  usePageTitle('Reset password');
  const navigate = useNavigate();

  const [step, setStep] = useState('email');
  const [email, setEmail] = useState('');
  const [otp, setOtp] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);

  const requestCode = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const { data } = await authApi.forgotPassword(email);
      toast.success(data.detail);
      setStep('reset');
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const resetPassword = async (e) => {
    e.preventDefault();
    if (password !== confirm) {
      setErrors({ confirm: 'Passwords do not match.' });
      return;
    }
    setErrors({});
    setSubmitting(true);
    try {
      const { data } = await authApi.resetPassword({ email, otp, new_password: password });
      toast.success(data.detail);
      navigate('/login', { replace: true });
    } catch (err) {
      const fieldErrors = getFieldErrors(err);
      setErrors(Object.keys(fieldErrors).length ? fieldErrors : { otp: getErrorMessage(err) });
    } finally {
      setSubmitting(false);
    }
  };

  const footer = (
    <>
      Remembered it? <Link to="/login">Back to sign in</Link>
    </>
  );

  if (step === 'email') {
    return (
      <AuthCard title="Forgot password?" subtitle="We'll email you a code to reset it" footer={footer}>
        <Form onSubmit={requestCode}>
          <Form.Group className="mb-3" controlId="email">
            <Form.Label>Email address</Form.Label>
            <Form.Control
              type="email"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              autoFocus
            />
          </Form.Group>
          <Button type="submit" className="w-100" size="lg" disabled={submitting}>
            {submitting ? <Spinner size="sm" animation="border" /> : 'Send reset code'}
          </Button>
        </Form>
      </AuthCard>
    );
  }

  return (
    <AuthCard title="Set a new password" subtitle={`Enter the code sent to ${email}`} footer={footer}>
      <Form onSubmit={resetPassword}>
        <Form.Group className="mb-3" controlId="otp">
          <Form.Label>Reset code</Form.Label>
          <Form.Control
            className="otp-input"
            inputMode="numeric"
            autoComplete="one-time-code"
            maxLength={6}
            placeholder="------"
            value={otp}
            onChange={(e) => setOtp(e.target.value.replace(/\D/g, ''))}
            isInvalid={Boolean(errors.otp)}
            required
            autoFocus
          />
          <Form.Control.Feedback type="invalid">{errors.otp}</Form.Control.Feedback>
        </Form.Group>

        <Form.Group className="mb-3" controlId="new_password">
          <Form.Label>New password</Form.Label>
          <Form.Control
            type="password"
            autoComplete="new-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            isInvalid={Boolean(errors.new_password)}
            required
          />
          <Form.Control.Feedback type="invalid">{errors.new_password}</Form.Control.Feedback>
        </Form.Group>

        <Form.Group className="mb-4" controlId="confirm">
          <Form.Label>Confirm new password</Form.Label>
          <Form.Control
            type="password"
            autoComplete="new-password"
            value={confirm}
            onChange={(e) => setConfirm(e.target.value)}
            isInvalid={Boolean(errors.confirm)}
            required
          />
          <Form.Control.Feedback type="invalid">{errors.confirm}</Form.Control.Feedback>
        </Form.Group>

        <Button type="submit" className="w-100" size="lg" disabled={otp.length !== 6 || submitting}>
          {submitting ? <Spinner size="sm" animation="border" /> : 'Update password'}
        </Button>
        <div className="text-center mt-3">
          <Button variant="link" size="sm" onClick={() => setStep('email')}>
            Didn't get a code? Send again
          </Button>
        </div>
      </Form>
    </AuthCard>
  );
}
