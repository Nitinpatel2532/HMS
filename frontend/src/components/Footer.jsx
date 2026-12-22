import { Col, Container, Row } from 'react-bootstrap';
import { FaEnvelope, FaMapMarkerAlt, FaPhone } from 'react-icons/fa';
import { Link } from 'react-router-dom';
import logo from '../assets/image/logo.png';
import { HOSPITAL } from '../utils/hospital';

export default function Footer() {
  return (
    <footer className="site-footer">
      <Container>
        <Row className="gy-4">
          <Col md={5}>
            <div className="d-flex align-items-center gap-2 mb-3">
              <img src={logo} alt="" width={44} height={44} className="rounded-circle" />
              <h2 className="h5 mb-0 text-white">Hopewell Hospital</h2>
            </div>
            <p className="mb-0">
              Multi-speciality hospital in {HOSPITAL.city}. Book OPD visits online and keep your prescriptions,
              reports and bills in one place.
            </p>
          </Col>

          <Col sm={6} md={3}>
            <h3 className="footer-heading">Quick links</h3>
            <ul className="list-unstyled footer-links">
              <li><Link to="/departments">Departments</Link></li>
              <li><Link to="/doctors">Doctors</Link></li>
              <li><Link to="/contact">Contact</Link></li>
              <li><Link to="/login">Patient &amp; staff login</Link></li>
              <li><Link to="/register">Create an account</Link></li>
            </ul>
          </Col>

          <Col sm={6} md={4}>
            <h3 className="footer-heading">Contact us</h3>
            <ul className="list-unstyled footer-contact">
              <li><FaMapMarkerAlt /> {HOSPITAL.address}</li>
              <li><FaPhone /> <a href={HOSPITAL.phoneHref}>{HOSPITAL.phone}</a></li>
              <li><FaEnvelope /> <a href={`mailto:${HOSPITAL.email}`}>{HOSPITAL.email}</a></li>
            </ul>
          </Col>
        </Row>

        <hr />
        <p className="text-center small mb-0">
          &copy; {new Date().getFullYear()} {HOSPITAL.name}. All rights reserved.
        </p>
      </Container>
    </footer>
  );
}
