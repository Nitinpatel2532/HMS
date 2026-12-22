import { useEffect, useState } from 'react';
import { Button, Col, Form, Row, Spinner } from 'react-bootstrap';
import { FaUserPlus } from 'react-icons/fa';
import { patientsApi } from '../../api/endpoints';
import { getErrorMessage } from '../../utils/errors';
import useDebounced from '../../utils/useDebounced';

const PATIENTS_SHOWN = 6;

const patientFacts = (p) =>
  [p.phone, p.age != null && `${p.age} yrs`, p.gender && { M: 'Male', F: 'Female', O: 'Other' }[p.gender]]
    .filter(Boolean)
    .join(' · ');

/** Reception / admin: search the server for the patient, or add a walk-in (onAdd). */
export default function PatientPicker({ selected, onSelect, onAdd }) {
  const [search, setSearch] = useState('');
  const term = useDebounced(search.trim());
  const [result, setResult] = useState({ term: null, rows: [], count: 0, error: '' });

  useEffect(() => {
    if (selected) return undefined;
    let current = true;
    patientsApi
      .list({ search: term, page: 1, page_size: PATIENTS_SHOWN })
      .then(({ data }) => current && setResult({ term, rows: data.results, count: data.count, error: '' }))
      .catch((err) => current && setResult({ term, rows: [], count: 0, error: getErrorMessage(err, 'Could not search patients.') }));
    return () => {
      current = false;
    };
  }, [term, selected]);

  if (selected) {
    return (
      <div className="choice-card selected d-flex justify-content-between align-items-center gap-2">
        <div>
          <div className="fw-bold">{selected.full_name || selected.email}</div>
          <div className="small text-muted">{patientFacts(selected) || selected.email}</div>
        </div>
        <Button size="sm" variant="outline-secondary" onClick={() => onSelect(null)}>
          Change
        </Button>
      </div>
    );
  }

  const searching = result.term !== term;

  return (
    <>
      <div className="d-flex gap-2 mb-3">
        <Form.Control
          type="search"
          placeholder="Search by name, mobile or email"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          aria-label="Search patients"
          autoFocus
        />
        <Button variant="outline-primary" className="text-nowrap" onClick={onAdd}>
          <FaUserPlus className="me-2" />
          New patient
        </Button>
      </div>
      {result.error ? (
        <p className="text-danger mb-0">{result.error}</p>
      ) : result.rows.length ? (
        <>
          <Row className={`g-2 ${searching ? 'opacity-50' : ''}`}>
            {result.rows.map((p) => (
              <Col md={6} key={p.id}>
                <button type="button" className="choice-card compact" onClick={() => onSelect(p)}>
                  <div className="fw-semibold">{p.full_name || p.email}</div>
                  <div className="small text-muted">{patientFacts(p) || p.email}</div>
                </button>
              </Col>
            ))}
          </Row>
          {result.count > result.rows.length && (
            <p className="text-muted small mt-2 mb-0">
              Showing {result.rows.length} of {result.count}. Type more of the name or mobile to narrow it down.
            </p>
          )}
        </>
      ) : searching ? (
        <Spinner size="sm" animation="border" role="status" aria-label="Searching" />
      ) : (
        <p className="text-muted mb-0">
          No patient found. Use <strong>New patient</strong> to add them.
        </p>
      )}
    </>
  );
}
