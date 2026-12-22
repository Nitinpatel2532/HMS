import { useCallback, useEffect, useRef, useState } from 'react';
import { getErrorMessage } from './errors';

/**
 * Load one page of a server list: fetcher({ ...params, page, page_size }) must return
 * DRF's { count, results }. Going back to page 1 happens whenever `params` change.
 * Stale responses (from an older search) are ignored.
 */
export default function usePagedApi(fetcher, params, pageSize = 20) {
  const key = JSON.stringify(params);
  const [page, setPage] = useState(1);
  const [state, setState] = useState({ key, rows: null, count: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const latest = useRef(0);

  // A new filter or search starts again at page 1.
  if (state.key !== key) {
    setState({ key, rows: state.rows, count: state.count });
    if (page !== 1) setPage(1);
  }

  const load = useCallback(async () => {
    const ticket = ++latest.current;
    setLoading(true);
    setError('');
    try {
      const { data } = await fetcher({ ...JSON.parse(key), page, page_size: pageSize });
      if (ticket !== latest.current) return;
      setState({ key, rows: data.results, count: data.count });
    } catch (err) {
      if (ticket !== latest.current) return;
      // Asking for a page past the end (e.g. after deleting the last row): go back one.
      if (err?.response?.status === 404 && page > 1) {
        setPage((p) => p - 1);
        return;
      }
      setError(getErrorMessage(err, 'Could not load data.'));
    } finally {
      if (ticket === latest.current) setLoading(false);
    }
  }, [fetcher, key, page, pageSize]);

  useEffect(() => {
    load();
  }, [load]);

  const setRows = useCallback(
    (update) => setState((s) => ({ ...s, rows: typeof update === 'function' ? update(s.rows || []) : update })),
    [],
  );

  return {
    rows: state.rows,
    count: state.count,
    page,
    pageSize,
    setPage,
    setRows,
    loading,
    error,
    reload: load,
  };
}
