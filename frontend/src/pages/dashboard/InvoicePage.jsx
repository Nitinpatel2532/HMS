import { useCallback, useEffect, useMemo, useState } from 'react';
import { Button, ButtonGroup, Card, Col, Form, InputGroup, Modal, Row, Spinner, ToggleButton } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { FaArrowLeft, FaFileDownload, FaPlus, FaTimes } from 'react-icons/fa';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { appointmentsApi, invoicesApi, patientsApi } from '../../api/endpoints';
import { ErrorState, PageHeader } from '../../components/dashboard/common';
import InvoiceStatusBadge from '../../components/dashboard/InvoiceStatusBadge';
import PatientFormModal from '../../components/dashboard/PatientFormModal';
import PatientPicker from '../../components/dashboard/PatientPicker';
import PageLoader from '../../components/PageLoader';
import { PAYMENT_METHODS } from '../../utils/constants';
import { downloadFile } from '../../utils/download';
import { getErrorMessage, getFieldErrors } from '../../utils/errors';
import { formatDate, formatDay, formatMoney, formatTime } from '../../utils/format';
import usePageTitle from '../../utils/usePageTitle';

const QUICK_CHARGES = ['Consultation', 'Follow-up consultation', 'ECG', 'X-ray', 'Blood test', 'Dressing', 'Injection'];
const EMPTY_ITEM = { description: '', quantity: 1, unit_price: '' };

const lineAmount = (item) => (Number(item.quantity) || 0) * (Number(item.unit_price) || 0);

function formFrom(invoice) {
  return {
    items: invoice.items.map(({ description, quantity, unit_price }) => ({ description, quantity, unit_price })),
    discount: invoice.discount,
    notes: invoice.notes,
  };
}

function payloadFrom(form) {
  return {
    items: form.items
      .filter((i) => i.description.trim() || i.unit_price !== '')
      .map((i) => ({ ...i, quantity: Number(i.quantity) || 1, unit_price: i.unit_price === '' ? '0' : i.unit_price })),
    discount: form.discount === '' ? '0' : form.discount,
    notes: form.notes,
  };
}

function VisitSummary({ visit }) {
  if (!visit) return <span className="text-muted">Not linked to a visit</span>;
  return (
    <>
      Dr. {visit.doctor_name} · {visit.department_name}
      <div className="text-muted small">
        {formatDay(visit.date)}, {formatTime(visit.start_time)}
      </div>
    </>
  );
}

function ChargesEditor({ form, setForm, errors, setErrors }) {
  const updateItem = (index, key, value) => {
    setForm({ ...form, items: form.items.map((item, i) => (i === index ? { ...item, [key]: value } : item)) });
    setErrors({ ...errors, items: undefined, discount: undefined });
  };
  const addItem = (description = '') =>
    setForm({ ...form, items: [...form.items, { ...EMPTY_ITEM, description }] });
  const removeItem = (index) => setForm({ ...form, items: form.items.filter((_, i) => i !== index) });

  const itemsError =
    typeof errors.items === 'string' ? errors.items : errors.items && 'Check the charges: each needs a name, quantity of 1 or more and a price.';

  return (
    <Card className="panel mb-4">
      <Card.Header className="d-flex justify-content-between align-items-center">
        <span>Charges</span>
        <Button size="sm" variant="outline-primary" onClick={() => addItem()}>
          <FaPlus className="me-1" /> Add charge
        </Button>
      </Card.Header>
      <Card.Body>
        <div className="charge-row charge-head d-none d-md-grid">
          <span>Description</span>
          <span>Qty</span>
          <span>Rate (₹)</span>
          <span className="text-end">Amount</span>
          <span />
        </div>
        {form.items.map((item, i) => (
          <div key={i} className="charge-row">
            <Form.Control
              aria-label={`Charge ${i + 1}`}
              placeholder="e.g. Consultation"
              value={item.description}
              onChange={(e) => updateItem(i, 'description', e.target.value)}
              className="charge-desc"
            />
            <Form.Control
              aria-label="Quantity"
              type="number"
              min={1}
              value={item.quantity}
              onChange={(e) => updateItem(i, 'quantity', e.target.value)}
              className="charge-qty"
            />
            <Form.Control
              aria-label="Rate"
              type="number"
              min={0}
              step="0.01"
              placeholder="0"
              value={item.unit_price}
              onChange={(e) => updateItem(i, 'unit_price', e.target.value)}
              className="charge-rate"
            />
            <span className="charge-amount">{formatMoney(lineAmount(item))}</span>
            <Button
              variant="link"
              className="text-danger p-1 charge-remove"
              onClick={() => removeItem(i)}
              aria-label={`Remove charge ${i + 1}`}
            >
              <FaTimes />
            </Button>
          </div>
        ))}
        {itemsError && <div className="text-danger small mb-2">{itemsError}</div>}
        <div className="d-flex flex-wrap gap-2 mt-2">
          <span className="small text-muted align-self-center">Quick add:</span>
          {QUICK_CHARGES.map((c) => (
            <Button key={c} size="sm" variant="light" className="border" onClick={() => addItem(c)}>
              {c}
            </Button>
          ))}
        </div>
      </Card.Body>
    </Card>
  );
}

function Totals({ form, editable, setForm, errors, setErrors }) {
  const subtotal = form.items.reduce((sum, item) => sum + lineAmount(item), 0);
  const total = Math.max(subtotal - (Number(form.discount) || 0), 0);
  return (
    <dl className="totals mb-0">
      <dt>Subtotal</dt>
      <dd>{formatMoney(subtotal)}</dd>
      <dt>
        <label htmlFor="discount">Discount</label>
      </dt>
      <dd>
        {editable ? (
          <InputGroup size="sm" className="discount-input ms-auto" hasValidation>
            <InputGroup.Text>₹</InputGroup.Text>
            <Form.Control
              id="discount"
              type="number"
              min={0}
              step="0.01"
              value={form.discount}
              onChange={(e) => {
                setForm({ ...form, discount: e.target.value });
                setErrors({ ...errors, discount: undefined });
              }}
              isInvalid={Boolean(errors.discount)}
            />
            <Form.Control.Feedback type="invalid">{errors.discount}</Form.Control.Feedback>
          </InputGroup>
        ) : (
          `− ${formatMoney(form.discount)}`
        )}
      </dd>
      <dt className="totals-grand">Total</dt>
      <dd className="totals-grand">{formatMoney(total)}</dd>
    </dl>
  );
}

function PaymentCard({ invoice, dirty, onPaid, onCancelled }) {
  const [method, setMethod] = useState('CASH');
  const [confirming, setConfirming] = useState(null); // 'pay' | 'cancel'
  const [busy, setBusy] = useState(false);

  const run = async () => {
    setBusy(true);
    try {
      if (confirming === 'pay') {
        const { data } = await invoicesApi.pay(invoice.id, method);
        onPaid(data);
        toast.success(`Payment of ${formatMoney(data.total)} received.`);
      } else {
        const { data } = await invoicesApi.cancel(invoice.id);
        onCancelled(data);
        toast.success('Bill cancelled.');
      }
      setConfirming(null);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card className="panel">
      <Card.Header>Take payment</Card.Header>
      <Card.Body>
        <ButtonGroup className="w-100 mb-3" aria-label="Payment method">
          {PAYMENT_METHODS.map((m) => (
            <ToggleButton
              key={m.value}
              id={`method-${m.value}`}
              type="radio"
              variant="outline-primary"
              name="method"
              value={m.value}
              checked={method === m.value}
              onChange={(e) => setMethod(e.currentTarget.value)}
            >
              {m.label}
            </ToggleButton>
          ))}
        </ButtonGroup>
        <Button className="w-100 mb-2" size="lg" disabled={dirty} onClick={() => setConfirming('pay')}>
          Mark paid · {formatMoney(invoice.total)}
        </Button>
        {dirty && <div className="small text-muted mb-2">Save your changes before taking payment.</div>}
        <Button variant="link" className="text-danger w-100" onClick={() => setConfirming('cancel')}>
          Cancel this bill
        </Button>
      </Card.Body>

      <Modal show={Boolean(confirming)} onHide={() => !busy && setConfirming(null)} centered>
        <Modal.Header closeButton>
          <Modal.Title>{confirming === 'pay' ? 'Confirm payment' : 'Cancel bill?'}</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {confirming === 'pay' ? (
            <>
              Received <strong>{formatMoney(invoice.total)}</strong> from <strong>{invoice.patient_name}</strong> by{' '}
              <strong>{PAYMENT_METHODS.find((m) => m.value === method)?.label}</strong>? A paid bill cannot be changed.
            </>
          ) : (
            <>Bill {invoice.number} will be cancelled. You can make a new bill for the visit afterwards.</>
          )}
        </Modal.Body>
        <Modal.Footer>
          <Button variant="outline-secondary" onClick={() => setConfirming(null)} disabled={busy}>
            Go back
          </Button>
          <Button variant={confirming === 'pay' ? 'primary' : 'danger'} onClick={run} disabled={busy}>
            {busy ? <Spinner size="sm" animation="border" /> : confirming === 'pay' ? 'Yes, mark paid' : 'Cancel bill'}
          </Button>
        </Modal.Footer>
      </Modal>
    </Card>
  );
}

export default function InvoicePage() {
  const { id } = useParams();
  const isNew = !id;
  const [searchParams] = useSearchParams();
  const appointmentId = searchParams.get('appointment');
  const navigate = useNavigate();

  const [invoice, setInvoice] = useState(null);
  const [appointment, setAppointment] = useState(null);
  const [patients, setPatients] = useState(null);
  const [patient, setPatient] = useState(null);
  const [addingPatient, setAddingPatient] = useState(false);
  const [form, setForm] = useState(null);
  const [saved, setSaved] = useState(null); // last saved form, to know about unsaved changes
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);
  const [loadError, setLoadError] = useState('');
  usePageTitle(invoice ? invoice.number : 'New bill');

  const load = useCallback(async () => {
    setLoadError('');
    try {
      if (!isNew) {
        const { data } = await invoicesApi.get(id);
        setInvoice(data);
        setForm(formFrom(data));
        setSaved(formFrom(data));
      } else if (appointmentId) {
        const { data } = await appointmentsApi.get(appointmentId);
        if (data.invoice) {
          navigate(`/dashboard/billing/${data.invoice.id}`, { replace: true });
          return;
        }
        setAppointment(data);
        setForm({
          items: [{ description: `Consultation — Dr. ${data.doctor_name}`, quantity: 1, unit_price: data.consultation_fee }],
          discount: '0',
          notes: '',
        });
      } else {
        const { data } = await patientsApi.list();
        setPatients(data);
        setForm({ items: [{ ...EMPTY_ITEM }], discount: '0', notes: '' });
      }
    } catch (err) {
      setLoadError(getErrorMessage(err, 'Could not open this bill.'));
    }
  }, [id, isNew, appointmentId, navigate]);

  useEffect(() => {
    load();
  }, [load]);

  const dirty = useMemo(() => JSON.stringify(form) !== JSON.stringify(saved), [form, saved]);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = payloadFrom(form);
      if (isNew) {
        const { data } = await invoicesApi.create({
          ...payload,
          ...(appointment ? { appointment: appointment.id } : { patient: patient?.id }),
        });
        toast.success(`Bill ${data.number} created.`);
        navigate(`/dashboard/billing/${data.id}`, { replace: true });
      } else {
        const { data } = await invoicesApi.update(invoice.id, payload);
        setInvoice(data);
        setForm(formFrom(data));
        setSaved(formFrom(data));
        setErrors({});
        toast.success('Bill saved.');
      }
    } catch (err) {
      const fieldErrors = getFieldErrors(err);
      setErrors(fieldErrors);
      toast.error(getErrorMessage(err, 'Could not save the bill.'));
    } finally {
      setSaving(false);
    }
  };

  if (loadError) {
    return (
      <>
        <PageHeader title="Bill" />
        <ErrorState message={loadError} onRetry={load} />
      </>
    );
  }
  // After "Create bill" the page moves to /billing/<id>; wait for that bill to load.
  if (!form || (!isNew && invoice?.id !== Number(id))) return <PageLoader label="Opening bill..." />;

  const editable = isNew || invoice.status === 'UNPAID';
  const visit = invoice?.visit || (appointment && {
    date: appointment.date,
    start_time: appointment.start_time,
    doctor_name: appointment.doctor_name,
    department_name: appointment.department_name,
  });
  const patientName = invoice?.patient_name || appointment?.patient_name || patient?.full_name;
  const needsPatient = isNew && !appointment && !patient;

  return (
    <>
      <PageHeader
        title={isNew ? 'New bill' : invoice.number}
        subtitle={
          isNew ? (
            'Add the charges, save, then take payment.'
          ) : (
            <>
              Created {formatDate(invoice.created_at)} <InvoiceStatusBadge status={invoice.status} />
            </>
          )
        }
        actions={
          <>
            <Button as={Link} to="/dashboard/billing" variant="outline-secondary">
              <FaArrowLeft className="me-2" />
              All bills
            </Button>
            {!isNew && (
              <Button
                variant={invoice.status === 'PAID' ? 'primary' : 'outline-primary'}
                onClick={() => downloadFile(() => invoicesApi.pdf(invoice.id), `${invoice.number}.pdf`)}
              >
                <FaFileDownload className="me-2" />
                {invoice.status === 'PAID' ? 'Download receipt' : 'Download PDF'}
              </Button>
            )}
          </>
        }
      />

      <Row className="g-4">
        <Col lg={8}>
          {isNew && !appointment && (
            <Card className="panel mb-4">
              <Card.Header>Patient</Card.Header>
              <Card.Body>
                <PatientPicker
                  patients={patients}
                  selected={patient}
                  onSelect={setPatient}
                  onAdd={() => setAddingPatient(true)}
                />
              </Card.Body>
            </Card>
          )}

          <Form onSubmit={handleSave}>
            {editable ? (
              <ChargesEditor form={form} setForm={setForm} errors={errors} setErrors={setErrors} />
            ) : (
              <Card className="panel mb-4">
                <Card.Header>Charges</Card.Header>
                <div className="table-responsive">
                  <table className="table data-table align-middle mb-0">
                    <thead>
                      <tr>
                        <th>Description</th>
                        <th className="text-end">Qty</th>
                        <th className="text-end">Rate</th>
                        <th className="text-end">Amount</th>
                      </tr>
                    </thead>
                    <tbody>
                      {invoice.items.map((item, i) => (
                        <tr key={i}>
                          <td>{item.description}</td>
                          <td className="text-end">{item.quantity}</td>
                          <td className="text-end">{formatMoney(item.unit_price)}</td>
                          <td className="text-end fw-semibold">{formatMoney(item.amount)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Card>
            )}

            <Card className="panel mb-4">
              <Card.Body>
                <Row className="g-4">
                  <Col md={6}>
                    <Form.Group controlId="notes">
                      <Form.Label>Notes (printed on the bill)</Form.Label>
                      {editable ? (
                        <Form.Control
                          as="textarea"
                          rows={3}
                          maxLength={255}
                          value={form.notes}
                          onChange={(e) => setForm({ ...form, notes: e.target.value })}
                          placeholder="Optional"
                        />
                      ) : (
                        <p className="mb-0">{form.notes || '—'}</p>
                      )}
                    </Form.Group>
                  </Col>
                  <Col md={6}>
                    <Totals form={form} editable={editable} setForm={setForm} errors={errors} setErrors={setErrors} />
                  </Col>
                </Row>
              </Card.Body>
            </Card>

            {editable && (
              <div className="visit-actions">
                <Button type="submit" disabled={saving || needsPatient || (!isNew && !dirty)}>
                  {saving ? <Spinner size="sm" animation="border" /> : isNew ? 'Create bill' : 'Save changes'}
                </Button>
              </div>
            )}
          </Form>
        </Col>

        <Col lg={4}>
          <div className="visit-side">
            <Card className="panel mb-4">
              <Card.Header>Bill to</Card.Header>
              <Card.Body>
                <div className="fw-bold fs-5">{patientName || '—'}</div>
                {invoice?.patient_phone && <div className="text-muted">{invoice.patient_phone}</div>}
                <dl className="detail-list mt-3 mb-0">
                  <dt>Visit</dt>
                  <dd>
                    <VisitSummary visit={visit} />
                  </dd>
                  {invoice?.status === 'PAID' && (
                    <>
                      <dt>Payment</dt>
                      <dd>
                        {PAYMENT_METHODS.find((m) => m.value === invoice.payment_method)?.label} ·{' '}
                        {formatDate(invoice.paid_at, { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' })}
                      </dd>
                    </>
                  )}
                </dl>
              </Card.Body>
            </Card>

            {invoice?.status === 'UNPAID' && (
              <PaymentCard
                invoice={invoice}
                dirty={dirty}
                onPaid={(data) => {
                  setInvoice(data);
                  setForm(formFrom(data));
                  setSaved(formFrom(data));
                }}
                onCancelled={(data) => setInvoice(data)}
              />
            )}
          </div>
        </Col>
      </Row>

      {isNew && !appointment && (
        <PatientFormModal
          show={addingPatient}
          onHide={() => setAddingPatient(false)}
          onCreated={(created) => {
            setPatients((list) => [created, ...list]);
            setPatient(created);
            setAddingPatient(false);
          }}
        />
      )}
    </>
  );
}
