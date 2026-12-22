import { useEffect, useRef, useState } from 'react';
import { Spinner } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { FaUserCog, FaUserInjured, FaUserMd, FaUserTie } from 'react-icons/fa';
import { useLocation, useNavigate } from 'react-router-dom';
import { homePathFor } from '../../auth/roles';
import { useAuth } from '../../auth/useAuth';
import { getErrorMessage } from '../../utils/errors';

const ROLES = {
  admin: { icon: FaUserCog, hint: 'Analytics, billing, activity log' },
  doctor: { icon: FaUserMd, hint: "Today's patients, notes, prescriptions" },
  reception: { icon: FaUserTie, hint: 'Book, confirm, bill and take payment' },
  patient: { icon: FaUserInjured, hint: 'Visits, prescriptions, reports, bills' },
};

/** One-click sign-in to the live demo, one button per role. */
export default function DemoLogin({ roles }) {
  const { demoLogin } = useAuth();
  const navigate = useNavigate();
  const [busy, setBusy] = useState('');
  const location = useLocation();
  const section = useRef(null);

  // Arriving from the home page link (/login#demo): bring the buttons into view.
  useEffect(() => {
    if (location.hash === '#demo') section.current?.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }, [location.hash]);

  const start = async (role) => {
    setBusy(role);
    try {
      const user = await demoLogin(role);
      toast.success(`You're in the demo as ${user.first_name} (${role}).`);
      navigate(homePathFor(user.role), { replace: true });
    } catch (err) {
      toast.error(getErrorMessage(err, 'Could not start the demo. Please try again.'));
      setBusy('');
    }
  };

  return (
    <section className="demo-login" id="demo" ref={section} aria-labelledby="demo-title">
      <div className="demo-divider">
        <span id="demo-title">or try the live demo</span>
      </div>
      <div className="demo-grid">
        {roles.map(({ value, label }) => {
          const { icon: Icon, hint } = ROLES[value] || { icon: FaUserCog, hint: '' };
          return (
            <button
              key={value}
              type="button"
              className="demo-role"
              onClick={() => start(value)}
              disabled={Boolean(busy)}
            >
              {busy === value ? <Spinner size="sm" animation="border" className="demo-role-icon" /> : <Icon className="demo-role-icon" />}
              <span className="fw-semibold">{label}</span>
              <span className="demo-role-hint">{hint}</span>
            </button>
          );
        })}
      </div>
      <p className="text-muted small text-center mt-2 mb-0">
        {busy
          ? 'Preparing the demo… the first visit of the day can take up to a minute.'
          : 'No sign-up needed. Sample data only, reset every day.'}
      </p>
    </section>
  );
}
