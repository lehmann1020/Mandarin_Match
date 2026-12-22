export default function ConfirmLogOutModal({ onConfirm, onCancel }) {
  return (
    <div className="fixed inset-0 flex items-center justify-center bg-black/40" onClick={onCancel}>
      <div role="dialog" aria-modal="true" aria-labelledby="log-out-title" className="rounded bg-white p-6" onClick={(e) => e.stopPropagation()}>
        <p id="log-out-title" className="mb-4">Log out of Mandarin Match?</p>
        <div className="flex gap-3">
          <button onClick={onConfirm} className="rounded bg-red-700 px-4 py-2 text-white">Log out</button>
          <button onClick={onCancel} className="rounded border px-4 py-2">Cancel</button>
        </div>
      </div>
    </div>
  );
}
