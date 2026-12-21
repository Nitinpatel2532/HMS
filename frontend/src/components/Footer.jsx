import { Col, Container, Row } from 'react-bootstrap';
import { FaEnvelope, FaMapMarkerAlt, FaPhone } from 'react-icons/fa';
import { Link } from 'react-router-dom';
import logo from '../assets/image/logo.png';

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
              Your health is our priority. Trusted care and modern facilities for every family.
            </p>
          </Col>

          <Col sm={6} md={3}>
            <h3 className="footer-heading">Quick links</h3>
            <ul className="list-unstyled footer-links">
              <li><Link to="/about">About us</Link></li>
              <li><Link to="/departments">Departments</Link></li>
              <li><Link to="/doctors">Our doctors</Link></li>
              <li><Link to="/contact">Contact</Link></li>
              <li><Link to="/login">Patient &amp; staff login</Link></li>
            </ul>
          </Col>

          <Col sm={6} md={4}>
            <h3 className="footer-heading">Contact us</h3>
            <ul className="list-unstyled footer-contact">
              <li><FaMapMarkerAlt /> 123 Hopewell Street, Bhopal</li>
              <li><FaPhone /> <a href="tel:+919876543210">+91 98765 43210</a></li>
              <li><FaEnvelope /> <a href="mailto:info@hopewellhospital.com">info@hopewellhospital.com</a></li>
            </ul>
          </Col>
        </Row>

        <hr />
        <p className="text-center small mb-0">
          &copy; {new Date().getFullYear()} Hopewell Hospital. All rights reserved.
        </p>
      </Container>
    </footer>
  );
}
