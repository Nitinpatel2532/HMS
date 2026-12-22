import { Badge } from 'react-bootstrap';
import { STATUS } from '../../utils/constants';

export default function StatusBadge({ status }) {
  const meta = STATUS[status] || { label: status, bg: 'secondary' };
  return (
    <Badge bg={meta.bg} className="status-badge">
      {meta.label}
    </Badge>
  );
}
