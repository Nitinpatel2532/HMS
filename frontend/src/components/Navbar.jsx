import { useState } from 'react';
import { Button, Container, Nav, Navbar } from 'react-bootstrap';
import { FaCalendarPlus, FaUserCircle } from 'react-icons/fa';
import { Link, NavLink } from 'react-router-dom';
import logo from '../assets/image/logo.png';
import { homePathFor, ROLES } from '../auth/roles';
import { useAuth } from '../auth/useAuth';

const LINKS = [
  { to: '/', label: 'Home', end: true },
  { to: '/about', label: 'About' },
  { to: '/doctors', label: 'Doctors' },
  { to: '/departments', label: 'Departments' },
  { to: '/blog', label: 'Blog' },
  { to: '/contact', label: 'Contact' },
];

export default function SiteNavbar() {
  const { user } = useAuth();
  const [expanded, setExpanded] = useState(false);
  const close = () => setExpanded(false);

  const bookTarget = !user || user.role === ROLES.PATIENT ? '/dashboard/patient/book' : homePathFor(user.role);

  return (
    <Navbar expand="lg" sticky="top" className="site-navbar" expanded={expanded} onToggle={setExpanded}>
      <Container>
        <Navbar.Brand as={Link} to="/" onClick={close} className="site-brand">
          <img src={logo} alt="" width={40} height={40} />
          Hopewell<span>+</span>
        </Navbar.Brand>

        <Navbar.Toggle aria-controls="main-nav" />

        <Navbar.Collapse id="main-nav">
          <Nav className="me-auto">
            {LINKS.map(({ to, label, end }) => (
              <Nav.Link key={to} as={NavLink} to={to} end={end} onClick={close}>
                {label}
              </Nav.Link>
            ))}
          </Nav>

          <div className="d-flex flex-column flex-lg-row gap-2 py-2 py-lg-0">
            {user ? (
              <Button as={Link} to={homePathFor(user.role)} variant="outline-primary" onClick={close}>
                <FaUserCircle className="me-2" />
                Dashboard
              </Button>
            ) : (
              <Button as={Link} to="/login" variant="outline-primary" onClick={close}>
                Login
              </Button>
            )}
            <Button as={Link} to={bookTarget} variant="primary" onClick={close}>
              <FaCalendarPlus className="me-2" />
              Book appointment
            </Button>
          </div>
        </Navbar.Collapse>
      </Container>
    </Navbar>
  );
}
