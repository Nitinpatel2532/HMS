import { useCallback, useEffect, useState } from 'react';
import { getErrorMessage } from './errors';

// Load data from an API call with loading / error state and a reload function.
export default function useApi(request) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const response = await request();
      setData(response.data);
    } catch (err) {
      setError(getErrorMessage(err, 'Could not load data.'));
    } finally {
      setLoading(false);
    }
  }, [request]);

  useEffect(() => {
    load();
  }, [load]);

  return { data, setData, loading, error, reload: load };
}
