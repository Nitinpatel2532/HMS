import { Card, Col, Container, Row } from 'react-bootstrap';
import { FaClock, FaEnvelope, FaMapMarkerAlt, FaPhone } from 'react-icons/fa';
import { Link } from 'react-router-dom';
import { HOSPITAL } from '../utils/hospital';
import usePageTitle from '../utils/usePageTitle';

const ITEMS = [
  { icon: FaPhone, title: 'Phone (emergency and enquiries)', body: <a href={HOSPITAL.phoneHref}>{HOSPITAL.phone}</a> },
  { icon: FaEnvelope, title: 'Email', body: <a href={`mailto:${HOSPITAL.email}`}>{HOSPITAL.email}</a> },
  { icon: FaMapMarkerAlt, title: 'Address', body: HOSPITAL.address },
  {
    icon: FaClock,
    title: 'OPD timings',
    body: (
      <>
        Each doctor has their own days. See them on the <Link to="/doctors">doctors page</Link>.
      </>
    ),
  },
];

export default function ContactPage() {
  usePageTitle('Contact');
  return (
    <section className="section">
      <Container>
        <div className="section-heading">
          <h1 className="h2">Contact us</h1>
          <p>Call us for emergencies, or for help with booking.</p>
        </div>
        <Row className="g-4 justify-content-center">
          {ITEMS.map(({ icon: Icon, title, body }) => (
            <Col sm={6} lg={3} key={title}>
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
