export const BLOOD_GROUPS = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'];

export const WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

export const SLOT_LENGTHS = [10, 15, 20, 30, 45, 60];

export const STATUS = {
  BOOKED: { label: 'Booked', bg: 'info', action: 'Undo' },
  CONFIRMED: { label: 'Confirmed', bg: 'primary', action: 'Confirm' },
  COMPLETED: { label: 'Completed', bg: 'success', action: 'Mark completed' },
  CANCELLED: { label: 'Cancelled', bg: 'secondary', action: 'Cancel' },
};

export const GENDERS = [
  { value: 'M', label: 'Male' },
  { value: 'F', label: 'Female' },
  { value: 'O', label: 'Other' },
];

// Suggestions for the prescription form (doctors can still type anything).
export const DOSAGE_SUGGESTIONS = ['1-0-1', '1-0-0', '0-0-1', '0-1-0', '1-1-1', '1-1-1-1', 'SOS', 'Once a week'];
export const DURATION_SUGGESTIONS = ['3 days', '5 days', '7 days', '10 days', '15 days', '1 month', '3 months', 'Ongoing'];
export const INSTRUCTION_SUGGESTIONS = [
  'After food',
  'Before food',
  'Empty stomach',
  'At bedtime',
  'With milk',
  'Apply locally',
];

export const INVOICE_STATUS = {
  UNPAID: { label: 'Unpaid', bg: 'warning', text: 'dark' },
  PAID: { label: 'Paid', bg: 'success' },
  CANCELLED: { label: 'Cancelled', bg: 'secondary' },
};

export const PAYMENT_METHODS = [
  { value: 'CASH', label: 'Cash' },
  { value: 'UPI', label: 'UPI' },
  { value: 'CARD', label: 'Card' },
];
