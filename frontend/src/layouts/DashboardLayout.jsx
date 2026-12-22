import { useState } from 'react';
import { Badge, Button, Offcanvas } from 'react-bootstrap';
import toast from 'react-hot-toast';
import {
  FaBars,
  FaCalendarCheck,
  FaCalendarPlus,
  FaChartBar,
  FaClock,
  FaFileInvoice,
  FaFileMedical,
  FaExternalLinkAlt,
  FaHistory,
  FaHome,
  FaSignOutAlt,
  FaSitemap,
  FaTachometerAlt,
  FaUserCircle,
  FaUserMd,
  FaUsers,
} from 'react-icons/fa';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import { API_BASE_URL } from '../api/client';
import logo from '../assets/image/logo.png';
import { homePathFor, ROLE_LABELS, ROLES } from '../auth/roles';
import { useAuth } from '../auth/useAuth';

const NAV_BY_ROLE = {
  [ROLES.PATIENT]: [
    { to: '/dashboard/patient', label: 'Overview', icon: FaTachometerAlt },
    { to: '/dashboard/patient/book', label: 'Book appointment', icon: FaCalendarPlus },
    { to: '/dashboard/patient/reports', label: 'My reports', icon: FaFileMedical },
    { to: '/dashboard/patient/bills', label: 'My bills', icon: FaFileInvoice },
  ],
  [ROLES.ADMIN]: [
    { to: '/dashboard/admin', label: 'Overview', icon: FaTachometerAlt },
    { to: '/dashboard/analytics', label: 'Analytics', icon: FaChartBar },
    { to: '/dashboard/appointments', label: 'Appointments', icon: FaCalendarCheck },
    { to: '/dashboard/billing', label: 'Billing', icon: FaFileInvoice },
    { to: '/dashboard/doctors', label: 'Doctors', icon: FaUserMd },
    { to: '/dashboard/departments', label: 'Departments', icon: FaSitemap },
    { to: '/dashboard/patients', label: 'Patients', icon: FaUsers },
    { to: '/dashboard/activity', label: 'Activity log', icon: FaHistory },
  ],
  [ROLES.RECEPTIONIST]: [
    { to: '/dashboard/reception', label: 'Overview', icon: FaTachometerAlt },
    { to: '/dashboard/book', label: 'Book appointment', icon: FaCalendarPlus },
    { to: '/dashboard/patients', label: 'Patients', icon: FaUsers },
    { to: '/dashboard/appointments', label: 'Appointments', icon: FaCalendarCheck },
    { to: '/dashboard/billing', label: 'Billing', icon: FaFileInvoice },
  ],
  [ROLES.DOCTOR]: [
    { to: '/dashboard/doctor', label: 'Overview', icon: FaTachometerAlt },
    { to: '/dashboard/appointments', label: 'My appointments', icon: FaCalendarCheck },
    { to: '/dashboard/schedule', label: 'My schedule', icon: FaClock },
  ],
};

export default function DashboardLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);

  const items = [
    ...(NAV_BY_ROLE[user.role] || []),
    { to: '/dashboard/profile', label: 'My profile', icon: FaUserCircle },
  ];

  const handleLogout = async () => {
    await logout();
    toast.success('You have been signed out.');
    navigate('/login', { replace: true });
  };

  const closeMenu = () => setMenuOpen(false);

  return (
    <div className="dash">
      <header className="dash-topbar">
        <div className="d-flex align-items-center gap-2">
          <Button
            variant="light"
            className="d-lg-none"
            onClick={() => setMenuOpen(true)}
            aria-label="Open menu"
          >
            <FaBars />
          </Button>
          <Link to={homePathFor(user.role)} className="dash-brand">
            <img src={logo} alt="" />
            <span>Hopewell+</span>
          </Link>
        </div>
        <div className="d-flex align-items-center gap-3">
          <div className="text-end d-none d-sm-block lh-sm">
            <div className="fw-semibold">{user.full_name || user.email}</div>
            <Badge bg="primary" className="role-badge">
              {ROLE_LABELS[user.role]}
            </Badge>
          </div>
          <Button variant="outline-secondary" size="sm" onClick={handleLogout}>
            <FaSignOutAlt className="me-1" /> Logout
          </Button>
        </div>
      </header>

      {user.is_demo && (
        <div className="demo-bar" role="note">
          <strong>Live demo.</strong> Sample data, rebuilt every day. Try anything; deleting and settings
          changes are turned off.
          <button type="button" className="btn btn-link btn-sm p-0 ms-2 align-baseline" onClick={handleLogout}>
            Exit demo
          </button>
        </div>
      )}

      <div className="dash-body">
        <Offcanvas show={menuOpen} onHide={closeMenu} responsive="lg" className="dash-sidebar">
          <Offcanvas.Header closeButton>
            <Offcanvas.Title>Menu</Offcanvas.Title>
          </Offcanvas.Header>
          <Offcanvas.Body className="flex-column">
            <nav className="dash-nav">
              {items.map(({ to, label, icon: Icon }) => (
                <NavLink key={to} to={to} end onClick={closeMenu} className="dash-nav-link">
                  <Icon /> {label}
                </NavLink>
              ))}
              <hr />
              <NavLink to="/" onClick={closeMenu} className="dash-nav-link">
                <FaHome /> Hospital website
              </NavLink>
              {user.role === ROLES.ADMIN && !user.is_demo && (
                <a href={`${API_BASE_URL}/admin/`} target="_blank" rel="noreferrer" className="dash-nav-link">
                  <FaExternalLinkAlt /> Django admin
                </a>
              )}
            </nav>
          </Offcanvas.Body>
        </Offcanvas>

        <main className="dash-main">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
