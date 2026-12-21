import { Button, Container } from 'react-bootstrap';
import { Link } from 'react-router-dom';
import usePageTitle from '../utils/usePageTitle';

export default function NotFoundPage() {
  usePageTitle('Page not found');
  return (
    <Container className="section text-center">
      <p className="display-1 fw-bold text-primary mb-0">404</p>
      <h1 className="h3">Page not found</h1>
      <p className="text-muted">The page you are looking for does not exist or has moved.</p>
      <Button as={Link} to="/">
        Back to home
      </Button>
    </Container>
  );
}
