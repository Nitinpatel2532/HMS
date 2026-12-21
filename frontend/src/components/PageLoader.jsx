import { Spinner } from 'react-bootstrap';

export default function PageLoader({ label = 'Loading...' }) {
  return (
    <div className="page-loader" role="status">
      <Spinner animation="border" variant="primary" />
      <span className="text-muted">{label}</span>
    </div>
  );
}
