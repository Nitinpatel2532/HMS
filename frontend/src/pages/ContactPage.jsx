import { Card, Col, Container, Row } from 'react-bootstrap';
import { FaAmbulance, FaClock, FaEnvelope, FaMapMarkerAlt, FaPhone } from 'react-icons/fa';
import usePageTitle from '../utils/usePageTitle';

const ITEMS = [
  { icon: FaAmbulance, title: 'Emergency (24x7)', body: <a href="tel:18001234567">1800-123-4567</a> },
  { icon: FaPhone, title: 'Reception', body: <a href="tel:+919876543210">+91 98765 43210</a> },
  { icon: FaEnvelope, title: 'Email', body: <a href="mailto:info@hopewellhospital.com">info@hopewellhospital.com</a> },
  { icon: FaMapMarkerAlt, title: 'Address', body: '123 Hopewell Street, Bhopal' },
  { icon: FaClock, title: 'OPD hours', body: 'Mon–Sat, 9:00 AM – 6:00 PM' },
];

export default function ContactPage() {
  usePageTitle('Contact');
  return (
    <section className="section">
      <Container>
        <div className="section-heading">
          <h1 className="h2">Contact us</h1>
          <p>We are here to help, day and night.</p>
        </div>
        <Row className="g-4 justify-content-center">
          {ITEMS.map(({ icon: Icon, title, body }) => (
            <Col sm={6} lg={4} key={title}>
              <Card className="info-card h-100">
                <Card.Body>
                  <Icon className="info-icon" />
                  <h2 className="h6 mb-1">{title}</h2>
                  <div className="text-muted">{body}</div>
                </Card.Body>
              </Card>
            </Col>
          ))}
        </Row>
      </Container>
    </section>
  );
}
