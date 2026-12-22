import toast from 'react-hot-toast';
import { getErrorMessage } from './errors';

// Error bodies of blob requests arrive as a Blob; read the server's message out of it.
async function blobErrorMessage(err, fallback) {
  let message = getErrorMessage(err, fallback);
  if (err?.response?.data instanceof Blob) {
    try {
      message = JSON.parse(await err.response.data.text()).detail || message;
    } catch {
      // keep the generic message
    }
  }
  return message;
}

/** Run a blob request and save the result as `filename`. */
export async function downloadFile(request, filename, fallback = 'Could not download the file.') {
  try {
    const { data } = await request();
    const url = URL.createObjectURL(data);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  } catch (err) {
    toast.error(await blobErrorMessage(err, fallback));
  }
}

/** Run a blob request and open the result in a new tab (PDFs and images). */
export async function openFile(request, fallback = 'Could not open the file.') {
  // Open the tab first, inside the click, so pop-up blockers allow it.
  const tab = window.open('', '_blank');
  try {
    const { data } = await request();
    const url = URL.createObjectURL(data);
    if (tab) tab.location.href = url;
    else window.location.href = url;
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  } catch (err) {
    tab?.close();
    toast.error(await blobErrorMessage(err, fallback));
  }
}
