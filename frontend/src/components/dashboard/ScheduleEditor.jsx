import { Button, Form } from 'react-bootstrap';
import { FaPlus, FaTimes } from 'react-icons/fa';
import { SLOT_LENGTHS, WEEKDAYS } from '../../utils/constants';

/**
 * Weekly working hours. `value` is { slot_minutes, availability: [{ weekday, start_time, end_time }] }.
 * Calls onChange with a new value.
 */
export default function ScheduleEditor({ value, onChange }) {
  const { slot_minutes: slotMinutes, availability } = value;

  const setBlocks = (blocks) =>
    onChange({
      ...value,
      availability: [...blocks].sort((a, b) => a.weekday - b.weekday || a.start_time.localeCompare(b.start_time)),
    });

  const update = (index, field, fieldValue) =>
    setBlocks(availability.map((b, i) => (i === index ? { ...b, [field]: fieldValue } : b)));

  const add = (weekday) => {
    const sameDay = availability.filter((b) => b.weekday === weekday);
    const next = sameDay.length ? { start_time: '17:00', end_time: '19:00' } : { start_time: '10:00', end_time: '13:00' };
    setBlocks([...availability, { weekday, ...next }]);
  };

  const remove = (index) => setBlocks(availability.filter((_, i) => i !== index));

  // Copy Monday's hours to Tuesday-Saturday.
  const copyMonday = () => {
    const monday = availability.filter((b) => b.weekday === 0);
    const rest = availability.filter((b) => b.weekday === 0 || b.weekday === 6);
    const copies = [1, 2, 3, 4, 5].flatMap((weekday) => monday.map((b) => ({ ...b, weekday })));
    setBlocks([...rest, ...copies]);
  };

  return (
    <div className="schedule-editor">
      <div className="d-flex flex-wrap gap-3 align-items-end justify-content-between mb-3">
        <Form.Group controlId="slot_minutes">
          <Form.Label>Visit length</Form.Label>
          <Form.Select
            value={slotMinutes}
            onChange={(e) => onChange({ ...value, slot_minutes: Number(e.target.value) })}
          >
            {SLOT_LENGTHS.map((m) => (
              <option key={m} value={m}>
                {m} minutes
              </option>
            ))}
          </Form.Select>
        </Form.Group>
        <Button
          variant="outline-secondary"
          size="sm"
          onClick={copyMonday}
          disabled={!availability.some((b) => b.weekday === 0)}
        >
          Copy Monday to Tue–Sat
        </Button>
      </div>

      {WEEKDAYS.map((day, weekday) => {
        const blocks = availability.map((b, index) => ({ ...b, index })).filter((b) => b.weekday === weekday);
        return (
          <div className="schedule-day" key={day}>
            <div className="schedule-day-name">{day}</div>
            <div className="flex-grow-1">
              {blocks.length === 0 && <span className="text-muted small">Day off</span>}
              {blocks.map((b) => (
                <div className="schedule-block" key={b.index}>
                  <Form.Control
                    type="time"
                    size="sm"
                    step={300}
                    value={b.start_time}
                    onChange={(e) => update(b.index, 'start_time', e.target.value)}
                    aria-label={`${day} start`}
                  />
                  <span className="text-muted">to</span>
                  <Form.Control
                    type="time"
                    size="sm"
                    step={300}
                    value={b.end_time}
                    onChange={(e) => update(b.index, 'end_time', e.target.value)}
                    aria-label={`${day} end`}
                  />
                  <Button
                    variant="link"
                    size="sm"
                    className="text-danger p-1"
                    onClick={() => remove(b.index)}
                    aria-label={`Remove ${day} hours`}
                  >
                    <FaTimes />
                  </Button>
                </div>
              ))}
            </div>
            <Button variant="link" size="sm" className="text-nowrap" onClick={() => add(weekday)}>
              <FaPlus className="me-1" />
              Add hours
            </Button>
          </div>
        );
      })}
    </div>
  );
}

