import { Container } from 'react-bootstrap';
import { FaPhoneAlt } from 'react-icons/fa';

export default function EmergencyBanner() {
  return (
    <div className="emergency-banner">
      <Container className="d-flex justify-content-center align-items-center gap-3 flex-wrap">
        <span>
          <strong>24x7 Emergency:</strong> 1800-123-4567
        </span>
        <a href="tel:18001234567" className="emergency-call">
          <FaPhoneAlt className="me-1" /> Call now
        </a>
      </Container>
    </div>
  );
}
