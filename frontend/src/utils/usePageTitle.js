import { useEffect } from 'react';

export default function usePageTitle(title) {
  useEffect(() => {
    document.title = title ? `${title} | Hopewell Hospital` : 'Hopewell Hospital';
  }, [title]);
}
