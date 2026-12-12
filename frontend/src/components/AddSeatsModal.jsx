import { useState } from "react";
import { X } from "lucide-react";

export default function AddSeatsModal({ event, onClose, onConfirm }) {
  const [seats, setSeats] = useState(10);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (!event) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    const parsed = Number(seats);
    if (!Number.isInteger(parsed) || parsed < 1) {
      setError("Seats to add must be a whole number of at least 1");
      return;
    }

    setSubmitting(true);
    try {
      await onConfirm(event.id, parsed);
      onClose();
    } catch (err) {
      setError(err.message || "Could not add seats");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
      <div className="w-full max-w-sm rounded-2xl bg-white p-6 shadow-xl">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-slate-900">Add Seats — {event.event_code}</h2>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <p className="mt-1 text-sm text-slate-500">
          Current available seats: <span className="font-semibold text-slate-800">{event.available_seats}</span>
        </p>

        {error && (
          <div className="mt-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div>
            <label htmlFor="seats-to-add" className="mb-1 block text-sm font-medium text-slate-700">
              Additional seats
            </label>
            <input
              id="seats-to-add"
              type="number"
              min={1}
              step={1}
              required
              value={seats}
              onChange={(e) => setSeats(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              {submitting ? "Adding..." : "Add Seats"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
