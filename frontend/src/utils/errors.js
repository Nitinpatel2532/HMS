// Turn an axios error into one readable sentence for the user.
export function getErrorMessage(error, fallback = 'Something went wrong. Please try again.') {
  if (!error?.response) {
    return error?.code === 'ECONNABORTED'
      ? 'The server is taking too long to respond. Please try again.'
      : 'Cannot reach the server. Check your connection and try again.';
  }

  const data = error.response.data;
  if (!data || typeof data !== 'object') return fallback;
  if (typeof data.detail === 'string') return data.detail;

  // DRF field errors: { field: ["message", ...] }
  const first = Object.values(data).flat().find((value) => typeof value === 'string');
  return first || fallback;
}

// DRF field errors as { field: "first message" }, for showing under inputs.
export function getFieldErrors(error) {
  const data = error?.response?.data;
  if (!data || typeof data !== 'object' || typeof data.detail === 'string') return {};
  return Object.fromEntries(
    Object.entries(data).map(([field, messages]) => [field, [].concat(messages)[0]]),
  );
}
