import { useMemo, useState } from 'react';
import { Button, Col, Form, Row } from 'react-bootstrap';
import { FaUserPlus } from 'react-icons/fa';

const PATIENTS_SHOWN = 6;

const patientFacts = (p) =>
  [p.phone, p.age != null && `${p.age} yrs`, p.gender && { M: 'Male', F: 'Female', O: 'Other' }[p.gender]]
    .filter(Boolean)
    .join(' · ');

/** Reception / admin: search for the patient, or add a walk-in (onAdd). */
export default function PatientPicker({ patients, selected, onSelect, onAdd }) {
  const [search, setSearch] = useState('');

  const matches = useMemo(() => {
    const term = search.trim().toLowerCase();
    const list = term
      ? patients.filter((p) => [p.full_name, p.email, p.phone].some((v) => v?.toLowerCase().includes(term)))
      : patients;
    return list.slice(0, PATIENTS_SHOWN);
  }, [patients, search]);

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
      {matches.length ? (
        <Row className="g-2">
          {matches.map((p) => (
            <Col md={6} key={p.id}>
              <button type="button" className="choice-card compact" onClick={() => onSelect(p)}>
                <div className="fw-semibold">{p.full_name || p.email}</div>
                <div className="small text-muted">{patientFacts(p) || p.email}</div>
              </button>
            </Col>
          ))}
        </Row>
      ) : (
        <p className="text-muted mb-0">
          No patient found. Use <strong>New patient</strong> to add them.
        </p>
      )}
    </>
  );
}

