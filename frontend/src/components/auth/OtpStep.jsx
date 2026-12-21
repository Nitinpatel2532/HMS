import { useEffect, useState } from 'react';
import { Button, Form, Spinner } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { getErrorMessage } from '../../utils/errors';

const RESEND_SECONDS = 30;

// The "enter the 6-digit code" step, shared by login and signup.
export default function OtpStep({ email, onVerify, onResend, onBack }) {
  const [otp, setOtp] = useState('');
  const [verifying, setVerifying] = useState(false);
  const [resending, setResending] = useState(false);
  const [error, setError] = useState('');
  const [cooldown, setCooldown] = useState(RESEND_SECONDS);

  useEffect(() => {
    if (cooldown <= 0) return undefined;
    const timer = setTimeout(() => setCooldown((s) => s - 1), 1000);
    return () => clearTimeout(timer);
  }, [cooldown]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setVerifying(true);
    try {
      await onVerify(otp);
    } catch (err) {
      setError(getErrorMessage(err, 'Could not verify the code.'));
      setVerifying(false);
    }
  };

  const handleResend = async () => {
    setResending(true);
    setError('');
    try {
      await onResend();
      toast.success('A new code is on its way.');
      setOtp('');
      setCooldown(RESEND_SECONDS);
    } catch (err) {
      toast.error(getErrorMessage(err, 'Could not resend the code.'));
    } finally {
      setResending(false);
    }
  };

  return (
    <Form onSubmit={handleSubmit} noValidate>
      <p className="text-muted small text-center mb-3">
        We sent a 6-digit code to <strong className="text-body">{email}</strong>. It expires in 5 minutes.
      </p>

      <Form.Group className="mb-3" controlId="otp">
        <Form.Label className="visually-hidden">Verification code</Form.Label>
        <Form.Control
          className="otp-input"
          inputMode="numeric"
          autoComplete="one-time-code"
          maxLength={6}
          placeholder="------"
          value={otp}
          onChange={(e) => setOtp(e.target.value.replace(/\D/g, ''))}
          isInvalid={Boolean(error)}
          autoFocus
          required
        />
        <Form.Control.Feedback type="invalid" className="text-center">
          {error}
        </Form.Control.Feedback>
      </Form.Group>

      <Button type="submit" className="w-100" size="lg" disabled={otp.length !== 6 || verifying}>
        {verifying ? <Spinner size="sm" animation="border" /> : 'Verify & continue'}
      </Button>

      <div className="d-flex justify-content-between align-items-center mt-3 small">
        <Button variant="link" size="sm" className="p-0" onClick={onBack}>
          &larr; Back
        </Button>
        <Button
          variant="link"
          size="sm"
          className="p-0"
          onClick={handleResend}
          disabled={cooldown > 0 || resending}
        >
          {cooldown > 0 ? `Resend code in ${cooldown}s` : resending ? 'Sending...' : 'Resend code'}
        </Button>
      </div>
    </Form>
  );
}
