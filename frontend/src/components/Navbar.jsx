import { useState } from 'react';
import { Button, Container, Nav, Navbar } from 'react-bootstrap';
import { FaCalendarPlus, FaUserCircle } from 'react-icons/fa';
import { Link, NavLink } from 'react-router-dom';
import logo from '../assets/image/logo.png';
import { homePathFor, ROLES } from '../auth/roles';
import { bookPathFor } from '../utils/booking';
import { useAuth } from '../auth/useAuth';

const LINKS = [
  { to: '/departments', label: 'Departments' },
  { to: '/doctors', label: 'Doctors' },
  { to: '/contact', label: 'Contact' },
];

export default function SiteNavbar() {
  const { user } = useAuth();
  const [expanded, setExpanded] = useState(false);
  const close = () => setExpanded(false);

  // Doctors have no booking page; they go to their dashboard.
  const bookTarget = user?.role === ROLES.DOCTOR ? homePathFor(user.role) : bookPathFor(user);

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
            {LINKS.map(({ to, label }) => (
              <Nav.Link key={to} as={NavLink} to={to} onClick={close}>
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
