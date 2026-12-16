export default function ConfirmDeleteModal({ title, onConfirm, onCancel }) {
  return (
    <div className="fixed inset-0 flex items-center justify-center bg-black/40" onClick={onCancel}>
      <div className="rounded bg-white p-6" onClick={(e) => e.stopPropagation()}>
        <p className="mb-4">Delete “{title}”?</p>
        <div className="flex gap-3">
          <button onClick={onConfirm} className="rounded bg-red-700 px-4 py-2 text-white">Delete</button>
          <button onClick={onCancel} className="rounded border px-4 py-2">Cancel</button>
        </div>
      </div>
    </div>
  );
}