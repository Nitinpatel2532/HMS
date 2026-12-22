import { useCallback, useEffect, useRef, useState } from 'react';
import { Button, Card, Col, Collapse, Form, Row, Spinner } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { FaFileImage, FaFilePdf, FaPlus, FaTrashAlt } from 'react-icons/fa';
import { labReportsApi } from '../../api/endpoints';
import { openFile } from '../../utils/download';
import { getErrorMessage, getFieldErrors } from '../../utils/errors';
import { formatDate, todayISO } from '../../utils/format';
import PageLoader from '../PageLoader';

const MAX_MB = 5;

const fileSize = (bytes) => (bytes < 1024 * 1024 ? `${Math.max(1, Math.round(bytes / 1024))} KB` : `${(bytes / 1024 / 1024).toFixed(1)} MB`);

function UploadForm({ patientId, appointmentId, onUploaded }) {
  const [title, setTitle] = useState('');
  const [reportDate, setReportDate] = useState(todayISO());
  const [notes, setNotes] = useState('');
  const [file, setFile] = useState(null);
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);
  const fileInput = useRef(null);

  const chooseFile = (e) => {
    const chosen = e.target.files[0] || null;
    setErrors({ ...errors, file: undefined });
    if (chosen && chosen.size > MAX_MB * 1024 * 1024) {
      setErrors({ ...errors, file: `The file is larger than ${MAX_MB} MB.` });
      e.target.value = '';
      setFile(null);
      return;
    }
    setFile(chosen);
    if (chosen && !title) setTitle(chosen.name.replace(/\.[^.]+$/, '').replace(/[_-]+/g, ' '));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!file) {
      setErrors({ file: 'Choose a PDF, JPG or PNG file.' });
      return;
    }
    const data = new FormData();
    if (patientId) data.append('patient', patientId);
    if (appointmentId) data.append('appointment', appointmentId);
    data.append('title', title);
    data.append('report_date', reportDate);
    data.append('notes', notes);
    data.append('file', file);
    setSaving(true);
    try {
      const { data: report } = await labReportsApi.upload(data);
      toast.success('Report added.');
      setTitle('');
      setNotes('');
      setFile(null);
      setErrors({});
      if (fileInput.current) fileInput.current.value = '';
      onUploaded(report);
    } catch (err) {
      const fieldErrors = getFieldErrors(err);
      setErrors(fieldErrors);
      if (!Object.keys(fieldErrors).length) toast.error(getErrorMessage(err, 'Could not upload the report.'));
    } finally {
      setSaving(false);
    }
  };

  return (
    <Form onSubmit={handleSubmit} className="report-upload" noValidate>
      <Form.Group className="mb-2" controlId={`report-file-${appointmentId || patientId || 'me'}`}>
        <Form.Label className="small fw-semibold">File (PDF, JPG or PNG, up to {MAX_MB} MB)</Form.Label>
        <Form.Control
          ref={fileInput}
          type="file"
          accept="application/pdf,image/jpeg,image/png"
          size="sm"
          onChange={chooseFile}
          isInvalid={Boolean(errors.file)}
        />
        <Form.Control.Feedback type="invalid">{errors.file}</Form.Control.Feedback>
      </Form.Group>
      <Row className="g-2">
        <Col xs={7}>
          <Form.Control
            size="sm"
            placeholder="Report name, e.g. CBC"
            aria-label="Report name"
            value={title}
            maxLength={120}
            onChange={(e) => setTitle(e.target.value)}
            isInvalid={Boolean(errors.title)}
            required
          />
          <Form.Control.Feedback type="invalid">{errors.title}</Form.Control.Feedback>
        </Col>
        <Col xs={5}>
          <Form.Control
            size="sm"
            type="date"
            aria-label="Report date"
            value={reportDate}
            max={todayISO()}
            onChange={(e) => setReportDate(e.target.value)}
            isInvalid={Boolean(errors.report_date)}
          />
          <Form.Control.Feedback type="invalid">{errors.report_date}</Form.Control.Feedback>
        </Col>
        <Col xs={12}>
          <Form.Control
            size="sm"
            placeholder="Note (optional)"
            aria-label="Note"
            value={notes}
            maxLength={255}
            onChange={(e) => setNotes(e.target.value)}
          />
        </Col>
      </Row>
      <div className="text-end mt-2">
        <Button type="submit" size="sm" disabled={saving || !title.trim()}>
          {saving ? <Spinner size="sm" animation="border" /> : 'Upload'}
        </Button>
      </div>
    </Form>
  );
}

/**
 * A patient's lab reports with upload, open and remove. `patientId` is omitted for the
 * signed-in patient. `bare` drops the card frame (for use inside a modal).
 */
export default function LabReportsPanel({ patientId, appointmentId, title = 'Lab reports', bare = false }) {
  const [reports, setReports] = useState(null);
  const [error, setError] = useState('');
  const [adding, setAdding] = useState(false);
  const [busyId, setBusyId] = useState(null);

  const load = useCallback(async () => {
    setError('');
    try {
      const { data } = await labReportsApi.list(patientId);
      setReports(data);
    } catch (err) {
      setError(getErrorMessage(err, 'Could not load reports.'));
    }
  }, [patientId]);

  useEffect(() => {
    load();
  }, [load]);

  const remove = async (report) => {
    if (!window.confirm(`Remove "${report.title}"?`)) return;
    setBusyId(report.id);
    try {
      await labReportsApi.remove(report.id);
      setReports((list) => list.filter((r) => r.id !== report.id));
      toast.success('Report removed.');
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusyId(null);
    }
  };

  const body = (
    <>
      <Collapse in={adding}>
        <div>
          <div className="report-upload-wrap">
            <UploadForm
              patientId={patientId}
              appointmentId={appointmentId}
              onUploaded={(report) => {
                setReports((list) => [report, ...(list || [])]);
                setAdding(false);
              }}
            />
          </div>
        </div>
      </Collapse>
      {error ? (
        <div className="p-3 text-danger small">{error}</div>
      ) : reports === null ? (
        <PageLoader />
      ) : reports.length === 0 ? (
        <div className="p-3 text-muted small">No reports yet.</div>
      ) : (
        <ul className="history-list">
          {reports.map((r) => {
            const Icon = r.content_type === 'application/pdf' ? FaFilePdf : FaFileImage;
            return (
              <li key={r.id} className="d-flex gap-2 align-items-start">
                <Icon className="report-icon" aria-hidden="true" />
                <div className="flex-grow-1 min-w-0">
                  {r.can_download ? (
                    <button
                      type="button"
                      className="btn btn-link p-0 fw-semibold text-start"
                      onClick={() => openFile(() => labReportsApi.file(r.id))}
                    >
                      {r.title}
                    </button>
                  ) : (
                    <span className="fw-semibold">{r.title}</span>
                  )}
                  <div className="text-muted small">
                    {formatDate(r.report_date)} · {fileSize(r.size)}
                    {r.uploaded_by_name && ` · by ${r.uploaded_by_name}`}
                  </div>
                  {r.notes && <div className="small mt-1">{r.notes}</div>}
                </div>
                {r.can_delete && (
                  <Button
                    variant="link"
                    size="sm"
                    className="text-danger p-1"
                    disabled={busyId === r.id}
                    onClick={() => remove(r)}
                    aria-label={`Remove ${r.title}`}
                  >
                    <FaTrashAlt />
                  </Button>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </>
  );

  const addButton = !error && (
    <Button size="sm" variant={adding ? 'outline-secondary' : 'outline-primary'} onClick={() => setAdding(!adding)}>
      {adding ? (
        'Close'
      ) : (
        <>
          <FaPlus className="me-1" /> Add report
        </>
      )}
    </Button>
  );

  if (bare) {
    return (
      <>
        <div className="d-flex justify-content-end mb-2">{addButton}</div>
        <div className="border rounded">{body}</div>
      </>
    );
  }
  return (
    <Card className="panel">
      <Card.Header className="d-flex justify-content-between align-items-center">
        <span>{title}</span>
        {addButton}
      </Card.Header>
      {body}
    </Card>
  );
}
