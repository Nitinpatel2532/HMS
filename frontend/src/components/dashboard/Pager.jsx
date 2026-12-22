import { Button } from 'react-bootstrap';
import { FaChevronLeft, FaChevronRight } from 'react-icons/fa';

/** "21–40 of 132" with previous / next. Hidden when everything fits on one page. */
export default function Pager({ page, pageSize, count, onPage, disabled, noun = 'results' }) {
  const pages = Math.max(1, Math.ceil(count / pageSize));
  if (count <= pageSize) return null;
  const first = (page - 1) * pageSize + 1;
  const last = Math.min(page * pageSize, count);

  return (
    <nav className="pager" aria-label="Pages">
      <span className="text-muted small">
        {first}–{last} of {count.toLocaleString('en-IN')} {noun}
      </span>
      <div className="d-flex align-items-center gap-2">
        <Button
          size="sm"
          variant="outline-secondary"
          onClick={() => onPage(page - 1)}
          disabled={disabled || page <= 1}
          aria-label="Previous page"
        >
          <FaChevronLeft />
        </Button>
        <span className="small text-nowrap" aria-current="page">
          Page {page} of {pages}
        </span>
        <Button
          size="sm"
          variant="outline-secondary"
          onClick={() => onPage(page + 1)}
          disabled={disabled || page >= pages}
          aria-label="Next page"
        >
          <FaChevronRight />
        </Button>
      </div>
    </nav>
  );
}
