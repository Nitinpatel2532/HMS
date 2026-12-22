// The API sends extra fields (weekday_name); keep only what the editor and the API need.
export function toScheduleValue(doctor) {
  return {
    slot_minutes: doctor.slot_minutes,
    availability: doctor.availability.map(({ weekday, start_time, end_time }) => ({ weekday, start_time, end_time })),
  };
}

const SHORT_DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

// [0,1,2,3,4,5] -> "Mon–Sat", [0,2,4] -> "Mon, Wed, Fri"
export function summarizeDays(availability) {
  const days = [...new Set(availability.map((a) => a.weekday))].sort((a, b) => a - b);
  if (!days.length) return null;
  const ranges = [];
  for (const day of days) {
    const last = ranges[ranges.length - 1];
    if (last && day === last[1] + 1) last[1] = day;
    else ranges.push([day, day]);
  }
  return ranges
    .map(([start, end]) => {
      if (start === end) return SHORT_DAYS[start];
      if (end === start + 1) return `${SHORT_DAYS[start]}, ${SHORT_DAYS[end]}`;
      return `${SHORT_DAYS[start]}–${SHORT_DAYS[end]}`;
    })
    .join(', ');
}
