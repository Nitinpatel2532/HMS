import { Badge } from 'react-bootstrap';
import { INVOICE_STATUS } from '../../utils/constants';

export default function InvoiceStatusBadge({ status }) {
  const s = INVOICE_STATUS[status];
  return (
    <Badge bg={s.bg} text={s.text} className="status-badge">
      {s.label}
    </Badge>
  );
}
