import { useState } from 'react';
import { Button, Form, Spinner } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom';
import { authApi } from '../../api/endpoints';
import { homePathFor } from '../../auth/roles';
import { useAuth } from '../../auth/useAuth';
import AuthCard from '../../components/auth/AuthCard';
import DemoLogin from '../../components/auth/DemoLogin';
import OtpStep from '../../components/auth/OtpStep';
import useDemoInfo from '../../utils/useDemoInfo';
import usePageTitle from '../../utils/usePageTitle';
import { getErrorMessage } from '../../utils/errors';

export default function LoginPage() {
  usePageTitle('Login');
  const { user, completeLogin } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const demo = useDemoInfo();

  const [step, setStep] = useState('credentials');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  // Came from a page that needed sign-in (e.g. "Book" on a doctor): go back there after.
  const from = location.state?.from;
  const back = from?.pathname?.startsWith('/dashboard') ? `${from.pathname}${from.search || ''}` : null;

  if (user && step === 'credentials') {
    return <Navigate to={back || homePathFor(user.role)} replace />;
  }

  const handleCredentials = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await authApi.login(email, password);
      setStep('otp');
    } catch (err) {
      setError(getErrorMessage(err, 'Login failed.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleVerify = async (otp) => {
    const signedIn = await completeLogin(email, otp);
    toast.success(`Welcome back, ${signedIn.first_name || 'there'}!`);
    navigate(back || homePathFor(signedIn.role), { replace: true });
  };

  if (step === 'otp') {
    return (
      <AuthCard title="Check your email" subtitle="Enter the code to finish signing in">
        <OtpStep
          email={email}
          onVerify={handleVerify}
          onResend={() => authApi.login(email, password)}
          onBack={() => setStep('credentials')}
        />
      </AuthCard>
    );
  }

  return (
    <AuthCard
      title="Welcome back"
      subtitle="Sign in to your Hopewell account"
      footer={
        <>
          New patient? <Link to="/register">Create an account</Link>
        </>
      }
    >
      <Form onSubmit={handleCredentials}>
        {error && <div className="alert alert-danger py-2 small">{error}</div>}

        <Form.Group className="mb-3" controlId="email">
          <Form.Label>Email address</Form.Label>
          <Form.Control
            type="email"
            autoComplete="email"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            autoFocus
          />
        </Form.Group>

        <Form.Group className="mb-2" controlId="password">
          <Form.Label>Password</Form.Label>
          <Form.Control
            type="password"
            autoComplete="current-password"
            placeholder="Your password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </Form.Group>

        <div className="text-end mb-3">
          <Link to="/forgot-password" className="small">
            Forgot password?
          </Link>
        </div>

        <Button type="submit" className="w-100" size="lg" disabled={submitting}>
          {submitting ? <Spinner size="sm" animation="border" /> : 'Continue'}
        </Button>
        <p className="text-muted small text-center mt-3 mb-0">
          Staff (admin, doctor, reception) sign in here too.
        </p>
      </Form>
      {demo?.enabled && <DemoLogin roles={demo.roles} />}
    </AuthCard>
  );
}
